# Implementation Plan: Voice Agent Builder MVP

**Branch**: `[001-voice-agent-builder]` | **Date**: 2026-07-07 | **Spec**: `specs/001-voice-agent-builder/spec.md`

**Input**: Feature specification from `/specs/001-voice-agent-builder/spec.md`

## Summary

Build an interview-ready, simulation-first Voice Agent Builder MVP that delivers
chat-driven schema mutations with live right-pane preview first (US1), then
webhook/tool-call simulation (US3), and finally browser-based Vapi Web SDK call
startup from Streamlit via a simple HTML/JS component (US2). The implementation
keeps `VoiceAgentSpec` as the single source of truth, preserves provider
abstraction boundaries, and enforces deterministic testing of schema
transitions, webhook handling, and prompt compilation. As part of US1, the
builder chat workspace also surfaces first-time operator onboarding guidance
(builder purpose + configurable capability overview: identity/tone,
qualification questions, booking configuration) and a descriptive chat input
placeholder, so new operators can self-orient without external documentation
(FR-015, SC-011). US1 additionally generates dynamic, conversation-aware
example follow-up prompt suggestions (up to 3) after each accepted chat
mutation, produced in the same OpenAI structured-output call already used for
spec mutation, with graceful static/empty fallback on failure (FR-016,
SC-012).

## Technical Context

**Language/Version**: Python (project baseline: `>=3.14`; constitution compatibility: `>=3.10`)

**Primary Dependencies**: FastAPI, Uvicorn, Streamlit, Pydantic, SQLAlchemy, OpenAI SDK, Vapi Web SDK browser-init integration

**Storage**: SQLite (local), Streamlit session state for browser-call persistence, JSON payload persistence for test fixtures

**Testing**: Pytest (unit + integration + webhook simulation contract checks)

**Target Platform**: Local development on Windows/macOS/Linux; deployable as single backend + Streamlit app

**Project Type**: Web-service backend + Streamlit UI (single repository)

**Performance Goals**: 
- Chat update round-trip to UI preview under 2s (SC-009)
- Webhook acknowledgement under 1s in simulation mode (SC-010)
- Browser call-start response under 5s (SC-003)

**Constraints**:
- Simulation-first delivery order is mandatory (US1 → US3 → US2)
- Browser-init call flow inside Streamlit; no PSTN dial-out or server-side trigger-call orchestration
- Vapi-first for browser call integration while preserving abstraction
- No raw exception traces in UI responses
- 3-day interview scope; prioritize deterministic demoability over breadth

**Scale/Scope**:
- Single operator session focus, with revision tracking per session
- Dozens of local simulated webhook events per run
- MVP scope limited to one provider adapter in active use (Vapi)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Pre-Phase 0 Gate

- [x] All feature behavior is represented as validated schema mutations (single source of truth).
- [x] Voice provider logic is behind a provider-agnostic abstraction and supports local simulation.
- [x] Test-first scope is defined for webhook endpoints, schema transitions, and prompt compiler logic.
- [x] UI scope preserves dual-pane behavior with real-time schema feedback (if UI is in scope).
- [x] Architecture avoids unnecessary framework complexity and documents any exception to KISS.
- [x] Onboarding guidance (FR-015) is static, presentation-only content rendered in the existing chat
      pane (no new schema, endpoint, or state machine); satisfies KISS by avoiding config-driven or
      dynamic hint infrastructure for MVP.
- [x] Dynamic suggested-prompt generation (FR-016/SC-012) stays within KISS bounds: no new endpoint,
      no new external service, and no extra network round-trip. It extends the existing structured
      OpenAI response model (`BuilderMutationResult` in `app/builder.py`) with one additional
      optional-in-spirit field (`suggested_prompts: list[str]`) produced in the SAME LLM call already
      used for spec mutation, propagated through the existing `BuilderChatResponse` contract as one
      added field, with safe static/empty fallback on failure (never a raw error, per FR-011).

### Post-Phase 1 Re-check

- [x] Data model keeps `VoiceAgentSpec` canonical and revision-driven.
- [x] Contracts separate simulation and live-provider flows without bypassing abstraction.
- [x] Quickstart validates webhook simulation before browser web-call enablement.
- [x] No constitution gate violations require exception tracking.
- [x] Onboarding guidance (FR-015/SC-011) required no changes to `VoiceAgentSpec`, contracts, or
      quickstart flow ordering; implemented purely in `frontend/app.py` as chat-pane presentation.
- [x] Dynamic suggested-prompt generation (FR-016/SC-012) requires no changes to `VoiceAgentSpec` or
      the canonical mutation flow; it adds a single additive field to `BuilderChatResponse` and to
      `contracts/openapi.yaml`, keeping backward compatibility for any consumer ignoring the field.
