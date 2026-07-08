from __future__ import annotations

import logging
from typing import Any
import requests

from app.config import get_settings
from app.voice.base import TriggerResult, VoiceProvider, WebTokenResult
from vapi import Vapi

logger = logging.getLogger(__name__)


class VapiProvider(VoiceProvider):
    name = "vapi"

    def __init__(self) -> None:
        self.settings = get_settings()
        if not self.settings.vapi_api_key:
            raise RuntimeError("VAPI_API_KEY is required for live mode.")

    def generate_web_token(self, payload: dict[str, Any]) -> WebTokenResult:
        browser_call_session_id = str(payload.get("browser_call_session_id") or "browser-call-unknown")
        assistant_payload = payload.get("assistant")
        assistant_id = self._create_assistant(assistant_payload)
        if not self.settings.vapi_public_key:
            raise RuntimeError("VAPI_PUBLIC_KEY is required for browser calls.")
        return WebTokenResult(
            token=self.settings.vapi_public_key,
            expires_in_seconds=300,
            browser_call_session_id=browser_call_session_id,
            assistant_id=assistant_id,
            message="Browser call token ready.",
        )

    def _create_assistant(self, assistant_payload: Any) -> str:
        if not isinstance(assistant_payload, dict):
            raise RuntimeError("Browser call assistant payload is invalid.")

        try:
            client = Vapi(token=self.settings.vapi_api_key)
            assistant = client.assistants.create(**assistant_payload)
            assistant_id = getattr(assistant, "id", None)
            if not assistant_id:
                assistant_id = getattr(assistant, "assistant_id", None)
            if not assistant_id and isinstance(assistant, dict):
                assistant_id = assistant.get("id") or assistant.get("assistant_id")
            if not assistant_id:
                raise RuntimeError("Vapi assistant creation did not return an assistant id.")
            return str(assistant_id)
        except RuntimeError:
            raise
        except Exception as err:
            logger.error("Vapi assistant creation failed error=%s", err)
            raise RuntimeError("Vapi assistant creation failed.") from err

    def trigger_call(self, payload: dict[str, Any]) -> TriggerResult:
        headers = {
            "Authorization": f"Bearer {self.settings.vapi_api_key}",
            "Content-Type": "application/json",
        }
        logger.info("Sending live Vapi call request target=%s", payload.get("customer", {}).get("number"))
        response = requests.post(
            f"{self.settings.vapi_base_url}/call/phone",
            json=payload,
            headers=headers,
            timeout=15,
        )
        if response.status_code >= 400:
            logger.error("Vapi request failed status=%s body=%s", response.status_code, response.text)
            raise RuntimeError(f"Vapi request failed with status {response.status_code}.")

        data = response.json()
        call_id = str(data.get("id") or data.get("callId") or "vapi-unknown")
        return TriggerResult(
            status="initiated",
            call_id=call_id,
            message="Outbound call initiated via Vapi.",
        )
