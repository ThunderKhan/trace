# T000 — Freeze executable data and API contracts

| Field | Value |
| --- | --- |
| ID | T000 |
| Type | Foundation |
| Status | IN_REVIEW |
| Priority | P0 |
| Implementation owner | Foundation worker, coordinated by JARVIS |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t000 |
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

- Branch: `ticket/t000`. [Contract v1](../contract.md) links the normative Python/SQL shapes, public boundaries and independent fixture recipe. No ingestion, query implementation, dashboard or patient data is included.
- Evidence: Python 3.12.16 on Linux; separate fresh `uv sync --locked --extra test` install; `python -m pytest -q` → **23 passed**. The SQL resource, native DuckDB 2.0.1 batch appender transaction/rollback and exact numeric edge round trips were exercised.
- Independently measured header shapes, row totals and decimal bounds on the four source files matched by the research fingerprints. The pipeline result has not been calculated here. See the contract for measured aggregate precision and the unimplemented boundaries.
- AI-assisted work: generated the shared contracts, schema, derived fixture, tests and documentation; checked changes by executing tests and native database operations. The early assumption that loading raw decimals necessarily needed a high fractional scale did not hold on this snapshot: measured maximum one significant fractional digit. The wider representability limit remains deliberate for compatible future inputs.
- Independent review, integrated supplied-source proof, Windows lock/ACL/atomic replacement tests and final release: pending; not self-certified.

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md).
