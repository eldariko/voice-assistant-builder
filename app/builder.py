from __future__ import annotations

import json
import logging
from typing import Any
from uuid import uuid4

from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, OpenAIError, RateLimitError
from pydantic import BaseModel, Field, ValidationError

from app.config import get_settings
from app.schemas import VoiceAgentSpec

logger = logging.getLogger(__name__)


class MutationValidationError(ValueError):
    pass


class MutationUnavailableError(RuntimeError):
    pass


class BuilderMutationResult(BaseModel):
    chat_reply: str = Field(..., min_length=1)
    updated_spec: VoiceAgentSpec
    suggested_prompts: list[str] = Field(default_factory=list)


def create_default_spec() -> VoiceAgentSpec:
    return VoiceAgentSpec(
        agent_id=f"agent-{uuid4().hex[:8]}",
        agent_name="Assistant",
        company_name="Alta HQ",
        business_context="General outbound qualification workflow.",
        agent_goal="Qualify leads and book meetings.",
        tone="professional",
        qualification_pipeline=[],
        booking_config=None,
    )


def _default_call_intro_message(spec: VoiceAgentSpec) -> str:
    return f"Hi, I'm {spec.agent_name} from {spec.company_name}. How can I help you today?"


def _request_openai_mutation(current_spec: VoiceAgentSpec, user_message: str) -> BuilderMutationResult:
    settings = get_settings()
    if not settings.openai_api_key:
        raise MutationUnavailableError("Builder mutation unavailable: OPENAI_API_KEY is not configured.")

    prompt_payload = json.dumps(
        {
            "current_spec": current_spec.model_dump(mode="json"),
            "user_message": user_message,
        },
        ensure_ascii=True,
    )

    try:
        client = OpenAI(api_key=settings.openai_api_key)
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            temperature=0,
            response_format=BuilderMutationResult,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a voice-agent builder assistant.\n"
                        "Return structured output with:\n"
                        "1) chat_reply: brief response for the user\n"
                        "2) updated_spec: full VoiceAgentSpec object\n"
                        "3) suggested_prompts: up to 3 short, contextually relevant follow-up "
                        "prompt strings the operator might want to try next (e.g. refining "
                        "tone, adding a qualification question, or configuring booking) based "
                        "on the current spec state and their message, prioritizing whichever "
                        "aspect of the spec seems most relevant or incomplete right now\n\n"
                        "Rules:\n"
                        "- Preserve every field unless explicitly requested to change it.\n"
                        "- Keep updated_spec fully valid against VoiceAgentSpec.\n"
                        "- If the user asks to change how the call opens, set call_intro_message to the exact\n"
                        "  wording they request; if they do not mention the intro, preserve call_intro_message.\n"
                        "- If the user explicitly asks to remove the custom intro, set call_intro_message to null.\n"
                        "- Never omit required fields.\n"
                        "- suggested_prompts must contain at most 3 short, actionable strings "
                        "(or an empty list if nothing relevant comes to mind)."
                    ),
                },
                {"role": "user", "content": prompt_payload},
            ],
        )
    except (APIConnectionError, APITimeoutError, RateLimitError, APIError, OpenAIError) as err:
        logger.error("OpenAI mutation request failed error=%s", err)
        raise MutationUnavailableError("Builder mutation unavailable: OpenAI request failed. Please retry.") from err

    parsed = completion.choices[0].message.parsed if completion.choices else None
    if parsed is None:
        logger.warning("OpenAI returned no structured mutation payload.")
        raise MutationValidationError("Builder mutation failed: model did not return a valid structured payload.")

    return parsed


def _compute_delta(before: VoiceAgentSpec, after: VoiceAgentSpec) -> dict[str, Any]:
    before_dict = before.model_dump(mode="json")
    after_dict = after.model_dump(mode="json")
    changed = {}
    for key, value in after_dict.items():
        if before_dict.get(key) != value:
            changed[key] = {"from": before_dict.get(key), "to": value}
    return {"changed_fields": changed}


def mutate_spec_from_message(
    current_spec: VoiceAgentSpec, user_message: str
) -> tuple[str, VoiceAgentSpec, dict[str, Any], list[str]]:
    message = user_message.strip()
    if not message:
        logger.warning("Rejected empty builder message.")
        raise ValueError("User message cannot be empty.")
    try:
        llm_result = _request_openai_mutation(current_spec, message)
        updated = VoiceAgentSpec.model_validate(llm_result.updated_spec.model_dump(mode="json"))
    except ValidationError as err:
        logger.warning("OpenAI mutation produced invalid spec error=%s", err)
        raise MutationValidationError("Builder mutation failed: updated spec is invalid.") from err

    delta = _compute_delta(current_spec, updated)
    suggested_prompts = list(llm_result.suggested_prompts or [])[:3]
    logger.info("Applied OpenAI builder mutation for agent_id=%s", updated.agent_id)
    return llm_result.chat_reply, updated, delta, suggested_prompts


def compile_vapi_prompt(spec: VoiceAgentSpec) -> str:
    if spec.qualification_pipeline:
        questions = "\n".join(
            f"{index}. Question: {q.question}\n   Criteria: {q.expected_criteria}"
            for index, q in enumerate(spec.qualification_pipeline, start=1)
        )
    else:
        questions = "No qualification questions configured yet. Ask one discovery question before proceeding."

    intro_message = spec.call_intro_message or _default_call_intro_message(spec)
    if spec.call_intro_message:
        opening_behavior = f"Begin the call by delivering this exact introduction: {intro_message}."
    else:
        opening_behavior = (
            f"Begin the call by briefly introducing yourself as {spec.agent_name} from {spec.company_name} "
            "before asking the first question."
        )

    return (
        f"You are {spec.agent_name}, a voice assistant representing {spec.company_name}.\n\n"
        f"Business context:\n{spec.business_context}\n\n"
        f"Objective:\n{spec.agent_goal}\n\n"
        f"Tone: {spec.tone}.\n"
        f"Opening behavior:\n{opening_behavior}\n\n"
        "Conversation rules:\n"
        "1. Ask one question at a time.\n"
        "2. Validate responses against criteria.\n"
        "3. If qualified, trigger book_meeting.\n"
        "4. If unqualified, close politely.\n\n"
        f"Qualification pipeline:\n{questions}"
    )


def build_vapi_browser_assistant(spec: VoiceAgentSpec) -> dict[str, Any]:
    settings = get_settings()
    assistant_name = spec.agent_name.strip() or "Voice Agent"
    intro_message = spec.call_intro_message or _default_call_intro_message(spec)
    return {
        "name": assistant_name,
        "first_message": intro_message,
        "first_message_mode": "assistant-speaks-first",
        "model": {
            "provider": "openai",
            "model": settings.vapi_model,
            "messages": [{"role": "system", "content": compile_vapi_prompt(spec)}],
        },
    }
