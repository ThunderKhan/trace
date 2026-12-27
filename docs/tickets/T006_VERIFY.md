# T006 — Independently verify cohort membership and detect faulty rules

| Field | Value |
| --- | --- |
| ID | T006 |
| Type | Verification vertical slice |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Independent reference worker (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t006 (proposed) |
| Parallel wave | Independent implementation |
| Blocked by | T000 only |
| Spec references | PR-07/08; ADR Verify and scope; official PDF |

## Goal

Prove the original preset result from independent raw-source calculation and manually labeled cases, identifying mistakes even when counts coincide.

## Scope and explicit non-goals

Reference uses separate raw CSV/date/Decimal logic for recorded-source original query and written HMAC encoding. Never import production normalization, date helper or SQL compiler. Compare private membership set, not just count, with accepted-snapshot scope/target capability and coverage constraints. Independently hand-label cases and test correct/incorrect variants. Verify status versioned by snapshot and rule/preset, not every custom query. Only PASS/FAIL/not run/withheld safe status; no member IDs, hashes, precise difference counts or raw errors.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/verify.py; tests/verification/*; derived labeled fixture additions under tests/fixtures/verify.

Run independent raw fixtures with fixed synthetic key and hand labels, share written T000 contract only. Can test oracle with expected fixture set without T001–T005. Accept a private candidate membership input for T008 integration; never expose it publicly.

## Acceptance criteria

- [ ] Manual reference captures birth date, earliest target, >5.7 later calendar day, diagnosis any date, distinct membership. Verify fixed test vector for namespace/HMAC alignment.
- [ ] Same-count different-member mutation fails; threshold inclusive, same-day and later adult refill logic mutations detected in isolated tests.
- [ ] Source-specific unresolved/opaque limitation handled without implausibly claiming full raw history; target-linked ambiguity prevents verified precise target result. No hardcoded 66.
- [ ] Alternate folder, shuffled input and duplicates produce expected behavior for hand-labeled fixture; 9/10 public result boundaries separately verified via actual integrated API.
- [ ] Report actual independent comparison on supplied local data only after real pipeline integrated and approved; no exposing raw records or IDs.

## Verification plan

Run independent Python tests, hand labels, mutation tests and controlled membership mismatch. Actual SQL-vs-raw verification added at T008; do not mark full result passed until then.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
