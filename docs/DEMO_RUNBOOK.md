# TRACE short demonstration runbook

The verified T014 `trace-v2` installed-wheel candidate returned 66 with raw-source Verify and accepted-snapshot membership agreement, reconciled all 1,891,032 rows, and passed all eight generated corruption cases and actual browser receipt testing. Record the actual frozen submission commit after approval; repeat preflight on that exact candidate. No recording or upload is implied by this plan. Do not display real or synthetic source rows, raw/pseudonymous patient IDs, exact private audit counts from supplied data, keys, paths, or the submission tracker.

## Before recording

1. On the chosen final candidate, install with `uv sync --locked`. Extract the organizer CSVs outside Git; choose an owner-private state directory outside the input and checkout.
2. Run `uv run --locked trace ingest --data-dir <input-folder> --state-dir <private-state>`. Wait for successful publication. Don't reuse an old-version snapshot or claim an earlier result as current.
3. On the freshly ingested current-rules candidate, run `uv run --locked trace audit --state-dir <private-state>` with no server running. Confirm reconciliation and rule hit counts privately; do not capture this supplied-data output. Show the command with placeholders or use only derived-fixture reporting when filming.
4. Serve: `uv run --locked trace serve --state-dir <private-state>`. Open `http://127.0.0.1:8000/`; check readiness, actual official query, visible caveat and exact receipt, then open Verification for the official raw-source proof. Preflight an alternate query and safe withheld result.
5. In a separate terminal preflight `uv run --locked python -m trace_clinical.demo`. It creates its own labeled generated folders and prints safe named PASS/FAIL evidence, not real data. During recording run the actual command or capture the completed execution honestly with any pauses edited out. Do not manufacture successful output.

## Target: 95-second demo

| Time | On screen | Narration |
|---|---|---|
| 0–12s | Repo/README then research workbench | “TRACE turns four organizer-supplied synthetic CSVs into one validated, private dataset. Ingestion records every rejected or duplicate row; an operator can inspect exact rule counts locally.” |
| 12–35s | Run official preset on actual approved snapshot | “Diabetes may be diagnosed on any date. Age is at the earliest accepted metformin start, before the age filter; HbA1c must exceed 5.7 on a later written calendar day. We count distinct patients.” Read the actual returned number and accepted-source limitation. |
| 35–53s | Visible membership proof and download real receipt; Verification for official raw-source status; Edit criteria and run a supported change | “Equal counts can hide different patients, so TRACE compares private membership. The preset has separate source-level proof; supported custom queries compare membership over the accepted snapshot. The receipt explains what was verified without revealing a member.” |
| 53–65s | Run a prepared derived-fixture or unsupported query; count-free withheld | “Unsupported, unsafe or small cohorts produce a uniform response, with no receipt. Suppression alone cannot stop repeated-query differencing.” |
| 65–95s | Terminal: actual generated corruption command and output | Show at minimum the real invalid calendar date, orphan reference, unsupported laboratory unit outcomes; highlight wrong comparator/equal-count wrong-membership detection if time permits. “These are deliberate derived inputs, not hidden failures on the source dataset. The one-page proposal lists the limitations and what AI got wrong.” |

If a command is slow, record the real execution separately and trim dead time, never the outcomes. Play the final video from start to finish with sound and confirm the submission link works independently. Keep the result and bad-input evidence visible long enough to read. The one-page proposal and AI log carry further details.

## Finalist practice

Explain why earliest START precedes age filtering, how written datetimes preserve calendar-day semantics, why only one valid event may match the lab predicate, row accounting and private pseudonymization. Run a new diagnosis/drug/lab question and practice a comparator change on a derived fixture plus its test. Never mutate the organizer files.

The owner controls recording, approval and submission. No automatic upload or submission.
