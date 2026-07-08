# Feature Specification: Voice Agent Builder

**Feature Branch**: `[001-voice-agent-builder]`

**Created**: 2026-07-07

**Status**: Draft

**Input**: User description: "Pivot Voice Agent Builder from outbound PSTN phone calls to Vapi Web SDK (WebRTC) browser calls inside Streamlit."

## Clarifications

### Session 2026-07-07

- Q: Which provider is primary for MVP delivery? → A: Vapi-first.
- Q: What implementation strategy should MVP follow? → A: Simulation-first before live browser call enablement.
- Q: What is the required delivery order? → A: Prioritize chat → spec → preview, then webhook simulation, then live browser call enablement.

### Session 2026-07-08

- Q: Should operator-facing onboarding guidance (explaining what the builder does and which capabilities the voice agent supports) be a formal MUST requirement with an acceptance criterion, or remain an undocumented UI enhancement? → A: Formal MUST requirement under the conversational workspace (User Story 1), since unclear onboarding directly blocks first-time operators from understanding available capabilities and slows first-configuration time (SC-001).
- Q: Should the onboarding guidance content be static (fixed capability list) or dynamically personalized to the current configuration state? → A: Static baseline capability list for MVP; dynamic, configuration-aware hints are deferred to a future iteration.
- Q: Are clickable example-prompt shortcuts (quick-fill sample messages) a required MVP capability or an optional convenience? → A: Optional convenience; not required for acceptance, but the chat input MUST have clear, descriptive placeholder guidance.

### Session 2026-07-08b

- Q: Should the onboarding example-prompt suggestions remain static or become dynamic/contextual based on conversation state? → A: Dynamic — suggestions MUST be regenerated after each chat turn based on the current agent configuration and conversation context, using the same LLM provider (OpenAI) already used for spec mutation. The static onboarding capability-explanation text and chat input placeholder remain static (unaffected). This supersedes the "dynamic hints deferred" portion of the 2026-07-08 assumption for the example-prompt-suggestions element specifically.
- Q: What happens if suggestion generation fails or OpenAI is unavailable? → A: Fall back gracefully to the original static example set (or omit suggestions) without blocking or breaking the core chat mutation response; suggestion failures must never surface as user-facing errors or break the chat flow (must not violate FR-011 safe-error-messaging principle).
- Q: How many suggestions should be generated? → A: Up to 3 short, actionable follow-up prompt suggestions (consistent with the existing UI showing 3 example buttons).

### Session 2026-07-08c

- Q: Should the intro spoken at call start be hardcoded or configurable from chat? → A: Configurable from chat via a `call_intro_message` field.
- Q: Should the configured intro be spoken verbatim or lightly rewritten by the model? → A: Verbatim.
- Q: Should the intro field control both the assistant's first spoken line and the prompt guidance? → A: Yes; both should reflect the same configured intro when present.

### Session 2026-07-08c

- Q: Should the voice agent's call introduction text be operator-configurable, or always auto-generated from `agent_name` and `company_name`? → A: Operator-configurable. The operator MUST be able to set the exact text the agent speaks at the start of a browser call via a dedicated `call_intro_message` field on the canonical configuration; the system MUST use that text verbatim as the Vapi `first_message` parameter and reflect it in the system-prompt opening-behavior instruction. When `call_intro_message` is null or unset, the system MUST fall back to an auto-generated introduction derived from `agent_name` and `company_name` (preserving existing behavior). This supersedes the hardcoded intro in `build_vapi_browser_assistant`.
- Q: Is `call_intro_message` a verbatim string or a template with interpolation tokens? → A: Verbatim — the exact text provided by the operator is what the agent speaks; no token interpolation is performed by the system.
- Q: Does `call_intro_message` control both the Vapi `first_message` parameter AND the system-prompt opening-behavior instruction, or only one? → A: Both. When `call_intro_message` is set, it replaces the hardcoded `first_message` in `build_vapi_browser_assistant` and also replaces the static "introducing yourself as {agent_name} from {company_name}" clause in the `compile_vapi_prompt` system-prompt opening-behavior instruction, so neither the TTS output nor the LLM instruction contradicts the configured text.

## User Scenarios & Testing *(mandatory)*

MVP priority order for delivery is US1 → US3 → US2.

### User Story 1 - Build Agent Configuration via Chat (Priority: P1)

As an operator, I can describe or modify a voice agent in natural language and immediately receive an updated, validated agent configuration.

