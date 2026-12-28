# Hackathon Submission and Evidence Checklist

Dumroo Hackathon 2026 Problem 3. Ends 28 Dec at 7 PM IST; suggested code freeze 3 PM IST. The official PDF governs deliverables; any tracker-specific requirements (including a privately submitted resume) are separate. Keep the private tracker link and resume out of Git.

## Existing evidence and pending release

The prior T000–T012 release contains the mandatory core pipeline/API and the three enhancements: independent query verification, receipts and generated corruption demo. [Historical release evidence](RELEASE_EVIDENCE.md) records the supplied-data 66 result, exact row reconciliation, wheel/browser tests and eight corruption outcomes. [T014](tickets/T014_AUDIT_FOLLOWUP.md) is an approved post-release requirements audit correction. Its independently verified `trace-v2` engineering evidence is now recorded [here](RELEASE_EVIDENCE.md#t014-rules-v2-audit-and-fresh-release-proof); T014 core merged; final visual decision, freeze, demo and submission remain. The owner-supervised [researcher workspace draft](https://github.com/ThunderKhan/trace/pull/22) records successive visual and native startup checks. [T019](tickets/T019_RESEARCH_LIBRARY_DATA.md) adds the approved Library and Data workflow without changing clinical rules or the API; exact integrated checks remain pending. Dashboard work is separate from the required verified pipeline.

## Before submitting (in order)

- [ ] Freeze the final repository commit after T014 merge and any separately approved visual change. T014 engineering gates passed on [PR #21](https://github.com/ThunderKhan/trace/pull/21): locked Linux and Windows CI, offline installed wheel, fresh supplied-data independent membership proof, old-rule refusal/rebuild, operator report, browser and generated demo. Verify the final integrated T019 candidate: 4 starter definitions, explicit-run behavior, bounded session reopen/clear, Data readiness vs stale/offline state, exact receipt and privacy gates; repeat native packaging, browser and CI evidence. No new full organizer ingest is required solely for unchanged front-end code when approved-state proof remains valid; verify the actual official query on the exact candidate.
- [x] T014 candidate: private operator audit reconciled all source totals, named rejection/duplicate reasons and rule hit counts. Categorical redaction was checked across the approved store; public API withholding, receipt and privacy tests passed. Do not publish private reports.
- [ ] Public GitHub repository: working one-command native startup (`uv run --locked trace start --data-dir <input-folder> --state-dir <private-state>`) on a compatible folder, accurate README and attribution. Check tracked files and relevant history for patient data, keys, credentials, snapshots and private diagnostics; no source dataset uploaded.
- [ ] Record the real short demo: official aggregate answer with accepted-source scope, independent proof, alternate query from Library and session reopen, Data readiness explanation (no private operator report), generated-only withholding and at least three actual generated bad-input outcomes. Use the [95-second runbook](DEMO_RUNBOOK.md). Review the resulting video/link with independent playback.
- [ ] Finalize the [one-page proposal](PROPOSAL.md) against the chosen frozen commit; keep T014 full-data performance and reconciliation clearly attributed to that measured core run, add exact final browser/CI/commit evidence, and never report historical performance as a new run. Cover design, limits, omitted features and why, AI usage/errors/corrections, externally informed validation and attribution. Export/check a one-page PDF (not just the Markdown draft).
- [ ] Provide any additional tracker-required materials privately, including resume if requested; safe demo link and repository link. No PPT or public hosting required by PDF. Verify actual submission receipt before 7 PM IST.
- [ ] Prepare for finalists' 15-minute live call: explain code, answer a new question, and make a small tested change on derived fixtures.

## Original brief → accessible evidence

| Organizer requirement | Demonstrable evidence |
|---|---|
| Ingestion and normalization (row reasons, each rule's impact, unknown links, repeated rows) | One-command native start and owner-only `trace audit`; demonstrate the generated report, not supplied-data counts. |
| Privacy, aggregate API and under-ten refusal | Real Research query, canonical receipt, separate generated below-threshold response; no identifiers or intermediate membership. Written differencing safeguards in [verification](06_VERIFICATION.md#differencing). |
| Exact official question and reusable diagnosis/lab/drug queries | Real approved snapshot with official source proof; Library definitions populate editable criteria, explicit Run and exact accepted-snapshot agreement; use alternate compatible generated folder. |
| At least three bad inputs | Actual generated-only command with eight documented cases, including invalid calendar day, orphan, unsupported unit and equal-count wrong membership. |
| Original idea, code quality and explanation | Why independent membership beats equal counts, verified native/CI/browser checks, one-page design/limits/AI log; final video and submission receipt pending. |

## Provenance

Maintain `08_AI_LOG.md` with real decisions and evidence. Use only supplied synthetic clinical data plus derived test data, never real patients or external patient datasets. Explain externally informed validation rules and attributed reusable components. The owner approves submission; no deployment or submission has occurred.
