# Voice Agent Builder MVP

Simulation-first builder for designing and testing a voice agent workflow:
1. chat -> validated spec mutation -> live JSON preview
2. webhook simulation for `tool-calls` and `end-of-call-report`
3. browser-based Vapi Web SDK call start inside Streamlit

## What it does

- Keeps `VoiceAgentSpec` as the canonical source of truth.
- Returns `chat_reply`, `updated_spec`, `revision_id`, and up to 3 `suggested_prompts` from chat mutations.
- Supports a configurable `call_intro_message` that is spoken verbatim at browser call start.
- Compiles the spec into deterministic Vapi prompt/payload output.
- Exposes a simulation-first webhook flow before live browser calling.

## Prerequisites

- Python 3.14+
- Environment variables:
  - `OPENAI_API_KEY` (required for builder chat mutations)
  - `VAPI_API_KEY` (required for server-side assistant creation)
  - `VAPI_PUBLIC_KEY` (required for the browser Web SDK)
  - optional: `VAPI_BASE_URL`, `VAPI_MODEL`, `SQLITE_URL`, `BACKEND_BASE_URL`, `LOG_LEVEL`

## Setup

1. Install dependencies:
   `pip install -e .`
2. Start the backend:
   `uvicorn app.main:app --reload`
3. Start the UI:
   `streamlit run frontend/app.py`

Default local endpoints:
- Backend: `http://localhost:8000`
- UI: `http://localhost:8501`

## Quick validation flow

### 1) Chat -> Spec -> Preview
- Send `POST /api/builder/chat` with `session_id` and `user_message`
- Confirm `chat_reply`, `updated_spec`, `revision_id`, and `suggested_prompts`
- Confirm the right-pane JSON updates after each accepted mutation

### 2) Webhook simulation
- Send valid `tool-calls` and `end-of-call-report` payloads to `POST /api/webhook/vapi`
- Re-send the same payload to verify duplicate handling (`409`)
- Send malformed payloads to verify rejection (`400`)

### 3) Browser call start
- Send `POST /api/voice/generate-web-token` with `agent_id`, `revision_id`, and the current `spec`
- In Streamlit, click **Start Web Call**, then open the generated link in a new tab
- The Vapi widget is served at `GET /web-call` because Streamlit iframes do not grant microphone permission
- Confirm the browser prompts for microphone access and shows a browser call session id

### 4) Call intro behavior
- If `call_intro_message` is set, the assistant uses it verbatim as `first_message`
- If it is null, the system falls back to an auto-generated intro from `agent_name` and `company_name`

## Running tests

Run the full suite:
`pytest -q`

## Specs and contracts

- OpenAPI contract: `specs/001-voice-agent-builder/contracts/openapi.yaml`
- Data model: `specs/001-voice-agent-builder/data-model.md`
- Quickstart: `specs/001-voice-agent-builder/quickstart.md`
- Research notes: `specs/001-voice-agent-builder/research.md`
