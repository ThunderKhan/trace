# T010 — Independently verify every supported research query

| Field | Value |
|---|---|
| ID | T010 |
| Status | IN_REVIEW |
| Priority | P0 extension |
| Branch | ticket/t010 |
| Owner | Verify specialist |
| Reviewer | Independent, unassigned |

Read ENGINEERING, AGENTS, STATE, ticket system, architecture and [extension](../12_VERIFICATION_ENHANCEMENT.md).

## Goal
Independently evaluate arbitrary supported QuerySpec on immutable accepted snapshot and compare exact private membership before release, not just count. Preserve original raw-source preset Verify.

## Scope / ownership
New `snapshot_verify.py`: AcceptedSnapshotOracle.from_db(db), bound instance membership(spec)->frozenset or None. Small immutable Python patient/diagnosis/earliest ingredient index; query-dependent numeric row retrieval only broad parameterized code projection in chunks, recheck all semantics independently. Independent capability gate. New or amended `release.py` sole verified_count(db,spec,*,oracle=None)->int or None; existing release_query wraps unchanged public Released/Withheld. Minimal coordinated api.py snapshot lifecycle/index construction and quality.py compatibility. No verifier fallback, no runtime external data, no query history, no source disclosure. Only T010 owns these paths until merged. T011 will reuse verified_count without duplicate evaluation. No UI styling.

## Acceptance
- [ ] No imported production query/compiler/date/decimal predicate helpers. Independent exact age/calendar, five comparators, relative timing (same event), compound exposures, earliest first start, distinct keys.
- [ ] Independently compare unthresholded private sets even for 0–9; if unsupported, target-blocked, below 10 or disagreement, same count-free withheld. No private exception output. Unready if oracle cannot initialize; no unverified fallback.
- [ ] Test operators/timing/filter combinations, birthdays (including leap), ages 0/18/150, high precision, wrong unit/type, orphan, earlier underage refill, same day, split lab event, duplicate, target blocking and controlled same-count wrong membership.
- [ ] Actual approved supplied snapshot query shapes independently agree; measured runtime/RSS/no private output. Verify old preset raw-source proof remains bound; no all-raw-data claims for custom query.
- [ ] Focused and combined tests, independent review exact PR, real API integration, no shared ownership collision.

## Handoff

- `snapshot_verify.py` loads a small immutable private index from one approved, pinned database handle; fixed row projections only. Patient/diagnosis and exposure-ingredient indexes are Python maps/sets, with earliest exposure computed independently; lab values are fetched in bounded chunks using only a bound code and numeric kind, then independently checked on the same event. No production compiler, normalization, calendar or decimal helper imports. The verifier uses the same accepted storage, not independent clinical ingestion for custom questions.
- `verified_count(db,spec,*,oracle=None)` is the only verified count primitive. The local server supplies `snapshot.oracle` once per lifespan under the existing lock, and both public endpoint styles must call the same primitive. Legacy two-argument calls build a temporary independent index, never an unverified bypass. A mismatched connection, unsupported target, failed/disagreeing evaluation or agreed count below ten produces no released count; startup index failure leaves service unavailable. No member sets, query history, hidden count or failure details persist in output. Raw-source original preset proof and its snapshot binding remain separate.
- Actual **read-only approved supplied snapshot**: seven supported query shapes had exact private Python/SQL membership agreement; cloud index construction 2.98s, process RSS 100.8→171.9 MiB. Verified-count median/max 332.9/2021.2ms; actual HTTP TestClient seven shapes median/max 368.0/881.6ms, unknown target withheld, raw preset quality status preserved. This is a concurrent Linux measurement, not a Windows latency guarantee. No source rows, IDs or per-query counts emitted.
- Hand-labeled tests cover all five comparators and strict before/after/any timing, standalone and intersected filters, exact decimal extremes, earliest underage use, age 0/18/150 and leap/overflow birthdays, duplicate/compound exposure, same-event unit/type predicates, capability blocking, malformed normalized links, same-count wrong membership, deliberate wrong SQL comparator/timing, automatic low-count verification and both API failure states. Existing query/API response tests preserved.
- AI-assisted decision and correction: measured broad projection scan, full in-memory lab index and hybrid; chose bounded hybrid because it substantially reduced memory and startup versus full index and latency versus broad scans. Default cloud pytest integration failure was caused by /tmp Git ancestor; reproduced on exact unchanged T008 and retained privacy gate, using a fresh outside-Git test base. No integration expectation or source policy was weakened.
- Exact merged T008/main baseline 4361331 plus only T010 changes: fresh locked Python 3.12 install; full suite with an outside-Git private pytest base: **269 passed**, one upstream TestClient/httpx deprecation warning. Focused strengthened verifier/query suite before transfer: 27 passed. Independent review and final owner-machine release verification remain pending. No changes to T008 compose/CLI/Windows launcher or T011 receipt wire model.