**Why this priority**: This is the core product value; without reliable configuration editing there is no usable builder workflow.

**Independent Test**: Submit a series of chat instructions that create and then modify an agent profile; confirm each response returns a valid updated configuration and reflects requested changes.

**Acceptance Scenarios**:

1. **Given** an empty session, **When** the operator submits initial agent requirements, **Then** the system returns a complete valid agent configuration and a clear assistant response.
2. **Given** an existing configuration, **When** the operator requests a specific change, **Then** only the intended fields are updated and the result remains valid.
3. **Given** an invalid or contradictory instruction, **When** the operator submits it, **Then** the system returns a clear error or correction request without corrupting saved configuration state.
4. **Given** a new session with no chat history, **When** the operator opens the builder workspace, **Then** the system displays onboarding guidance describing the builder's purpose and the voice agent's configurable capabilities (identity/tone, qualification questions, booking configuration), and the chat input shows clear, descriptive placeholder text for describing desired changes.
5. **Given** an accepted chat mutation, **When** the response is returned, **Then** the system includes up to 3 contextually relevant example follow-up prompts reflecting the current configuration and conversation state.
6. **Given** the suggestion-generation step fails or the LLM is unavailable, **When** the chat mutation still succeeds, **Then** the system falls back to default static suggestions (or omits them) without surfacing an error to the operator.
7. **Given** the operator configures a custom call intro in chat, **When** the browser call starts, **Then** the assistant speaks that intro verbatim as the first utterance and the prompt guidance reflects the same intro.

---

### User Story 2 - Start and Observe Browser Voice Call (Priority: P3)

As an operator, I can start a test voice call directly from the browser using the current configuration and track call lifecycle updates.

**Why this priority**: Browser-based WebRTC calling keeps the operator inside the Streamlit workspace and avoids the added complexity of PSTN dial-out for the MVP.

**Independent Test**: Use a prepared configuration to start a browser call and verify SDK load success, microphone permission handling, call state updates, and a unique call/session identifier.

**Acceptance Scenarios**:

1. **Given** a valid configuration and an allowed browser, **When** the operator starts a call from the Streamlit interface, **Then** the system loads the Vapi Web SDK, requests microphone access, and shows call start status with a unique session identifier.
2. **Given** the browser call begins, **When** the assistant takes the first turn, **Then** it speaks the configured `call_intro_message` verbatim as its first utterance if that field is set in the agent configuration; when `call_intro_message` is null, it introduces itself briefly using the configured agent and company name; in both cases the introduction precedes the first qualification question.
3. **Given** microphone permission is denied or unavailable, **When** the operator starts a browser call, **Then** the system shows clear guidance and does not leave a partially active call session.
4. **Given** the SDK fails to load or the browser is unsupported, **When** the operator starts a browser call, **Then** the system provides a graceful fallback message and preserves the current builder state.

---

### User Story 3 - Process Webhook Events and Tool Actions (Priority: P2)

As an operator, I can rely on inbound event handling to process call outcomes and tool actions (for example, booking actions) with traceable state updates.

**Why this priority**: Simulation of webhook and tool behavior is the highest-leverage validation step after core builder flow, and must be complete before live browser-call enablement.

**Independent Test**: Submit simulated webhook payloads for tool-call and end-of-call events, then verify expected acknowledgements and state/log updates.

**Acceptance Scenarios**:

1. **Given** a valid tool-call event payload, **When** the webhook is received, **Then** the system executes or simulates the tool action and records the result.
2. **Given** a valid call-completion event payload, **When** the webhook is received, **Then** the system records call outcome details and confirms receipt.
3. **Given** a malformed event payload, **When** the webhook is received, **Then** the system rejects it with clear error information and preserves system integrity.

---

### Edge Cases

