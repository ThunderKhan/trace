# T005 — Execute bounded cohort queries and privacy-safe release API

| Field | Value |
| --- | --- |
| ID | T005 |
| Type | Backend vertical slice |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Query/release worker (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t005 (proposed) |
| Parallel wave | Independent implementation |
| Blocked by | T000 only |
| Spec references | PR-04–06; ADR query/release contract; verification plan |

## Goal

Researcher can count distinct patients by diagnosis, drug or lab alone or supported combinations; original preset uses same mechanism. Counts are accepted-source scope, not exhaustive clinical truth.

## Scope and explicit non-goals

Implement validated QuerySpec with optional diagnosis code, generic ingredient, age at first exposure and one lab (code/unit/comparator/decimal-string threshold/timing). At least one filter; age/relative timing require ingredient, AND criteria. Use MIN first START across all ages, real calendar birthday, strict same-event later-day/value test, any-date diagnosis and distinct patients. Bind values; allowlist structural operators, no arbitrary SQL. Evaluate fixed target capabilities before cohort filters; valid unknown/incomplete and <10 one withheld envelope; release ≥10 only. 422 invalid shape generic, 503 unready, safe read-only quality and health states. Fixed scope caveat, no raw response/error/debug/log/observed vocabulary catalogue/stage counts.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/query.py, release.py, api.py, quality.py; tests/test_query.py, test_api.py.

Populate T000 normalized schema in-memory from isolated fixture; no ingest dependency. Own the single public release choke point. T007 uses response examples, not this implementation. T006 oracle uses no production compiler. Read-only approved snapshot pinned for serve lifetime; no live rebuild. Use local loopback and fixed safe routes.

## Acceptance criteria

- [ ] Diagnosis-only, medication-only, lab-only and two alternate composed questions return manually expected distinct qualifying counts; preset exact rules and no hardcoded answer.
- [ ] Birthday, underage first+adult refill, same-day, threshold equality, later lab, diagnosis after exposure and split-event EXISTS regression pass.
- [ ] 0/1/9 and valid unsupported/target-blocked responses have identical count-free status/body; exactly 10/11 released; same blocked target across different filters, unrelated known conflict not blocked.
- [ ] Reject invalid combinations, injection, inappropriate precision/units safely; don't echo input or raw exceptions; no patient IDs, audit raw details, cardinality of unsupported terms or hidden count. Static quality/version and scope text only.
- [ ] Only approved DB local handle served; no arbitrary SQL or external DuckDB access in query mode; no-store, no debug/CDN, redacted logs and errors. Readiness and verification distinct.

## Verification plan

Seed fixture normalized tables; manually expected query sets/counts, TestClient real API, request canaries, wrong-unit and 0/9/10 boundary. Verify no exposed data, use independent T006 integration later.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
