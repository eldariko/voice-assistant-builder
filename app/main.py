from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import html as html_lib
import json
import logging
from typing import Any
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from app.builder import (
    MutationUnavailableError,
    MutationValidationError,
    build_vapi_browser_assistant,
    create_default_spec,
    mutate_spec_from_message,
)
from app.config import configure_logging
from app.database import (
    create_revision,
    get_db_session,
    get_latest_revision,
    get_revision,
    init_db,
    is_duplicate_webhook_event,
    parse_revision_spec,
    record_browser_call_session,
    record_webhook_event,
)
from app.schemas import BuilderChatRequest, BuilderChatResponse, VapiWebhookEnvelope, WebhookAck, WebTokenRequest, WebTokenResponse
from app.voice.vapi import VapiProvider

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    init_db()
    yield


app = FastAPI(title="Voice Agent Builder API", version="0.1.0", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
def handle_validation_error(_: Any, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"message": "Invalid request payload.", "details": exc.errors()},
    )


def db_dependency() -> Session:
    db = get_db_session()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/web-call", response_class=HTMLResponse)
def web_call_page(token: str, assistant_id: str, session: str = "") -> HTMLResponse:
    """Standalone top-level page that hosts the Vapi Web SDK widget.

    Rendered as a full page (opened in a new browser tab) rather than embedded
    in an iframe, because Streamlit's `components.html` iframe does not grant
    microphone permission, which silently blocks getUserMedia and makes the
    widget button appear to do nothing when clicked.
    """
    token_json = json.dumps(token)
    assistant_json = json.dumps(assistant_id)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Voice Agent Builder - Web Call</title>
  <style>
    body {{ font-family: sans-serif; padding: 24px; }}
    #vapi-status {{ font-size: 16px; margin-bottom: 12px; }}
  </style>
</head>
<body>
  <h2>Browser Call</h2>
  <p>Session: <strong>{html_lib.escape(session)}</strong></p>
  <div id="vapi-status">Loading Vapi Web SDK...</div>
  <script>
    (function (d, t) {{
      var g = d.createElement(t), s = d.getElementsByTagName(t)[0];
      var statusEl = d.getElementById("vapi-status");
      var token = {token_json};
      var assistantId = {assistant_json};
      function setStatus(message) {{
        if (statusEl) {{ statusEl.textContent = message; }}
      }}
      g.src = "https://cdn.jsdelivr.net/gh/VapiAI/html-script-tag@latest/dist/assets/index.js";
      g.defer = true;
      g.async = true;
      g.onload = function () {{
        try {{
          var vapiInstance = window.vapiSDK.run({{
            apiKey: token,
            assistant: assistantId,
            config: {{}}
          }});
          setStatus("Vapi widget loaded. Click the floating button (bottom-right) to start the call.");
          if (vapiInstance && typeof vapiInstance.on === "function") {{
            vapiInstance.on("call-start", function () {{ setStatus("Call started. Speak now."); }});
            vapiInstance.on("call-end", function () {{ setStatus("Call ended."); }});
            vapiInstance.on("error", function (err) {{
              setStatus("Vapi error: " + (err && err.message ? err.message : JSON.stringify(err)));
            }});
          }}
        }} catch (err) {{
          setStatus("Failed to initialize the Vapi widget: " + err);
        }}
      }};
      g.onerror = function () {{
        setStatus("Failed to load the Vapi Web SDK.");
      }};
      s.parentNode.insertBefore(g, s);
      setTimeout(function () {{
        if (!window.vapiSDK) {{
          setStatus("Vapi SDK is taking longer than expected to load.");
        }}
      }}, 10000);
    }})(document, "script");
  </script>
