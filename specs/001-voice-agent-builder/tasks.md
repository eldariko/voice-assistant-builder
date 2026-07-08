# Tasks: Voice Agent Builder MVP

**Input**: Design documents from `/specs/001-voice-agent-builder/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Tests are REQUIRED for webhook endpoints, schema transitions, and prompt compiler behavior.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US3, US2)
- Include exact file paths in descriptions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize project structure and runtime dependencies

- [x] T001 Create package/app skeleton in `app/__init__.py`, `app/main.py`, `frontend/app.py`, and test folders under `tests/`
- [x] T002 Add runtime dependencies and scripts in `pyproject.toml` (FastAPI, Uvicorn, Streamlit, Pydantic, SQLAlchemy, Requests, OpenAI SDK, pytest)
- [x] T003 [P] Add local environment template in `.env.example` for OpenAI and Vapi credentials
- [x] T004 [P] Add base app configuration loader in `app/config.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure required before any user story

**⚠️ CRITICAL**: No user story work starts until this phase is complete

- [x] T005 Define canonical schema models in `app/schemas.py` (`VoiceAgentSpec`, `QualificationCriteria`, `BookingToolConfig`, request/response DTOs)
- [x] T006 Implement SQLite engine/session setup and tables in `app/database.py` (`BuilderSession`, `SpecRevision`, `BrowserCallSession`, `WebhookEvent`)
- [x] T007 [P] Implement revision repository helpers in `app/database.py` (create revision, fetch latest revision, list revisions)
- [x] T008 [P] Implement provider abstraction contracts in `app/voice/base.py`
- [x] T009 Implement FastAPI app wiring, shared exception handling, and router scaffolding in `app/main.py`
- [x] T010 Implement structured logging and safe error response helpers in `app/main.py` and `app/config.py`

**Checkpoint**: Foundation ready - user stories can begin

---

## Phase 3: User Story 1 - Build Agent Configuration via Chat (Priority: P1) 🎯 MVP

**Goal**: Deliver chat → validated spec mutation → live preview synchronization

**Independent Test**: Issue multi-turn mutation prompts and verify valid updated spec + revision id + synchronized preview on every accepted turn

### Tests for User Story 1 ⚠️

- [x] T011 [P] [US1] Add schema transition unit tests in `tests/unit/test_schemas.py`
- [x] T012 [P] [US1] Add builder mutation unit tests for untouched-field preservation in `tests/unit/test_builder.py`
- [x] T013 [P] [US1] Add builder chat API contract tests for `POST /api/builder/chat` in `tests/contract/test_builder_api.py`
- [x] T014 [US1] Add integration flow test for chat-to-preview sync in `tests/integration/test_chat_to_preview_flow.py`
- [x] T043 [P] [US1] Add concurrent same-session chat mutation integration test in `tests/integration/test_concurrent_chat_updates.py`

### Implementation for User Story 1

- [x] T015 [P] [US1] Implement LLM mutation orchestration in `app/builder.py` with structured output (`chat_reply`, `updated_spec`)
- [x] T016 [US1] Implement revision-aware chat service logic in `app/builder.py` (load current spec, apply validated mutation, persist revision)
- [x] T017 [US1] Implement `POST /api/builder/chat` endpoint in `app/main.py`
- [x] T018 [US1] Implement Streamlit chat pane and request flow in `frontend/app.py`
- [x] T019 [US1] Implement right-pane JSON preview rendering and revision visibility in `frontend/app.py`
- [x] T020 [US1] Implement invalid-mutation failure UX path (no state corruption) in `app/main.py` and `frontend/app.py`
- [x] T044 [US1] Implement optimistic revision precondition handling for `POST /api/builder/chat` in `app/main.py` and `app/builder.py` (reject stale base revision with explicit conflict response)
- [x] T048 [US1] Implement first-time operator onboarding guidance in `frontend/app.py` (`_render_builder_intro()`, rendered from `main()` before the chat history loop) explaining the builder's purpose and the voice agent's configurable capabilities (identity/tone, qualification questions, booking configuration), with optional example-prompt quick-fill buttons, plus a descriptive `st.chat_input(...)` placeholder (FR-015, SC-011)
- [x] T049 [US1] Extend `BuilderMutationResult` with `suggested_prompts: list[str]` and update the OpenAI system prompt in `app/builder.py` (`_request_openai_mutation`) to generate up to 3 short, contextual follow-up prompts in the same structured-output call used for `chat_reply`/`updated_spec` (FR-016)
- [x] T050 [US1] Propagate `suggested_prompts` through `BuilderChatResponse` in `app/schemas.py` and the `POST /api/builder/chat` handler in `app/main.py`, defaulting to an empty list on any mutation failure/unavailability path without surfacing raw errors (FR-016, FR-011)
- [x] T051 [US1] Update `frontend/app.py` to render dynamic `suggested_prompts` as quick-fill buttons after the first chat response (replacing the fixed 3 example buttons for that state), falling back to no dynamic buttons (or static defaults) when `suggested_prompts` is empty, while leaving the static pre-chat-history onboarding intro/placeholder unchanged (FR-016, SC-012)
- [x] T052 [P] [US1] Add unit/contract tests for `suggested_prompts` generation and fallback behavior in `tests/unit/test_builder.py` and `tests/contract/test_builder_api.py` (including OpenAI-unavailable/failure path returning an empty list with no error surfaced) (FR-016, SC-012)

