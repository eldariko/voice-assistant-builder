from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from app.voice.base import TriggerResult, VoiceProvider, WebTokenResult

logger = logging.getLogger(__name__)


class SimulatorProvider(VoiceProvider):
    name = "simulator"

    def generate_web_token(self, payload: dict[str, Any]) -> WebTokenResult:
        browser_call_session_id = str(payload.get("browser_call_session_id") or f"sim-browser-{uuid4().hex[:10]}")
        return WebTokenResult(
            token=f"sim-token-{uuid4().hex[:12]}",
            expires_in_seconds=300,
            browser_call_session_id=browser_call_session_id,
            assistant_id=f"sim-assistant-{uuid4().hex[:10]}",
            message="Simulation browser token ready.",
        )

    def trigger_call(self, payload: dict[str, Any]) -> TriggerResult:
        call_id = f"sim-{uuid4().hex[:10]}"
        logger.info("Simulator call initiated call_id=%s target=%s", call_id, payload.get("customer", {}).get("number"))
        return TriggerResult(
            status="initiated",
            call_id=call_id,
            message="Simulation call initiated successfully.",
        )
