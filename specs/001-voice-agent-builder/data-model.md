# Data Model: Voice Agent Builder MVP

## Entity: VoiceAgentSpec
Canonical, validated agent configuration used as the single source of truth.

| Field | Type | Required | Validation |
|---|---|---|---|
| agent_id | string (UUID-like) | Yes | Non-empty unique identifier |
| agent_name | string | Yes | 1..100 chars |
| company_name | string | Yes | 1..150 chars |
| business_context | string | Yes | Non-empty descriptive text |
| agent_goal | string | Yes | Non-empty objective text |
| tone | enum | Yes | professional\|friendly\|energetic\|empathetic |
| call_intro_message | string \| null | No | Verbatim text spoken as the agent's first utterance at browser call start (mapped to Vapi `first_message`); null triggers auto-generated fallback from `agent_name` + `company_name`; ~500 chars recommended max |
| qualification_pipeline | array\<QualificationCriteria\> | Yes | Ordered list, can be empty in initial draft |
| booking_config | BookingToolConfig \| null | No | Null means scheduling bypassed |

### Relationships
- One `BuilderSession` has one current `VoiceAgentSpec`.
- One `VoiceAgentSpec` has many `QualificationCriteria` items.
- One `VoiceAgentSpec` optionally has one `BookingToolConfig`.

### call_intro_message behavior (FR-017)
- When `call_intro_message` is set (non-null), it is used verbatim as the Vapi `first_message` parameter in `build_vapi_browser_assistant` and replaces the hardcoded opening-behavior clause in `compile_vapi_prompt`.
- When `call_intro_message` is null, the system auto-generates the intro as `f"Hi, I'm {agent_name} from {company_name}. How can I help you today?"` for both the Vapi `first_message` and the system-prompt instruction.
- Operators set or clear this field through the existing chat mutation flow; no new endpoint is needed.

## Entity: QualificationCriteria
Question and expected acceptance rule for qualification.

| Field | Type | Required | Validation |
|---|---|---|---|
| question | string | Yes | Non-empty |
| expected_criteria | string | Yes | Non-empty |

## Entity: BookingToolConfig
Configuration for scheduling integration behavior.

| Field | Type | Required | Validation |
|---|---|---|---|
| provider | enum | Yes | calendly\|hubspot\|custom |
| booking_url | string | Yes | URL-like non-empty value |

## Entity: BuilderSession
Conversation context and state linkage.

| Field | Type | Required | Validation |
|---|---|---|---|
| session_id | string | Yes | Stable per user session |
| current_spec_revision_id | string | No | References latest revision |
| created_at | datetime | Yes | System assigned |
| updated_at | datetime | Yes | System assigned |

### Chat response field: suggested_prompts (FR-016/SC-012)
Not a persisted entity — a transient field returned on `BuilderChatResponse`
for `POST /api/builder/chat`.

| Field | Type | Required | Validation |
|---|---|---|---|
| suggested_prompts | array\<string\> | No | Up to 3 short, contextual follow-up prompts generated in the same OpenAI structured-output call as the mutation; defaults to an empty list (or safe static defaults) when generation fails or the LLM is unavailable, so the chat mutation itself always succeeds without surfacing raw errors |

## Entity: SpecRevision
Immutable record of each validated mutation.

| Field | Type | Required | Validation |
|---|---|---|---|
| revision_id | string | Yes | Unique |
| session_id | string | Yes | Existing session |
| spec_snapshot | JSON | Yes | Valid `VoiceAgentSpec` |
| delta_summary | JSON/text | Yes | Changed fields summary |
| created_at | datetime | Yes | System assigned |

### State transitions
1. `Draft` (initial minimal spec)  
2. `Configured` (required identity and goal populated)  
3. `QualifiedForSimulation` (prompt compile + webhook simulation-ready)  
4. `LiveReady` (Vapi payload checks pass)

Transition is monotonic by validation gates; failures do not mutate current revision.

## Entity: BrowserCallSession
Tracks browser call startup requests and session lifecycle.

| Field | Type | Required | Validation |
|---|---|---|---|
| browser_call_session_id | string | Yes | Unique |
| session_id | string | Yes | Existing session |
| revision_id | string | Yes | Existing revision |
| provider | enum | Yes | vapi\|simulator |
| status | enum | Yes | initiated\|failed\|completed |
| provider_session_id | string | No | Present for accepted browser start |
| error_message | string | No | Present on failure |
| created_at | datetime | Yes | System assigned |

## Entity: WebhookEvent
Raw inbound callback payload and processing outcome.

| Field | Type | Required | Validation |
|---|---|---|---|
| event_id | string | Yes | Unique internal identifier |
| provider | enum | Yes | vapi\|simulator |
| provider_event_key | string | No | For deduplication/replay control |
| payload | JSON | Yes | Raw callback |
| event_type | enum | Yes | tool-calls\|end-of-call-report\|unknown |
| processing_status | enum | Yes | accepted\|rejected\|duplicate |
| result_summary | JSON/text | No | Action outcome |
| created_at | datetime | Yes | System assigned |

### Integrity rules
- Duplicate detection uses `(provider, provider_event_key)` when available.
- Invalid payloads are rejected with explicit errors and logged without side effects.
- Tool-call events may create domain action records but must always preserve audit trail.
