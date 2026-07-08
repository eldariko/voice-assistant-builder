from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class QualificationCriteria(BaseModel):
    question: str = Field(..., min_length=1)
    expected_criteria: str = Field(..., min_length=1)


class BookingToolConfig(BaseModel):
    provider: Literal["calendly", "hubspot", "custom"] = "calendly"
    booking_url: str = Field(..., min_length=1)


class VoiceAgentSpec(BaseModel):
    agent_id: str = Field(..., min_length=1)
    agent_name: str = Field(..., min_length=1)
    company_name: str = Field(..., min_length=1)
    business_context: str = Field(..., min_length=1)
    agent_goal: str = Field(..., min_length=1)
    tone: Literal["professional", "friendly", "energetic", "empathetic"] = "professional"
    call_intro_message: str | None = Field(default=None, max_length=500)
    qualification_pipeline: list[QualificationCriteria] = Field(default_factory=list)
    booking_config: BookingToolConfig | None = None


class BuilderChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    user_message: str = Field(..., min_length=1)
    base_revision_id: str | None = None
    current_spec: VoiceAgentSpec | None = None


class BuilderChatResponse(BaseModel):
    chat_reply: str
    updated_spec: VoiceAgentSpec
    revision_id: str
    suggested_prompts: list[str] = Field(default_factory=list)


class WebTokenRequest(BaseModel):
    agent_id: str = Field(..., min_length=1)
    revision_id: str = Field(..., min_length=1)
    spec: VoiceAgentSpec | None = None


class WebTokenResponse(BaseModel):
    status: Literal["ready", "failed"]
    provider: Literal["vapi"]
    token: str
    expires_in_seconds: int
    browser_call_session_id: str
    assistant_id: str
    message: str | None = None


class VapiWebhookToolCall(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)


class VapiWebhookCall(BaseModel):
    id: str
    customer: dict[str, Any] | None = None


class VapiWebhookMessage(BaseModel):
    type: Literal["tool-calls", "end-of-call-report"]
    call: VapiWebhookCall
    toolCalls: list[VapiWebhookToolCall] = Field(default_factory=list)


class VapiWebhookEnvelope(BaseModel):
    message: VapiWebhookMessage


class WebhookAck(BaseModel):
    status: Literal["accepted", "rejected", "duplicate"]
    event_id: str | None = None
    message: str


class SpecRevisionView(BaseModel):
    revision_id: str
    session_id: str
    spec_snapshot: VoiceAgentSpec
    delta_summary: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
