import pytest

from app.builder import (
    MutationUnavailableError,
    build_vapi_browser_assistant,
    compile_vapi_prompt,
    create_default_spec,
    mutate_spec_from_message,
)


def test_mutation_updates_only_requested_fields() -> None:
    base = create_default_spec()
    original_company = base.company_name
    original_goal = base.agent_goal

    _, updated, delta, _ = mutate_spec_from_message(base, "Change the agent name to David")

    assert updated.agent_name == "David"
    assert updated.company_name == original_company
    assert updated.agent_goal == original_goal
    assert "agent_name" in delta["changed_fields"]
    assert "company_name" not in delta["changed_fields"]


def test_mutation_adds_budget_qualification() -> None:
    base = create_default_spec()
    _, updated, _, _ = mutate_spec_from_message(base, "Set budget threshold to $10000")

    assert len(updated.qualification_pipeline) == 1
    assert "$10,000" in updated.qualification_pipeline[0].expected_criteria


def test_mutation_returns_suggested_prompts_capped_at_three() -> None:
    base = create_default_spec()
    _, _, _, suggested_prompts = mutate_spec_from_message(base, "Change the agent name to David")

    assert isinstance(suggested_prompts, list)
    assert len(suggested_prompts) <= 3


def test_mutation_fails_when_openai_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    base = create_default_spec()

    with pytest.raises(MutationUnavailableError):
        mutate_spec_from_message(base, "Change name to Alex")


def test_browser_assistant_starts_with_self_introduction() -> None:
    assistant = build_vapi_browser_assistant(create_default_spec())

    assert assistant["first_message"] == "Hi, I'm Assistant from Alta HQ. How can I help you today?"
    assert assistant["first_message_mode"] == "assistant-speaks-first"


def test_browser_assistant_uses_configured_call_intro_verbatim() -> None:
    spec = create_default_spec()
    spec.call_intro_message = "Hello, I'm Assistant from Alta HQ."

    assistant = build_vapi_browser_assistant(spec)

    assert assistant["first_message"] == "Hello, I'm Assistant from Alta HQ."


def test_prompt_compiler_uses_configured_call_intro_verbatim() -> None:
    spec = create_default_spec()
    spec.call_intro_message = "Hello, I'm Assistant from Alta HQ."

    prompt = compile_vapi_prompt(spec)

    assert "Hello, I'm Assistant from Alta HQ." in prompt