- What happens when two chat updates arrive nearly simultaneously for the same session?
- How does the system handle missing required fields in a partially built configuration?
- How does the system behave when a webhook event is duplicated or replayed?
- What happens when a browser call is started from a stale configuration revision?
- What happens when the browser denies microphone access or has no available input device?
- What happens when the Vapi Web SDK fails to load or the browser does not support the required WebRTC capabilities?
- How are unsupported tool-action payloads handled without breaking the call event pipeline?
- What happens when example-prompt suggestion generation fails or times out?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST maintain a single canonical agent configuration per active session and enforce validation on every mutation.
- **FR-002**: The system MUST accept natural-language operator instructions and return both a user-facing assistant reply and an updated validated configuration object.
- **FR-003**: The system MUST preserve configuration continuity across chat turns within the same session.
- **FR-004**: The system MUST compile the canonical configuration into a deterministic execution prompt artifact for call handling.
- **FR-005**: The system MUST support browser-based call initiation from the Streamlit interface using the current configuration and the Vapi Web SDK.
- **FR-006**: The system MUST return browser call initiation outcomes that include status and a unique call/session identifier.
- **FR-007**: The system MUST expose an inbound event endpoint to process provider callbacks for tool actions and call completion events.
- **FR-008**: The system MUST support offline simulation mode for browser call and webhook flows without external provider dependencies.
- **FR-009**: The system MUST record each configuration mutation with a unique revision identifier and timestamp for traceability.
- **FR-010**: The system MUST provide a dual-pane operator workspace where conversation and configuration view remain synchronized, with chat-to-preview propagation completing within 2 seconds for 95% of local MVP runs, and expose a **Start Web Call** button that initializes the Vapi Web SDK in the browser.
- **FR-011**: The system MUST prevent raw internal error traces from being shown in the operator interface and return user-safe failure messages.
- **FR-012**: The system MUST provide deterministic handling for duplicate or out-of-order inbound events.
- **FR-013**: The MVP MUST enforce simulation-first delivery gates before enabling live browser calls: (a) end-to-end chat-to-spec-to-preview behavior is stable, and (b) webhook and tool-call behaviors are validated in simulation.
- **FR-014**: The MVP MUST use the Vapi Web SDK as the first call-experience path while preserving provider-abstraction boundaries for future adapters.
- **FR-015**: The system MUST present operator-facing onboarding guidance in the builder chat workspace that explains the builder's purpose and lists the voice agent's configurable capabilities (identity/tone, qualification questions, booking configuration), and MUST provide clear, descriptive placeholder text on the chat input describing how to request changes.
- **FR-016**: The system MUST generate contextual, conversation-aware example follow-up prompt suggestions (up to 3) after each accepted chat mutation, using the LLM provider (OpenAI) already used for spec mutation, reflecting the current agent configuration and conversation history; if suggestion generation is unavailable or fails, the system MUST gracefully fall back to a safe default set of static suggestions (or omit suggestions) without exposing raw errors, consistent with FR-011.
- **FR-017**: The system MUST allow the operator to configure the browser-call opening introduction through chat via an optional `call_intro_message` field on `VoiceAgentSpec`; when set, the intro MUST be spoken verbatim as the assistant's first utterance and reflected in the compiled call prompt, and when unset, the system MUST fall back to an auto-generated introduction using `agent_name` and `company_name`.
- **FR-017**: The system MUST support a `call_intro_message` field on `VoiceAgentSpec` that, when set, is used verbatim as the first spoken line of a browser call (mapped to the Vapi `first_message` parameter and reflected in the system-prompt opening-behavior instruction); when `call_intro_message` is null or unset, the system MUST fall back to an auto-generated introduction derived from `agent_name` and `company_name`. Operators MUST be able to set, update, or clear this field via the existing chat mutation flow.

### Key Entities *(include if feature involves data)*

