# TRACE — Implementation Plan

Approved architecture: [10_ARCHITECTURE_DECISION.md](10_ARCHITECTURE_DECISION.md). This is a plan, not completed software. Deadline 28 Dec 2026, 7 PM IST; suggested freeze 3 PM IST. Protect ≥3 hours for real verification, recording and submission.

## Critical path and worktree topology

**T000 is the only shared implementation prerequisite.** Freeze minimal executable contracts and fixtures before branching. After that T001–T007 are mutually independent for development and local testing. They have explicit file boundaries; no horizontal “all schemas, then all endpoints” approach. Actual integration naturally waits for the components, not their development. T008 is the single composition/real dataset integration gate; T009 packages and releases after it. Keep the approved documentation and foundation as the stable branch base; use isolated Git worktrees and branches, one owner each. The coordinator alone changes shared files / STATE.md. No auto merges or deployment.

```mermaid
flowchart TD
 T0[T000: shared contract] --> T1[T001: intake and snapshot]
 T0 --> T2[T002: identity + diagnoses]
 T0 --> T3[T003: medication exposure]
 T0 --> T4[T004: observation normalization]
 T0 --> T5[T005: aggregate API + privacy]
 T0 --> T6[T006: independent Verify]
 T0 --> T7[T007: research dashboard]
 T1 --> T8[T008: integrate and prove]
 T2 --> T8
 T3 --> T8
 T4 --> T8
 T5 --> T8
 T6 --> T8
 T7 --> T8
 T8 --> T9[T009: package and submit]
```

## Ticket ledger

| Ticket | Capability | Parallel blocker | Estimated effort (person-hours, not promise) |
| --- | --- | --- | --- |
| [T000](tickets/T000_CONTRACT_FOUNDATION.md) | Freeze contracts, data shapes, API and fixture gate | None | 0.5–0.75 |
| [T001](tickets/T001_INTAKE_SNAPSHOT.md) | strict CSV accounting and atomic snapshot | T000 only | 1.5–2.5 |
| [T002](tickets/T002_IDENTITY_DIAGNOSES.md) | patient pseudonyms, known patient/diagnosis integrity | T000 only | 1–1.5 |
| [T003](tickets/T003_MEDICATIONS.md) | source-derived ingredients, exposure, capability | T000 only | 2–3 |
| [T004](tickets/T004_OBSERVATIONS.md) | lab dates/units, exact value/type normalization | T000 only | 1.5–2.5 |
| [T005](tickets/T005_RESEARCH_API.md) | bounded query, release and quality API | T000 only | 2–3 |
| [T006](tickets/T006_VERIFY.md) | private independent oracle and boundary proof | T000 only | 1.5–2 |
| [T007](tickets/T007_DASHBOARD.md) | researcher workbench UI (separate frontend) | T000 only | 1–1.5 |
| [T008](tickets/T008_INTEGRATION.md) | real CLI composition, full local proof | T001–T007 complete | 1.5–2.5 |
| [T009](tickets/T009_RELEASE.md) | reproducible packaging, CI, demo and evidence | T008 | 1–2 |

Estimated critical path ~6–9 hours with six specialists plus integration owner, variable with research and tests. Remaining hands may tackle T007 or independent test review as they free up. Ticket duration estimates aren't measurements. Scope stays small; spend budget on 70 points for correctness/privacy/code, not duplicate toolchains.

## Contract before parallelization

T000 owns `src/trace_clinical/contracts.py`, `schema.sql`, `validation.py`, package scaffold, private fixtures contract and requirements/lock. Freeze exact agreed types after profiling actual precision, known patient map, normalized table shapes, row disposition/reason+rule hits, snapshot metadata and capability flags, query/release JSON examples, privacy rules and storage boundaries. T02–T04 take injected fixture records/known patient mapping; T05 uses in-memory seeded normalized schema; T06 uses raw fixture and written contract only; T07 uses frozen response examples (mock only for local UI development). T01 can test publisher with typed dummy outputs. No other worker must wait for another's implementation. One designated composer calls modules in the actual order and validates every invariant. A stub-only check is never the final integrated proof.

## Merge and release sequence

Final dashboard appearance is not in the initial backlog; the owner supplies design references and supervises that pass. T007 builds functionality and accessibility only.

Green unit/contract verification per slice by independent reviewer; compare affected files to ownership and retain evidence. Integrator reviews and resolves shared-file changes on a single integration branch. Run the real CLI, API and browser on hand-labeled fixtures plus actual supplied data locally; verify alternate folder and compare private membership. Fail closed and diagnose if an acceptance rule contradicts earlier assumptions. No fixed expected answer outside the documented research baseline. Use the owner-approved L scope with fixed caveat, target-specific withholding, and record any remaining terminology limitations. Track actual work in STATE.md and AI log. No data, database, secret or patient membership in public GitHub/CI.

## Stop rules

If T000 exceeds 45 minutes, settle the minimal contract and defer nice-to-haves; don't wait for organizer terminology clarification before fixture work. T003 owns source ambiguity handling. Optional Docker, date shift, final owner-directed UI design and performance polish never block required functionality. Fix P0 regressions and privacy leaks before shipping. A failed clinical answer or withheld official target must be reported honestly; no hardcoded fallback. Wait for user approval before merging or deploying.