- [ ] Configurable call intro (FR-017/SC-013): `call_intro_message` added as an optional nullable
      field to `VoiceAgentSpec`; backward-compatible (existing configs with null behave identically
      to current behavior). No new endpoint, no new schema entity, no extra LLM call. Satisfies KISS
      — single field addition, two-function update in `app/builder.py`.

## Project Structure

### Documentation (this feature)

```text
specs/001-voice-agent-builder/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── openapi.yaml
└── tasks.md
```

### Source Code (repository root)
```text
app/
├── __init__.py
├── config.py
├── schemas.py
├── database.py
├── builder.py
├── voice/
│   ├── base.py
│   ├── vapi.py
│   └── simulator.py
└── main.py

frontend/
└── app.py

tests/
├── unit/
│   ├── test_schemas.py
│   └── test_builder.py
├── contract/
│   ├── test_builder_api.py
│   ├── test_webhook_vapi.py
│   └── test_web_token.py
└── integration/
    ├── test_chat_to_preview_flow.py
    └── test_simulation_workflow.py
```

**Structure Decision**: Use a single-repo Python service + Streamlit UI layout
that mirrors the user-provided plan while refining `voice.py` into a dedicated
`voice/` adapter package to keep provider abstraction explicit.

## Technical Approach: Dynamic Suggested Prompts (US1, FR-016/SC-012)

Small, additive change to the existing US1 chat mutation flow — not a new
architecture:

1. **`app/builder.py`**: Extend `BuilderMutationResult` with
   `suggested_prompts: list[str] = Field(default_factory=list)` (up to 3 short,
   contextual follow-up prompt strings). Update the `_request_openai_mutation`
   system prompt instructions to also request `suggested_prompts` in the same
   structured `client.beta.chat.completions.parse` call already used for
   `chat_reply`/`updated_spec` (no extra network round-trip). On any mutation
   failure/unavailability path (`MutationUnavailableError`,
   `MutationValidationError`), no suggestions are generated; callers fall back
   to an empty list/static defaults per FR-011.
2. **`app/schemas.py`**: Add `suggested_prompts: list[str] = Field(default_factory=list)`
   to `BuilderChatResponse`.
3. **`app/main.py`**: Propagate `llm_result`/mutation result `suggested_prompts`
   (defaulting to `[]` on any failure) into the `BuilderChatResponse` returned
   from `POST /api/builder/chat`.
4. **`frontend/app.py`**: Store `suggested_prompts` from each chat response in
   session state and render them as clickable quick-fill buttons after the
   first chat response, replacing the fixed 3 example buttons for that state.
   The static onboarding capability-explanation text, static example buttons
   for the pre-chat-history state, and the chat input placeholder are
   unchanged (still governed by FR-015/SC-011). If `suggested_prompts` is
   empty (fallback case), no dynamic buttons are rendered — no error is shown.

This reuses the existing OpenAI call, the existing chat response contract
(one added optional-with-default field), and the existing chat pane — no new
endpoints, schemas, or external services.

## Technical Approach: Configurable Call Intro (US2, FR-017/SC-013)

Small, additive change to the existing US2 browser-call flow — not a new
architecture:

1. **`app/schemas.py`**: Add `call_intro_message: str | None = None` to
   `VoiceAgentSpec`. Optional, nullable, backward-compatible (null = auto-
   generated fallback). No migration needed; existing records without the field
   default to null.

2. **`app/builder.py` — `build_vapi_browser_assistant`**: When
   `spec.call_intro_message` is set (non-null, non-empty), use it verbatim as
   the Vapi `first_message` parameter. When null, fall back to the current
   auto-generated string: `f"Hi, I'm {spec.agent_name} from {spec.company_name}.
   How can I help you today?"`.

3. **`app/builder.py` — `compile_vapi_prompt`**: When `spec.call_intro_message`
   is set, replace the hardcoded `"Begin the call by briefly introducing yourself
   as {agent_name} from {company_name}"` opening-behavior clause with
   `"Begin the call by delivering this exact introduction: {call_intro_message}"`.
   When null, the existing clause is used unchanged.

4. **`app/builder.py` — `_request_openai_mutation` system prompt**: Extend the
   rules section to inform the LLM about `call_intro_message`: when the operator's
   message references call opening, greeting, or introduction phrasing, the LLM
   should set `call_intro_message` with the requested verbatim text; when the
   operator's message does not reference the intro, `call_intro_message` must be
   preserved unchanged from the current spec. Clearing the field (setting to null)
   is valid when the operator explicitly asks to remove the custom intro.

5. **`specs/001-voice-agent-builder/contracts/openapi.yaml`**: `call_intro_message`
   added as a nullable, optional property on `VoiceAgentSpec` (maxLength: 500).
   Additive change; consumers that ignore the field are unaffected.

This touches three locations in one existing file (`app/builder.py`) and one
schema file (`app/schemas.py`) — no new endpoints, services, or state machines.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | N/A | N/A |
