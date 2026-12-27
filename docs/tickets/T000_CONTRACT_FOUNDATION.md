# T000 — Freeze executable data and API contracts

| Field | Value |
| --- | --- |
| ID | T000 |
| Type | Foundation |
| Status | READY |
| Priority | P0 |
| Proposed owner | Root / integrator only (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t000 (proposed) |
| Parallel wave | Foundation |
| Blocked by | None |
| Spec references | PRD §Requirements; TRD; ADR §Frozen design intent; verification plan |

## Goal

Set the single shared contract so each implementation ticket can run its tests without another worker's code. This is a narrow enabling slice, not full ingestion or API.

## Scope and explicit non-goals

Implement normative typed records, schema and null/ID/date/decimal semantics, source evidence tier and target capability types, privacy release union and fixed caveat, fixture input/output examples; pin tested dependencies and provision minimal package. Profile actual precision/scale locally before freezing bounds. Define errors, key encoding and version. No actual cohort or transformation logic beyond shared lexical validators; no real data committed.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/contracts.py, schema.sql, validation.py, package skeleton and dependency manifest; tests/support/fixture_contract.py, tests/test_contract.py; docs/contract.md.

All workers consume this version. Root owns shared modules/manifest and approves amendments. Include hand-labeled derived fixtures with 10/9, underage first + adult refill, exact 5.7, same day, different lab events, wrong-unit/orphan/invalid-date, opaque versus explicit target conflict. Use safe test inputs and private membership expectations. If organizer clarification is pending, encode L scope and target threat gate without waiting.

## Acceptance criteria

- [ ] Exact typed domain records, table schema, header sets, terminal disposition order, reason codes and invariant agreement; stable namespace and fixed test key only in tests.
- [ ] Date helper validates entire written timestamp before calendar extraction; decimal helper rejects nonfinite and unsupported precision, no silent rounding; precision bound measured or explicitly documented.
- [ ] Golden released/withheld JSON schemas and generic 422/503; no count in withheld; at least one validated filter and compatible age/timing.
- [ ] Fixture and schema/contract tests run in clean environment, tested DuckDB version/appender capability confirmed or documented fallback decision.
- [ ] All T001–T007 authors can use a versioned fixture/contract without touching another's files; ambiguous contracts resolved before branching.

## Verification plan

Run contract tests and tiny appender probe with labeled fixture. Test schema, exact birthday/day/decimal and HTTP response examples. Benchmark candidate memory/append as needed without claimed full-input performance.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
