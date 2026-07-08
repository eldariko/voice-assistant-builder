# Quickstart: Voice Agent Builder MVP Validation

This guide validates the feature in the required delivery order:
1) chat → spec → preview, 2) webhook simulation, 3) browser Vapi Web SDK call startup.

## Prerequisites
- Python environment satisfying project runtime requirement.
- Dependency installation completed for backend and UI runtime.
- Environment variables configured (at minimum OpenAI key; Vapi key only for live mode).

## Setup
1. Install dependencies.
2. Initialize local SQLite state.
3. Start backend service.
4. Start Streamlit UI.

> Suggested default local endpoints:
> - Backend: `http://localhost:8000`
> - UI: `http://localhost:8501`

## Validation Scenario A (MVP Gate 1): Chat → Spec → Preview
1. Open the UI and submit an initial builder prompt (agent name, company, goal).
2. Submit a follow-up mutation prompt (for example, tone or qualification criteria update).
3. Confirm right-pane JSON updates immediately after each response.
4. Confirm a new revision identifier is generated for each valid mutation.
5. Confirm the chat response includes up to 3 `suggested_prompts` that are contextually
   relevant to the current configuration/conversation state, rendered as quick-fill buttons.
6. Simulate an OpenAI/provider outage (or invalid API key) and confirm the chat mutation
   still succeeds with a graceful fallback: `suggested_prompts` is an empty list (or safe
   static defaults) with no raw error surfaced to the operator.

**Expected outcome**
- Responses include user-readable chat reply and updated valid spec.
- UI preview remains synchronized with current canonical spec.
- Invalid edits are rejected cleanly without corrupting previous revision.
- Suggested follow-up prompts are present and relevant after a successful mutation, and
  gracefully absent/defaulted (never an error) when suggestion generation is unavailable.

## Validation Scenario B (MVP Gate 2): Webhook Simulation First
1. Use an API client (e.g., curl or Postman) to POST a tool-calls webhook payload to `/api/webhook/vapi`.
2. POST an end-of-call-report payload.
3. Re-send an identical payload to verify duplicate handling behavior.
4. Submit a malformed payload to verify rejection path.

**Expected outcome**
- Accepted events return acknowledgement with stable status and event id.
- Duplicate/replay event is rejected deterministically.
- Malformed event returns explicit error response.
- Event outcomes are visible in logs/state history.

## Validation Scenario C (MVP Gate 3): Start Browser Call
1. Open the Streamlit UI and click `Start Web Call`.
2. Confirm the browser loads the Vapi Web SDK and requests microphone access.
3. Confirm UI displays call state progression and a browser session identifier.
4. Via chat, set a custom call introduction (e.g., `"Set the call intro to: Hi, this is Alex calling from Acme Corp on a quick qualification call."`). Confirm the right-pane JSON preview shows `call_intro_message` set to the requested text.
5. Start a new browser call and confirm (via Vapi assistant payload or simulation log) that `first_message` matches the configured `call_intro_message` verbatim.
6. Via chat, clear the intro (e.g., `"Remove the custom call intro"`). Confirm `call_intro_message` returns to null and the auto-generated intro derived from `agent_name` and `company_name` is used on the next call start.

**Expected outcome**
- Call start feedback is returned quickly.
- No PSTN dial-out is required.
- When `call_intro_message` is set, it is used as the exact Vapi `first_message`; when null, the auto-generated fallback intro is used.
- The JSON preview stays in sync with the configured intro across all chat turns.

## Validation Scenario D (Post-simulation): Browser Call Failure Handling
1. Deny microphone access or use an unsupported browser.
2. Click `Start Web Call`.
3. Verify the UI shows a safe error message and the builder state remains intact.
4. Retry with a supported browser and allow access to confirm recovery.

**Expected outcome**
- Browser call startup succeeds when the SDK and permissions are available.
- Failures return user-safe error messages without stack trace leakage.

## Contract References
- API contract: `contracts/openapi.yaml`
- Data entities and integrity rules: `data-model.md`
- Research rationale and key decisions: `research.md`
