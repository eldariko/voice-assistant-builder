# Research: Voice Agent Builder MVP

## Decision 1: Delivery order and MVP scope
- **Decision**: Implement in strict order US1 (chat→spec→preview), then US3 (webhook simulation), then US2 (browser Vapi Web SDK call startup).
- **Rationale**: This order matches clarified priorities, minimizes integration risk, and produces a strong interview demo early.
- **Alternatives considered**:
  - Real call flow before simulation: rejected due to higher failure risk and weaker offline testability.
  - Parallelizing all stories: rejected for 3-day scope and dependency coupling.

## Decision 2: Provider strategy
- **Decision**: Use Vapi-first for live provider integration while enforcing provider-agnostic interfaces.
- **Rationale**: Meets clarified requirement and constitution principle for abstraction; supports future Retell adapter without architecture rewrite.
- **Alternatives considered**:
  - Hard-code Vapi throughout service: rejected due to constitution violation (abstraction).
  - Build two providers in MVP: rejected due to interview timebox.

## Decision 3: Schema mutation and state management
- **Decision**: Treat validated `VoiceAgentSpec` as canonical state, persist revisions in SQLite, and only apply validated mutations.
- **Rationale**: Prevents state drift, supports traceability, and enables deterministic UI sync.
- **Alternatives considered**:
  - Store free-form chat as source of truth: rejected due to non-determinism.
  - Keep in-memory state only: rejected due to poor traceability and restart fragility.

## Decision 4: Prompt compilation approach
- **Decision**: Use deterministic compiler from `VoiceAgentSpec` to provider prompt/payload, with stable ordering of qualification questions.
- **Rationale**: Supports repeatable testing and safer outbound execution behavior.
- **Alternatives considered**:
  - Let model generate full runtime prompt each call: rejected for inconsistent outputs.
  - Hybrid partially compiled prompt: rejected due to harder validation.

## Decision 5: Testing strategy
- **Decision**: Enforce test-first coverage for schema transitions, webhook handlers, and prompt compilation with simulation-heavy contracts.
- **Rationale**: Directly satisfies constitution non-negotiable testing principle and interview reliability goals.
- **Alternatives considered**:
  - Manual-only validation: rejected due to weak reproducibility.
  - Unit tests without contract tests: rejected due to interface risk.

## Decision 6: Runtime and dependency baseline
- **Decision**: Keep Python runtime baseline aligned with existing project config (`>=3.14`) and constitution (`>=3.10`), use FastAPI + Streamlit + SQLite.
- **Rationale**: Avoids environment conflicts while preserving mandated stack direction.
- **Alternatives considered**:
  - Downgrade project requirement to 3.10 immediately: deferred; not required for planning.
  - Replace Streamlit with another UI: rejected (constitution default).
