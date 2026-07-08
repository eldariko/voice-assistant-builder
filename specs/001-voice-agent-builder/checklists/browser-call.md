# Browser Call Checklist: Voice Agent Builder MVP

**Purpose**: Validate the requirements quality for the pivot to browser-based Vapi Web SDK calls inside Streamlit.
**Created**: 2026-07-08
**Feature**: [spec.md](../spec.md)

## Requirement Completeness

- [ ] CHK001 Are the US2 browser-call steps documented end-to-end from Streamlit action through SDK initialization, token acquisition, call status, and teardown? [Completeness, Spec §FR-005, Spec §FR-006, Spec §FR-014]
- [ ] CHK002 Are token and credential requirements specified for browser-call initialization, including whether a short-lived token is required and who or what mints it? [Gap, Spec §FR-005, Plan §Technical Context]
- [ ] CHK003 Are browser compatibility, microphone permission, and unsupported-environment requirements explicitly covered? [Coverage, Spec §US2, Spec §Edge Cases, Spec §Assumptions]
- [ ] CHK004 Are documentation requirements defined for the browser-call path in quickstart or run guidance? [Gap, Plan §Structure, quickstart.md]

## Requirement Clarity

- [ ] CHK005 Is "simple Streamlit HTML/JS component" defined with clear boundaries on what is embedded versus what remains in Python/Streamlit? [Clarity, Constitution §V, Spec §FR-010]
- [ ] CHK006 Is "Vapi-first" clarified enough to state whether Vapi is the only active browser-call adapter in the MVP? [Ambiguity, Spec §FR-014, Plan §Scale/Scope]
- [ ] CHK007 Are browser call start outcomes described with explicit status vocabulary and session identifier semantics? [Clarity, Spec §FR-006, Spec §SC-003]

## Requirement Consistency

- [ ] CHK008 Do US2 requirements align with the simulation-first sequencing gate that US1 and US3 must be stable before live browser calls? [Consistency, Spec §FR-013, Plan §Constraints]
- [ ] CHK009 Are plan and task dependencies for US2 consistent with the spec's stated MVP priority order US1 → US3 → US2? [Consistency, Spec §Clarifications, Plan §Dependencies]
- [ ] CHK010 Do provider-abstraction requirements remain consistent with the plan's Vapi-first browser-call implementation? [Consistency, Spec §FR-014, Constitution §II]

## Acceptance Criteria Quality

- [ ] CHK011 Are browser-call success criteria measurable enough to distinguish SDK load success, mic permission handling, and live-call startup latency? [Measurability, Spec §SC-003]
- [ ] CHK012 Is the acceptance threshold for browser-call startup time aligned between spec and plan? [Consistency, Spec §SC-003, Plan §Performance Goals]
- [ ] CHK013 Are simulation-first gate conditions expressed as objective pass/fail criteria rather than informal readiness language? [Acceptance Criteria, Spec §FR-013, Plan §Constitution Check]

## Scenario Coverage

- [ ] CHK014 Are alternate flows defined for unsupported browsers, denied microphone access, and SDK load failure? [Coverage, Spec §US2, Spec §Edge Cases]
- [ ] CHK015 Are stale configuration revision and no-current-config scenarios addressed for call initiation? [Gap, Spec §Edge Cases, Tasks T045-T046]
- [ ] CHK016 Are recovery requirements defined after a failed call start so the builder state remains intact? [Recovery, Spec §FR-011, Spec §Edge Cases]

## Non-Functional Requirements

- [ ] CHK017 Are framework-simplicity constraints explicit enough to prevent unnecessary frontend or orchestration bloat? [Clarity, Constitution §V]
- [ ] CHK018 Are live-call privacy and security requirements documented for browser token handling and error messaging? [Gap, Constitution §I, Constitution §III]

## Dependencies & Assumptions

- [ ] CHK019 Are prerequisites for US2 clearly stated as dependencies on validated US1/US3 behavior and provider-abstraction readiness? [Dependencies, Spec §FR-013, Plan §Dependencies]
- [ ] CHK020 Are assumptions about local browser/WebRTC capability and simulator availability documented as assumptions rather than hidden dependencies? [Assumption, Spec §Assumptions]

## Ambiguities & Conflicts

- [ ] CHK021 Does any wording still imply PSTN dial-out or server-side call initiation, conflicting with the browser-only pivot? [Conflict, Spec Input, Plan §Constraints]
- [ ] CHK022 Is the boundary between simulation-mode token generation and live-provider token generation explicitly disambiguated? [Ambiguity, Spec §FR-013, Tasks T030-T046]
