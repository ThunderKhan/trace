# T019 — Research Library and metadata-only Data overview

**Status:** DONE — engineering verified, owner-approved Plan B and final merge through PR #22. **Priority:** Submission polish with a bounded release gate. **Base:** T014 verified `trace-v2` clinical core and owner-tested T015–T018 workspace. Exact T019 checkpoint `5c940018` passed hosted [CI](https://github.com/ThunderKhan/trace/actions/runs/52264897324), 32 browser cases and independent native protocol/Data/privacy/geometry checks. T020 re-ran installed real Library/Data/receipt and 32 browser checks.

## Scope

- Research remains the explicit aggregate query workspace. Library offers four fixed selectable canonical definitions: official cohort, diabetes diagnosis (`44054006`, any date), metformin exposure (ingredient only, no age filter), HbA1c (`4548-4`, %, strictly >5.7, any date). “Use question” loads an editable draft and clears stale result/proof/receipt; it never runs automatically or displays a seeded count.
- Bounded current-page-session reopening of at most five validated completed submitted definitions. Keep only canonical validated request definitions; no results, statuses, elapsed time, receipt, patient/member identifiers, query names with free text, history persistence or retained result comparisons. Clear removes just the definition list. Reopen returns to the editor and requires an explicit Run.
- Data shows the four fixed schema source roles, linkage/normalization/privacy policies and actual last approved-snapshot readiness evidence. Ready implies row reconciliation was completed at ingestion, not a fresh per-rule audit. Stale/unavailable/offline must not imply current approval. Do not expose private audit counts or reasons; the existing operator-only command remains available.
- Preserve the actual Docs verification, exact validated released receipt viewer/copy/download and copyable generated corruption command. No new backend, query types, external clinical/terminology data, live simulation, chart metrics, actual-source funnels or Safety Lab endpoint.

## Independent acceptance gates

- [x] Each starter maps to the exact supported canonical criteria; selecting or reopening a draft sends no query and removes old result, proof and receipt. Verify edited criteria and explicit Run; actual native alternate release and official 66 with fixed accepted-record caveat.
- [x] Recent definitions are bounded, validated and deduplicated as specified; no retained number, status, timing, proof, receipt, member IDs, storage or unsupported arbitrary fields. Clear, reload, route changes, user edit and stale/offline behavior tested.
- [x] Data never claims a live reconciliation or displays private totals and is truthful for ready, unavailable and offline. The operator audit remains CLI-only. Existing browser query/receipt/suppression/privacy/stale/reduced-motion/accessibility and mobile/sidebar geometry regressions remain green.
- [x] Exact final offline installed wheel, source byte/resource parity, native startup, real approved snapshot API/browser, generated alternate-folder withholding, eight actual CLI cases and locked Linux/Windows CI pass; no private dataset/state/key files or diagnostics published. Preserve historical full-data measurements as T014, not a new full ingestion result.
- [x] Record final owner-approved frozen main release `00c3f87`; engineering evidence is in [release evidence](../RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate). Finalize [submission checklist](../07_SUBMISSION.md), [AI log](../08_AI_LOG.md) and one-page PDF with exact evidence. Owner explicitly deferred any recording until readiness is confirmed.

The organizer's Problem 3 PDF is authoritative. No demo recorded and no submission made.
