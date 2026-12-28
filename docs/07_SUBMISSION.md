# Hackathon Submission and Evidence Checklist

Dumroo Hackathon 2026 Problem 3. Ends 28 Dec at 7 PM IST; suggested code freeze 3 PM IST. The official PDF governs deliverables; any tracker-specific requirements (including a privately submitted resume) are separate. Keep the private tracker link and resume out of Git.

## Existing evidence and pending release

The prior T000–T012 release contains the mandatory core pipeline/API and the three enhancements: independent query verification, receipts and generated corruption demo. [Historical release evidence](RELEASE_EVIDENCE.md) records the supplied-data 66 result, exact row reconciliation, wheel/browser tests and eight corruption outcomes. [T014](tickets/T014_AUDIT_FOLLOWUP.md) is an approved post-release requirements audit correction; historical proof does not verify it. Dashboard visual work is separate from the required pipeline and public API.

## Before submitting (in order)

- [ ] Freeze an exact repository commit. Integrate independently reviewed T014 fixes, run locked tests (Linux and Windows CI), build/check wheel and rerun independent supplied-data membership proof with freshly ingested state. Confirm older-rule snapshots cannot be served/reported under new rules. Verify actual report, privacy, browser and generated demo; record commit/version and observed results, not estimates.
- [ ] Check the per-source and per-rule counts using the private audit command. Confirm rejected and duplicate reasoning is inspectable and text values are not retained; do not publish private reports. Confirm the public API exposes no identifying details or sub-10 result.
- [ ] Public GitHub repository: working one-command ingest on a compatible folder, accurate README and attribution. Check tracked files and relevant history for patient data, keys, credentials, snapshots and private diagnostics; no source dataset uploaded.
- [ ] Record the real short demo: official aggregate answer with accepted-source scope, independent proof, alternate query/withholding and at least three actual generated bad-input outcomes. Use the [95-second runbook](DEMO_RUNBOOK.md). Review the resulting video/link with independent playback.
- [ ] Finalize the [one-page proposal](PROPOSAL.md) against the chosen frozen commit; replace historical/pending evidence with the exact candidate results. Cover design, limits, omitted features and why, AI usage/errors/corrections, externally informed validation and attribution. Export/check a one-page PDF (not just the Markdown draft).
- [ ] Provide any additional tracker-required materials privately, including resume if requested; safe demo link and repository link. No PPT or public hosting required by PDF. Verify actual submission receipt before 7 PM IST.
- [ ] Prepare for finalists' 15-minute live call: explain code, answer a new question, and make a small tested change on derived fixtures.

## Provenance

Maintain `08_AI_LOG.md` with real decisions and evidence. Use only supplied synthetic clinical data plus derived test data, never real patients or external patient datasets. Explain externally informed validation rules and attributed reusable components. The owner approves submission; no deployment or submission has occurred.
