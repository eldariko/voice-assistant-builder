<!--
Sync Impact Report
- Version change: 0.0.0 -> 1.0.0
- Modified principles:
  - Principle 1 -> I. Spec-Driven Validation (Single Source of Truth)
  - Principle 2 -> II. Voice Provider Abstraction
  - Principle 3 -> III. Test-First & Simulation Imperatives (NON-NEGOTIABLE)
  - Principle 4 -> IV. Dual-Pane UI & Real-Time Feedback
  - Principle 5 -> V. Anti-Overengineering (KISS)
- Added sections: None
- Removed sections: None
- Templates requiring updates:
  - ✅ updated: .specify/templates/plan-template.md
  - ✅ updated: .specify/templates/tasks-template.md
  - ✅ updated (no content change required): .specify/templates/spec-template.md
  - ✅ updated (no content change required): .specify/templates/commands/*.md (directory not present)
- Follow-up TODOs: None
-->
# Alta HQ AI Voice Agent Builder Constitution

## Core Principles

### I. Spec-Driven Validation (Single Source of Truth)
Every voice agent state and configuration MUST be defined by a validated Pydantic
`VoiceAgentSpec` model. The LLM Meta-Builder MUST NOT output unstructured text
for agent configuration; it MUST perform validated mutations on this schema.
System actions, compilation, and UI updates MUST derive from this source of truth.
Rationale: strict schema ownership prevents state drift and inconsistent behavior.

### II. Voice Provider Abstraction
All voice-platform integrations (for example Vapi.ai and Retell AI) MUST be
implemented behind a provider-agnostic service layer. The system MUST compile
the Pydantic spec into provider payloads deterministically and MUST support a
local simulator mode for end-to-end testing without external API calls.
Rationale: this preserves portability and enables reliable offline validation.

### III. Test-First & Simulation Imperatives (NON-NEGOTIABLE)
Testing MUST be designed from day one. Webhook endpoints, schema transition
models, and prompt compilers MUST include corresponding tests. Development MUST
use a mock-driven strategy that simulates provider webhook events (including
dynamic tool calls and status transitions) to verify system behavior offline.
Rationale: simulation-first testing reduces production integration risk.

### IV. Dual-Pane UI & Real-Time Feedback
The product UI MUST preserve two strict workspaces: a left pane dedicated to
the Natural Language Builder Chat and a right pane dedicated to the compiled
voice-agent JSON schema. Any chat-submitted modification MUST be reflected
immediately in the schema view.
Rationale: immediate visibility of structured output improves trust and quality.

### V. Anti-Overengineering (KISS)
The codebase MUST prefer simple, direct architecture over speculative abstraction.
The system SHOULD use direct OpenAI/Anthropic SDK structured outputs instead of
heavy multi-agent orchestration frameworks unless a documented need exists.
Code MUST remain modular, readable, and aligned with immediate GTM outcomes.
Rationale: simplicity improves maintainability and delivery speed.

## Technological Boundaries & Stack Constraints

### Backend Runtime
- **Language**: Python 3.10+ is mandatory.
- **Framework**: FastAPI for incoming chat requests, webhook endpoints, and API logic.
- **Persistence**: Lightweight state via SQLite or file-based JSON during test phases.

### Frontend Runtime
- **Library**: Streamlit is the default UI framework.
- It MUST support real-time session state, interactive chat input, and side-by-side
  live JSON rendering.

## Development Workflow & Code Quality Gates

### Code Quality Standards
- **English-Only Comments**: All comments, docstrings, and developer notes in source
  code MUST be written in English.
- **Naming Conventions**: Python code MUST follow PEP 8 naming conventions.
- **Robust Exceptions**: Raw system traces MUST NOT reach the UI; operations MUST
  surface clean, user-safe fallback messages with proper logging.

### Integration Gates
- Before real Vapi API calls, compiled prompts MUST be inspected in the right-hand
  preview panel.
- Tool-calling webhooks (for example scheduling endpoints) MUST be verified with
  mock POST payloads before full integration.

## Governance
This Constitution is the authoritative engineering policy for the Alta HQ Voice
Agent Builder project and supersedes ad-hoc implementation decisions.

Amendment procedure: changes require (1) a documented rationale, (2) explicit
update to this constitution, and (3) synchronization checks against templates and
workflow guidance in `.specify/templates/`.

Versioning policy: constitution amendments use semantic versioning.
- **MAJOR**: backward-incompatible governance or principle removals/redefinitions.
- **MINOR**: new principles/sections or materially expanded mandates.
- **PATCH**: clarification-only edits with no governance semantic change.

Compliance review expectations: each plan and implementation review MUST verify
conformance with the five core principles, stack constraints, and integration
gates before feature completion.

**Version**: 1.0.0 | **Ratified**: 2026-07-07 | **Last Amended**: 2026-07-07
