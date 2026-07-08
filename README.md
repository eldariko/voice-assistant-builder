# Voice Agent Builder MVP

Simulation-first MVP for building and testing a voice agent workflow:
1. chat -> spec mutation -> live JSON preview
2. webhook simulation (tool-calls and end-of-call-report)
3. browser-based Vapi Web SDK call start inside Streamlit

## Prerequisites

- Python environment compatible with project runtime
- Environment variables configured:
  - `OPENAI_API_KEY` (required for builder runtime flows)
  - `VAPI_API_KEY` (server key for assistant creation)
  - `VAPI_PUBLIC_KEY` (browser key for the Vapi Web SDK)
  - optional: `VAPI_BASE_URL`, `VAPI_MODEL`, `SQLITE_URL`, `BACKEND_BASE_URL`, `LOG_LEVEL`

## Setup

1. Install dependencies:
   `pip install -e .`
2. Start API:
   `uvicorn app.main:app --reload`
3. Start UI:
   `streamlit run frontend/app.py`

Default local endpoints:
- Backend: `http://localhost:8000`
- UI: `http://localhost:8501`

## Quick Validation Flow

### A) Chat -> Spec -> Preview
- Send `POST /api/builder/chat` with `session_id` and `user_message`
- Confirm `chat_reply`, `updated_spec`, and `revision_id` are returned
- Confirm right-pane JSON updates after each accepted mutation

### B) Webhook Simulation
- Send valid `tool-calls` and `end-of-call-report` payloads to `POST /api/webhook/vapi`
- Re-send the same payload to verify duplicate handling (`409`)
- Send malformed payload to verify rejection (`400`)

### C) Start Browser Call
- Send `POST /api/voice/generate-web-token` with `agent_id`, `revision_id`, and the current `spec`
- In Streamlit, click **Start Web Call**, then click the **Open Web Call in a new tab** link
  - Note: the widget is served on its own top-level page (`GET /web-call`) instead of an embedded
    Streamlit iframe, because `components.html` iframes do not grant microphone permission and
    would silently block `getUserMedia`, making the widget button appear unresponsive.
- On the new tab, click the floating Vapi widget button and confirm the browser prompts for microphone access
- Confirm the UI shows a browser call session id and safe fallback messaging when credentials are missing

### D) Browser Call Failure Handling
- Deny microphone access or use an unsupported browser
- Confirm the widget shows a safe error message
- Confirm the builder state remains intact and the current spec preview is unchanged

## Running Tests

Run full suite:
`pytest -q`

## Contract and Spec Artifacts

- OpenAPI contract: `specs/001-voice-agent-builder/contracts/openapi.yaml`
- Data model: `specs/001-voice-agent-builder/data-model.md`
- Quickstart scenarios: `specs/001-voice-agent-builder/quickstart.md`