**Checkpoint**: US1 independently demoable

---

## Phase 4: User Story 3 - Process Webhook Events and Tool Actions (Priority: P2)

**Goal**: Validate webhook handling and tool-action processing in simulation-first mode

**Independent Test**: Send tool-calls/end-of-call simulated payloads and verify acknowledgements, dedupe behavior, and persisted event state

### Tests for User Story 3 ⚠️

- [x] T021 [P] [US3] Add webhook contract tests for `POST /api/webhook/vapi` payload variants in `tests/contract/test_webhook_vapi.py`
- [x] T022 [P] [US3] Add duplicate/replay and malformed-payload tests in `tests/contract/test_webhook_vapi.py`
- [x] T023 [US3] Add integration simulation workflow test in `tests/integration/test_simulation_workflow.py`
- [x] T042 [P] [US3] Add deterministic prompt-compiler unit tests in `tests/unit/test_prompt_compiler.py` (stable output ordering, identical output for semantically identical specs)

### Implementation for User Story 3

- [x] T024 [P] [US3] Implement simulator provider adapter in `app/voice/simulator.py`
- [x] T025 [P] [US3] Implement deterministic prompt compiler from `VoiceAgentSpec` in `app/builder.py`
- [x] T026 [US3] Implement webhook event parser + validator + dedupe checks in `app/main.py` and `app/database.py`
- [x] T027 [US3] Implement tool-call action processing and event persistence in `app/main.py`
- [x] T028 [US3] Implement `POST /api/webhook/vapi` endpoint acknowledgment contract in `app/main.py`
- [x] T029 [US3] Implement Streamlit simulator console controls and event log display in `frontend/app.py`
- [x] T053 [US3] Remove the Streamlit "Simulator Console" manual UI controls (`_render_simulator_controls()` and its call site) from `frontend/app.py` per user request — the real `/api/webhook/vapi` endpoint, `app/voice/simulator.py` provider adapter, and all backend webhook contract/integration tests remain unchanged and are still required (supersedes the UI portion of T029 only).

**Checkpoint**: US1 + US3 independently demoable

---

## Phase 5: User Story 2 - Start and Observe Browser Voice Call (Priority: P3)

**Goal**: Add browser-based call startup via Streamlit with simple Vapi Web SDK integration

**Independent Test**: Start browser call sessions from Streamlit; verify SDK load, mic permission handling, status/session-id responses, and graceful failure handling

### Tests for User Story 2 ⚠️

- [x] T030 [P] [US2] Add web-token contract tests for browser start flows in `tests/contract/test_web_token.py`
- [x] T031 [P] [US2] Add failure-path tests (provider unavailable/mic denied) in `tests/contract/test_web_token.py`
- [x] T045 [P] [US2] Add stale-revision browser-call contract tests in `tests/contract/test_web_token.py`

### Implementation for User Story 2

- [x] T032 [P] [US2] Implement Vapi browser-call adapter in `app/voice/vapi.py`
- [x] T033 [US2] Implement browser call startup orchestration (token generation, init payload compile) in `app/builder.py` and `app/voice/base.py`
- [x] T034 [US2] Implement `POST /api/voice/generate-web-token` endpoint in `app/main.py`
- [x] T035 [US2] Implement UI call controls with a `Start Web Call` action and Streamlit HTML/JS component integration in `frontend/app.py`
- [x] T036 [US2] Persist browser call session lifecycle records in `app/database.py` and surface outcomes in `frontend/app.py`
- [x] T046 [US2] Enforce latest-revision validation before `POST /api/voice/generate-web-token` execution in `app/builder.py` and `app/main.py`

### Configurable Call Intro (FR-017 / SC-013)

**Purpose**: Make the voice agent's first spoken line operator-controllable via a `call_intro_message` field on `VoiceAgentSpec`. Affects the schema, prompt compiler, Vapi assistant builder, and LLM mutation prompt.

