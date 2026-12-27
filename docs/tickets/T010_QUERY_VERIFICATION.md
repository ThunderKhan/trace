# T010 — Independently verify every supported research query

| Field | Value |
|---|---|
| ID | T010 |
| Status | BLOCKED: T008 |
| Priority | P0 extension |
| Branch | ticket/t010 |
| Owner | Verify specialist |
| Reviewer | Independent, unassigned |

Read ENGINEERING, AGENTS, STATE, ticket system, architecture and [extension](../12_VERIFICATION_ENHANCEMENT.md).

## Goal
Independently evaluate arbitrary supported QuerySpec on immutable accepted snapshot and compare exact private membership before release, not just count. Preserve original raw-source preset Verify.

## Scope / ownership
New `snapshot_verify.py`: AcceptedSnapshotOracle.from_db(db), membership(db,spec)->frozenset or None. Small immutable Python patient/diagnosis/earliest ingredient index; query-dependent numeric row retrieval only broad parameterized code projection in chunks, recheck all semantics independently. Independent capability gate. New or amended `release.py` sole verified_count(db,oracle,spec)->int or None; existing release_query wraps unchanged public Released/Withheld. Minimal coordinated api.py snapshot lifecycle/index construction and quality.py compatibility. No verifier fallback, no runtime external data, no query history, no source disclosure. Only T010 owns these paths until merged. T011 will reuse verified_count without duplicate evaluation. No UI styling.

## Acceptance
- [ ] No imported production query/compiler/date/decimal predicate helpers. Independent exact age/calendar, five comparators, relative timing (same event), compound exposures, earliest first start, distinct keys.
- [ ] Independently compare unthresholded private sets even for 0–9; if unsupported, target-blocked, below 10 or disagreement, same count-free withheld. No private exception output. Unready if oracle cannot initialize; no unverified fallback.
- [ ] Test operators/timing/filter combinations, birthdays (including leap), ages 0/18/150, high precision, wrong unit/type, orphan, earlier underage refill, same day, split lab event, duplicate, target blocking and controlled same-count wrong membership.
- [ ] Actual approved supplied snapshot query shapes independently agree; measured runtime/RSS/no private output. Verify old preset raw-source proof remains bound; no all-raw-data claims for custom query.
- [ ] Focused and combined tests, independent review exact PR, real API integration, no shared ownership collision.

## Handoff
Implementation commit, exact commands/results, fresh reviewer, remaining limits and integration status: pending.
