# T014 — Close organizer-brief audit gaps

**Status:** IN_REVIEW; integrated engineering gates passed, final core merge/freeze and owner submission pending. **Priority:** P0 before freeze. **Base:** verified T000–T012 functional release; dashboard separate. Organizer PDF p2 requires exact row dispositions/reasons, each normalization rule's affected-row counts, private output, aggregate API and ≥3 bad inputs.

## Scope and ownership

- Pipeline + independent raw-source verifier: only accepted-patient-linked medication rows supply product identity evidence. Orphans still reject; credible target-linked ambiguity among accepted patients still blocks the target.
- Observation normalization: valid categorical rows retain safe clinical event metadata but replace arbitrary source text with `<redacted>`; add `text_value_redacted` rule hit. Keep numeric clinical logic unchanged.
- Operator reporting: `uv run --locked trace audit --state-dir <private-state>` after stopping the server. Read-only approved/current private state only; per-source exact logical total, accepted, rejected, duplicate, rejection/duplicate reason counts and normalization rule hits. No public endpoint, no row contents/ordinals, key/ID metadata, cohort membership or paths.
- Integration: coordinate new rules version and snapshot freshness; rebuild using current code (preserve legitimate private linkage key on lawful rebuild). Reject old-version reads. Update docs/AI log/one-page evidence and record final demo. No unrelated dashboard, date shifting, runtime external terminology, public deployment or patient-level output.

## Acceptance gates

- [x] Generated labeled tests: orphan contradiction cannot poison product identity in either implementation; actual linked contradictions still withhold; unchanged legitimate age/date/lab and exact membership semantics.
- [x] Printable arbitrary text, including identifier-like values, cannot persist in accepted text cells or public/log outputs. Safe fixed redaction and per-rule accounting; valid numeric rows preserved, invalid rows still accounted.
- [x] Audit command on current approved fixture returns deterministic reconciled counts and named rules, no sensitive contents; reject missing/stale/unsafe/locked/inconsistent state without leak. Existing public API and privacy envelopes unchanged.
- [x] Fresh installed candidate rebuild of organizer data and compatible derived folder, independent membership checks, actual operator report reconciliation, full locked tests, CI and browser/corruption demo; record exact evidence and limitations. Baseline 66 is a benchmark, not a hardcoded acceptance constant.
- [ ] [Submission checklist](../07_SUBMISSION.md): final one-page PDF, playable short demo showing actual answer and ≥3 deliberate bad inputs, exact source/commit evidence; owner controls submission.

**Handoff:** [exact code commit](https://github.com/ThunderKhan/trace/commit/347a904e85a5a7c00b045de14add2dc0d68fa8fa), rules `trace-v2`, tree `87af52d70a6433b03a1a18e240efe66bf3a974b2`. [Hosted Linux/Windows CI](https://github.com/ThunderKhan/trace/actions/runs/52234689038) passed. Independently reviewed runtime and tests, local 352 pass/1 skip, installed full supplied-data ingest and exact membership: 66; all 1,891,032 rows reconcile. Operator audit and full redaction verified privately; installed alternate withholding, real-browser receipt, 11 browser fixture cases and 8 generated corruption checks passed. No private report emitted. Final documentation-only revision does not change tested runtime or tests. Owner-controlled final merge/freeze, recording and submission remain.
