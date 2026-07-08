import pytest
from pydantic import ValidationError

from app.schemas import VoiceAgentSpec


def test_voice_agent_spec_defaults_and_validation() -> None:
    spec = VoiceAgentSpec(
        agent_id="agent-1",
        agent_name="Ava",
        company_name="Alta HQ",
        business_context="Outbound calls",
        agent_goal="Book demos",
    )
    assert spec.tone == "professional"
    assert spec.qualification_pipeline == []


def test_voice_agent_spec_rejects_invalid_tone() -> None:
    with pytest.raises(ValidationError):
        VoiceAgentSpec(
            agent_id="agent-1",
            agent_name="Ava",
            company_name="Alta HQ",
            business_context="Outbound calls",
            agent_goal="Book demos",
            tone="casual",  # type: ignore[arg-type]
        )

