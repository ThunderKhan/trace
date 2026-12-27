# T006 — Independently verify cohort membership and detect faulty rules

| Field | Value |
| --- | --- |
| ID | T006 |
| Type | Verification vertical slice |
| Status | IN_REVIEW |
| Priority | P0 |
| Implementation owner | Independent reference worker, coordinated by JARVIS |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t006 |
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

- Branch: `ticket/t006`. [verify.py](../../src/trace_clinical/verify.py) implements the independent private oracle; tests are under `tests/verification`. It imports no production date, lexical, mapping, SQL or query helper.
- T008 passes the candidate's **unthresholded private distinct membership set** (or None if any required target capability is blocked or missing) and the same local 32-byte key to `verify_preset(data_dir,key,candidate_members)`. It returns only passed/failed/withheld. Compare exact private sets even below the threshold, but successful low-count or both-unsupported agreement is withheld, never a public PASS. A discrepancy or unreadable source is failed. Bind status to the exact snapshot, preset and source fingerprint. Do not persist the returned private membership of `reference_preset`, and verify that source fingerprints remain stable across ingest and independent rescan.
- Hand-labeled fixture/variant tests cover birthday, written day/offset, leap birthday, repeated and shuffled source records and header order, both threshold boundaries, partial or conflicting target, alternate code and explicit compound start, and sanitized invalid framing. Explicit controlled wrong predicates (adult-only first start, inclusive day/value, independently satisfied lab predicates) each fail comparison. A same-count different-member claim fails.
- Limitation: the oracle independently checks the required metformin evidence, not arbitrary ingredients or custom queries. Its conservative target-specific lexical proof accepts explicit metformin and independently checked generic companions found in the supplied descriptions (e.g. aspirin, acetaminophen); a target mixture outside that proof is not silently certified. A production mapping may support more terms than this verifier can independently establish; any discrepancy fails comparison. This is accepted-source verification, not an exhaustive raw-history or clinical identity claim. Structural orphan events do not establish a link to an accepted patient.
- Evidence: fresh locked Python 3.12 environment; `uv run --locked --extra test python -m pytest -q` passed all 48 then-current tests (23 contract + 25 oracle cases). A standalone private source scan completed with the required target supported; it did not print the membership or resulting count, and it is not the independent SQL-vs-source proof. Integrated proof, user-machine test, and independent review remain pending.
- AI-assisted: generated independent reader and domain rules, hand-labeled tests and deliberate mutants; checked actual tests. Fixed initial pytest package import and made canonical unit/type normalization consistent with the written agreed policy; did not reuse implementation helpers.

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md).