- **Voice Agent Configuration**: Canonical structured representation of agent identity, business context, call objective, communication style, configurable call introduction, qualification flow, and optional booking settings.
- **Qualification Rule**: Individual question and acceptance criteria pair used to determine lead qualification outcomes.
- **Booking Configuration**: Structured booking behavior settings defining how meeting scheduling actions are executed.
- **Builder Session**: Conversation-scoped context that links operator messages, current configuration, and revision history.
- **Configuration Revision**: Immutable record of a validated configuration change, including revision id, timestamp, and delta summary.
- **Browser Call Session**: Browser-initiated call record with status progression and provider session identifier.
- **Webhook Event**: Inbound asynchronous callback object describing tool actions or call lifecycle outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of operators can create a valid first version of an agent configuration in under 5 minutes.
- **SC-002**: 98% of accepted chat instructions produce a valid configuration update on the first attempt.
- **SC-003**: 99% of browser call-start requests return initiation outcome feedback to the operator within 5 seconds.
- **SC-004**: 100% of processed configuration mutations are traceable through a unique revision record.
- **SC-005**: 95% of simulated webhook test scenarios (tool actions, completion events, malformed inputs) are handled with expected outcomes.
- **SC-006**: 90% of pilot users report that they can understand configuration changes directly from the dual-pane view without external debugging.
- **SC-007**: 100% of MVP webhook event types in scope are demonstrated successfully in simulation before live browser-call enablement.
- **SC-008**: In 100 consecutive MVP demo-flow runs (chat → spec mutation → live preview) executed via quickstart scenarios, at least 95 runs complete successfully without manual correction.
- **SC-009**: In 100 consecutive local simulation runs executed via quickstart scenarios, at least 95 accepted chat mutations update the right-pane preview within 2 seconds.
- **SC-010**: In 100 consecutive local simulation runs executed via quickstart scenarios, at least 95 simulation-mode webhook acknowledgements return within 1 second.
- **SC-011**: 90% of first-time operators (new session, no chat history) can identify at least two configurable voice-agent capabilities (e.g., tone, qualification questions, booking) directly from the builder chat's onboarding guidance without external documentation.
- **SC-012**: In manual quickstart review of 20 consecutive accepted chat mutations, at least 90% of generated example follow-up prompt suggestions are judged directly actionable and relevant to the current configuration/conversation state, and 100% of runs where suggestion generation fails still complete the chat mutation successfully with graceful fallback (no user-facing errors).
- **SC-013**: In 20 consecutive browser-call starts, 100% of runs with `call_intro_message` set speak that exact intro as the first utterance, and 100% of runs with it unset fall back to the default auto-generated introduction.
- **SC-013**: Given a `VoiceAgentSpec` with `call_intro_message` set, 100% of browser call starts produced by the builder use that verbatim text as the Vapi `first_message` parameter; given `call_intro_message` null, 100% of browser call starts fall back to the auto-generated intro derived from `agent_name` and `company_name`.

## Assumptions

- Operators are authenticated and authorized before accessing builder sessions.
- Initial release targets a single active builder session per operator context.
- The MVP uses a direct Streamlit HTML/JS component to load the Vapi Web SDK and keep the existing dual-pane builder experience intact.
- Browser calls require microphone access and a WebRTC-capable browser; the MVP handles permission denial and unsupported browsers gracefully.
- Simulator mode is available in non-production environments for integration and acceptance testing.
- A booking action may be optional for some agent use cases and can be disabled in configuration.
- External compliance policies for call recording and consent are managed by organizational policy outside this feature scope.
- Onboarding guidance content — specifically the capability-explanation text and the chat input placeholder — is a static baseline for MVP; dynamic personalization of that explanatory text and placeholder remains out of scope and deferred to a future iteration. This static-baseline scoping does NOT apply to the example-prompt suggestions, which are dynamic per the 2026-07-08b clarification (FR-016): they are regenerated after each accepted chat turn using the OpenAI LLM provider based on current configuration and conversation context.
- When dynamic example-prompt suggestion generation fails, times out, or the LLM provider is unavailable, the system falls back to a small fixed set of static default suggestions (or omits suggestions entirely for that turn); this fallback must never block, delay, or surface an error for the underlying chat mutation response.
- Clickable example-prompt shortcuts remain an optional UI convenience (not required to block acceptance of a chat mutation), but when shown, their content MUST reflect the dynamic/contextual suggestions described above rather than a permanently fixed set.
- The browser-call opening intro is configurable via `call_intro_message`; when set, the assistant speaks it verbatim and the compiled prompt references the same exact intro. When null, the system falls back to the auto-generated intro using agent and company names.
- The operator-facing Streamlit workspace does not include a built-in manual webhook-simulation console; webhook/tool-action simulation validation (User Story 3) is performed via automated contract/integration tests and direct API calls (e.g., curl or an HTTP client) as documented in quickstart.md, not via an embedded UI control.
- The `call_intro_message` field is a plain verbatim string (no template interpolation); operators write the exact phrasing they want the agent to speak. A practical recommended maximum of ~500 characters applies to keep TTS output natural; this is a soft guideline, not a hard validation constraint for MVP.
- When `call_intro_message` is null or not provided by the operator, the system auto-generates a short introduction from `agent_name` and `company_name` (e.g., `"Hi, I'm {agent_name} from {company_name}. How can I help you today?"`) as the Vapi `first_message`, preserving existing call-start behavior for configurations that have not set the field.
- The configurable `call_intro_message` is settable and updatable via the existing chat mutation flow (FR-016 LLM path); no new endpoint or UI control is required.
