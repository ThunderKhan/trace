# T012 — Demonstrate real corruption detection on derived data

| Field | Value |
|---|---|
| ID | T012 |
| Status | BLOCKED: T008 |
| Priority | P0 extension |
| Branch | ticket/t012 |
| Owner | Demo specialist |
| Reviewer | Independent, unassigned |

## Goal
Reproducible, judge-friendly proof that TRACE detects actual errors rather than showing a prewritten PASS.

## Scope / ownership
New `trace_clinical/demo.py` and focused tests, callable `python -m trace_clinical.demo`; optional `trace demo` alias owned by integrator only. Creates entirely generated labeled fixture folders in new owner-private temporary space; takes no user/source/state path. Uses real compose ingest, private audit check, actual query and independent Verify. Baseline ≥10 synthetic qualified, threshold/calendar/earlier refill boundaries; distinct corruptions invalid calendar day, orphan reference, unsupported unrelated unit. Target-linked malformed early metformin must block release and verify. Controlled mutation real query comparator >= (equal threshold case), same-size distinct membership swap both fail original private verifier; unchanged correct preset still passes. No production logic alteration or source dataset mutation. Output named tests PASS/FAIL with safe reason/status only; no patient IDs, pseudonyms, counts of suppressed cohorts, source paths, internal exception details or raw rows.

## Acceptance
- [ ] Runs command from clean install with generated data only; true baseline confirms released result/Verify and each deliberate corruption detected with expected audit reason or uniform withheld.
- [ ] Wrong comparator and same-count mutation genuinely detected by private independent membership comparison, no member output.
- [ ] Test forced failure nonzero and safe message; cleanup temporary state on success/failure, no external requests; no input/source upload.
- [ ] Actual command/test results recorded and independently reviewed; include in final demonstration plan. No visual dashboard redesign.

## Handoff
Implementation commit, exact commands/results, fresh reviewer, remaining limits and integration status: pending.