- [ ] T054 [P] [US2] Add `call_intro_message: str | None = None` to `VoiceAgentSpec` in `app/schemas.py` (optional, nullable, backward-compatible — null preserves existing auto-generated intro behavior); update `contracts/openapi.yaml` `VoiceAgentSpec` schema with the new nullable field and `maxLength: 500` description (FR-017)
- [ ] T055 [US2] Update `build_vapi_browser_assistant` in `app/builder.py` to use `spec.call_intro_message` verbatim as the Vapi `first_message` parameter when set; fall back to `f"Hi, I'm {spec.agent_name} from {spec.company_name}. How can I help you today?"` when null (FR-017) — **depends on T054**
- [ ] T056 [US2] Update `compile_vapi_prompt` in `app/builder.py`: when `spec.call_intro_message` is set, replace the hardcoded `"Begin the call by briefly introducing yourself as {agent_name} from {company_name}"` opening-behavior clause with `"Begin the call by delivering this exact introduction: {call_intro_message}"`; when null, leave the existing clause unchanged (FR-017) — **depends on T054**
- [ ] T057 [US1/US2] Update the OpenAI system prompt in `_request_openai_mutation` (`app/builder.py`) to inform the LLM about `call_intro_message`: (a) when the operator's message references call opening, greeting, or introduction phrasing, set `call_intro_message` with the verbatim requested text; (b) when no intro instruction is given, preserve `call_intro_message` unchanged from the current spec; (c) null is valid when the operator explicitly asks to remove the custom intro (FR-017) — **depends on T054**
- [ ] T058 [P] [US2] Add tests for configurable call intro in `tests/unit/test_builder.py` and `tests/contract/test_web_token.py`: (a) unit: `build_vapi_browser_assistant` with `call_intro_message` set → `first_message` matches verbatim; (b) unit: `build_vapi_browser_assistant` with `call_intro_message` null → auto-generated fallback used; (c) unit: `compile_vapi_prompt` with `call_intro_message` set → system prompt contains verbatim intro instruction; (d) unit: `compile_vapi_prompt` null → existing hardcoded clause unchanged; (e) contract: `VoiceAgentSpec` with `call_intro_message` accepted in `WebTokenRequest.spec` (FR-017, SC-013) — **depends on T054, T055, T056**

**Checkpoint**: All user stories independently functional

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final hardening and interview demo readiness

- [x] T037 [P] Finalize API contract alignment checks between implementation and `specs/001-voice-agent-builder/contracts/openapi.yaml`
- [x] T038 [P] Tune safe error messaging and logging consistency across `app/main.py`, `app/builder.py`, and `app/voice/*.py`
- [x] T039 Update usage/run guidance in project `README.md` to match `specs/001-voice-agent-builder/quickstart.md`
- [x] T040 Execute full test suite and fix failing coverage gaps in `tests/`
- [x] T041 Run quickstart validation scenarios from `specs/001-voice-agent-builder/quickstart.md`
- [x] T047 [US1] Replace rule-based chat mutation path with OpenAI structured output + explicit unavailable/failure handling in `app/builder.py`, `app/main.py`, and related tests

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies
- **Phase 2 (Foundational)**: Depends on Phase 1 - blocks all stories
- **Phase 3 (US1)**: Depends on Phase 2
- **Phase 4 (US3)**: Depends on US1 completion (simulation-first sequencing)
- **Phase 5 (US2)**: Depends on US3 completion (real-call integration after simulation)
- **Phase 6 (Polish)**: Depends on target story completion

### User Story Dependencies

- **US1 (P1)**: No dependency on other user stories
- **US3 (P2)**: Depends on US1 state/revision and compiled prompt behavior
- **US2 (P3)**: Depends on US3 simulation validation and provider abstraction readiness

### Parallel Opportunities

- Setup tasks marked [P] can run in parallel
- Foundational tasks T007 and T008 can run in parallel after T005/T006 start
- In US1, T011-T013 can run in parallel
- In US3, T021-T022 and T024-T025 can run in parallel
- In US2, T030-T031 and T032 can run in parallel
- In Configurable Call Intro: T054 is prerequisite; T055, T056, T057 can run in parallel after T054; T058 can run in parallel with T057 after T055 and T056 complete

## Implementation Strategy

### MVP First (Interview-safe path)

1. Complete Phases 1-2
2. Deliver US1 (chat → spec → preview)
3. Deliver US3 (webhook simulation)
4. Deliver US2 (browser Vapi Web SDK call)
5. Deliver Configurable Call Intro (T054 → T055/T056/T057 in parallel → T058)
6. Finish Phase 6 polish and demo flow