</body>
</html>"""
    return HTMLResponse(content=html)


@app.post(
    "/api/builder/chat",
    response_model=BuilderChatResponse,
    responses={
        400: {"description": "Invalid request payload"},
        409: {"description": "Stale base revision conflict"},
        422: {"description": "Schema validation failure on mutation"},
        503: {"description": "LLM provider unavailable"},
    },
)
def builder_chat(request: BuilderChatRequest, db: Session = Depends(db_dependency)) -> BuilderChatResponse | JSONResponse:
    latest = get_latest_revision(db, request.session_id)
    if request.base_revision_id:
        if latest is None:
            logger.warning("Base revision provided for empty session session_id=%s", request.session_id)
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Base revision is stale for this session.")
        if latest.revision_id != request.base_revision_id:
            logger.warning(
                "Stale builder mutation rejected session_id=%s base_revision_id=%s latest_revision_id=%s",
                request.session_id,
                request.base_revision_id,
                latest.revision_id,
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Base revision is stale. Refresh and retry with the latest revision.",
            )

    if request.current_spec is not None:
        base_spec = request.current_spec
    elif latest is not None:
        base_spec = parse_revision_spec(latest)
    else:
        base_spec = create_default_spec()

    try:
        chat_reply, updated_spec, delta_summary, suggested_prompts = mutate_spec_from_message(base_spec, request.user_message)
    except MutationUnavailableError as err:
        logger.error("Builder mutation unavailable session_id=%s error=%s", request.session_id, err)
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"message": str(err)})
    except MutationValidationError as err:
        logger.warning("Builder mutation schema validation failed session_id=%s error=%s", request.session_id, err)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(err)) from err
    except ValueError as err:
        logger.warning("Builder mutation rejected session_id=%s error=%s", request.session_id, err)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)) from err

    revision = create_revision(db, request.session_id, updated_spec, delta_summary)
    db.commit()
    return BuilderChatResponse(
        chat_reply=chat_reply,
        updated_spec=updated_spec,
        revision_id=revision.revision_id,
        suggested_prompts=suggested_prompts,
    )


@app.post(
    "/api/webhook/vapi",
    response_model=WebhookAck,
    responses={
        400: {"description": "Malformed payload"},
        409: {"description": "Duplicate/replayed event rejected"},
    },
)
def webhook_vapi(payload: VapiWebhookEnvelope, db: Session = Depends(db_dependency)) -> JSONResponse | WebhookAck:
    provider_event_key = f"{payload.message.call.id}:{payload.message.type}"

    if is_duplicate_webhook_event(db, "vapi", provider_event_key):
        duplicate_event = record_webhook_event(
            db,
            provider="vapi",
            provider_event_key=provider_event_key,
            payload=payload.model_dump(mode="json"),
            event_type=payload.message.type,
            processing_status="duplicate",
            result_summary={"reason": "duplicate_event"},
        )
        db.commit()
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=WebhookAck(
                status="duplicate",
                event_id=duplicate_event.event_id,
                message="Duplicate webhook event rejected.",
            ).model_dump(mode="json"),
        )

    result_summary: dict[str, Any] = {"processed_at": datetime.now(timezone.utc).isoformat()}
    if payload.message.type == "tool-calls":
        result_summary["tool_calls"] = [tc.model_dump(mode="json") for tc in payload.message.toolCalls]
    else:
        result_summary["call_id"] = payload.message.call.id

    event = record_webhook_event(
        db,
        provider="vapi",
        provider_event_key=provider_event_key,
        payload=payload.model_dump(mode="json"),
        event_type=payload.message.type,
        processing_status="accepted",
        result_summary=result_summary,
    )
    db.commit()

    return WebhookAck(status="accepted", event_id=event.event_id, message="Webhook event processed.")


@app.post(
    "/api/voice/generate-web-token",
    response_model=WebTokenResponse,
    responses={
        400: {"description": "Invalid revision or missing browser call context"},
        409: {"description": "Stale revision conflict"},
        503: {"description": "Provider unavailable"},
    },
)
def generate_web_token(request: WebTokenRequest, db: Session = Depends(db_dependency)) -> JSONResponse | WebTokenResponse:
    revision = get_revision(db, request.revision_id)
    if revision is None:
        logger.warning("Browser token rejected: missing revision_id=%s", request.revision_id)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Revision not found.")

    latest_for_session = get_latest_revision(db, revision.session_id)
    if latest_for_session is None or latest_for_session.revision_id != revision.revision_id:
        logger.warning(
            "Browser token rejected due to stale revision session_id=%s revision_id=%s latest_revision_id=%s",
            revision.session_id,
            revision.revision_id,
            latest_for_session.revision_id if latest_for_session else None,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Revision is stale. Use the latest revision before starting a browser call.",
        )

    spec = request.spec if request.spec is not None else parse_revision_spec(revision)
    if spec.agent_id != request.agent_id:
        logger.warning(
            "Browser token rejected due to agent mismatch request_agent_id=%s spec_agent_id=%s",
            request.agent_id,
            spec.agent_id,
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Agent id does not match the active spec.")

    assistant = build_vapi_browser_assistant(spec)
    browser_call_session_id = f"browser-{uuid4().hex[:12]}"
    provider_payload = {
        "browser_call_session_id": browser_call_session_id,
        "assistant": assistant,
        "session_id": revision.session_id,
        "revision_id": revision.revision_id,
    }

    try:
        provider = VapiProvider()
        token_result = provider.generate_web_token(provider_payload)
    except RuntimeError as err:
        logger.error("Browser token request failed session_id=%s error=%s", revision.session_id, err)
        session_record = record_browser_call_session(
            db,
            browser_call_session_id=browser_call_session_id,
            session_id=revision.session_id,
            revision_id=revision.revision_id,
            provider="vapi",
            status="failed",
            provider_session_id=None,
            error_message=str(err),
        )
        db.commit()
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=WebTokenResponse(
                status="failed",
                provider="vapi",
                token="",
                expires_in_seconds=0,
                browser_call_session_id=session_record.browser_call_session_id,
                assistant_id="",
                message=str(err),
            ).model_dump(mode="json"),
        )

    session_record = record_browser_call_session(
        db,
        browser_call_session_id=browser_call_session_id,
        session_id=revision.session_id,
        revision_id=revision.revision_id,
        provider="vapi",
        status="initiated",
        provider_session_id=token_result.browser_call_session_id,
        error_message=None,
    )
    db.commit()

    return WebTokenResponse(
        status="ready",
        provider="vapi",
        token=token_result.token,
        expires_in_seconds=token_result.expires_in_seconds,
        browser_call_session_id=session_record.browser_call_session_id,
        assistant_id=token_result.assistant_id,
        message=token_result.message,
    )
