# T011 — Release a privacy-safe, reproducible research receipt

| Field | Value |
|---|---|
| ID | T011 |
| Status | BLOCKED: T010 gate |
| Priority | P0 extension |
| Branch | ticket/t011 |
| Owner | Receipt specialist |
| Reviewer | Independent, unassigned |

## Goal
Return a plain-language evidence artifact for a verified released query with the exact canonical clinical rules and result, without disclosing any information for withheld queries.

## Scope / ownership
New closed receipt module/model; after T010 merges, minimal api.py POST /query/verified route using same verified_count in same snapshot lock, single comparison/evaluation. Existing POST /query always verified with original response shape. Canonical QuerySpec omits null, timing materialized, exact decimal threshold string fixed decimal representation. A receipt includes receiptVersion 1, random approved snapshotRef (validate recognized format), pinned rulesVersion, canonical query, matching released count >=10, fixed SCOPE, verification status passed and method accepted-snapshot-query-equivalence-v1. No timestamp/history, IDs, hashes or paths; no signing claim. Functional web shell may request receipt-bearing route, show a restrained verification status and explicit download using captured exact response. Preserve no visual redesign, all accessibility and stale/reset/offline handling. Coordinate T007 author/ownership; if assigned separate frontend work, backend owner stays receipt/API only.

## Acceptance
- [ ] Existing /query release verified, identical old response. /query/verified released response includes closed receipt and count agreeing with it, withheld exactly same envelope without receipt. Unknown/blocked/small/mismatch indistinguishable; invalid/unready generic.
- [ ] Equivalent threshold text/default timing serializations canonical; repeated same pinned snapshot/rules/query same receipt; new snapshot reference differs; metadata validated fail-safe.
- [ ] Same-count membership mutation withheld, no receipt; no raw labels/IDs, paths, counts below 10, suppression reasons, keys, audit or sensitive metadata.
- [ ] Real browser receipt download equals captured response, editable form cannot mutate it, reset/error/late reply invalidates stale result, keyboard focus/download accessibility verified. Plain functional only; final look owner supervised later.
- [ ] Independent exact PR review and combined regression; document the precise accepted-snapshot query-equivalence claim.

## Handoff
Implementation commit, exact commands/results, fresh reviewer, remaining limits and integration status: pending.
