from app.builder import compile_vapi_prompt
from app.schemas import QualificationCriteria, VoiceAgentSpec


def _spec() -> VoiceAgentSpec:
    return VoiceAgentSpec(
        agent_id="agent-compiler",
        agent_name="Nora",
        company_name="Alta HQ",
        business_context="B2B outbound qualification",
        agent_goal="Qualify and book meetings",
        tone="friendly",
        qualification_pipeline=[
            QualificationCriteria(question="What CRM do you use?", expected_criteria="Has a CRM in place."),
            QualificationCriteria(question="What is your monthly budget?", expected_criteria="At least $5,000."),
        ],
        booking_config=None,
    )


def test_prompt_compiler_is_deterministic_for_identical_specs() -> None:
    first = compile_vapi_prompt(_spec())
    second = compile_vapi_prompt(_spec())
    assert first == second


def test_prompt_compiler_preserves_qualification_ordering() -> None:
    prompt = compile_vapi_prompt(_spec())
    first_idx = prompt.index("1. Question: What CRM do you use?")
    second_idx = prompt.index("2. Question: What is your monthly budget?")
    assert first_idx < second_idx


def test_prompt_compiler_requires_an_opening_introduction() -> None:
    prompt = compile_vapi_prompt(_spec())
    assert "introducing yourself as Nora from Alta HQ" in prompt
