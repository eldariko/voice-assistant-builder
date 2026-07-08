from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class WebTokenResult:
    token: str
    expires_in_seconds: int
    browser_call_session_id: str
    assistant_id: str
    message: str


@dataclass(frozen=True)
class TriggerResult:
    status: str
    call_id: str
    message: str


class VoiceProvider(ABC):
    name: str

    @abstractmethod
    def generate_web_token(self, payload: dict[str, Any]) -> WebTokenResult:
        raise NotImplementedError

    @abstractmethod
    def trigger_call(self, payload: dict[str, Any]) -> TriggerResult:
        raise NotImplementedError
