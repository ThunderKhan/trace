# TRACE short demonstration runbook

The verified T020 `trace-v2` installed-wheel candidate returned 66 with all four private raw-to-SQL agreement checks and accepted-snapshot membership agreement, reconciled 1,891,032 rows, and passed all eight generated corruption cases and actual browser receipt testing. The owner approved the frozen integrated release [main `00c3f87`](https://github.com/ThunderKhan/trace/commit/00c3f87dd20cfc58255a182d204269b25328e57f); its [engineering gates](RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate) are green. T020 requires fresh ingestion of any earlier-scope snapshot. The real demo has not yet been recorded. Recheck the actual approved source state and both browser ports; no duplicate full-data ingestion merely for unchanged web UI. No recording or upload is implied by this plan. Do not display real or synthetic source rows, raw/pseudonymous patient IDs, exact private audit counts from supplied data, keys, paths, or the submission tracker.

## Before recording

1. On the chosen final candidate, `uv run --locked` automatically installs the locked project environment. One-command startup is `uv run --locked trace start --data-dir <input-folder> --state-dir <private-state>`; the following separate ingest/audit/serve steps are useful for private preflight verification. Extract the organizer CSVs outside Git; choose an owner-private state directory outside the input and checkout.
2. If no approved current-rules snapshot exists, or the source/rules changed, run `uv run --locked trace ingest --data-dir <input-folder> --state-dir <private-state>` and wait for successful publication. For T020, a pre-T020 trace-v2 state is stale despite unchanged normalization rules: rebuild via fresh ingest/start in the same private state directory without deleting its linkage key. After the exact T020 fresh verification passes, reuse that approved new-scope state for browser-only preflight. Never use an old-scope, old-version or unapproved snapshot.
3. On the approved current-rules candidate, run `uv run --locked trace audit --state-dir <private-state>` with no server running. Confirm reconciliation and rule hit counts privately; do not capture this supplied-data output. Show the command with placeholders or use only derived-fixture reporting when filming.
4. Serve: `uv run --locked trace serve --state-dir <private-state>`. Open `http://127.0.0.1:8000/`; check readiness, actual official query, visible caveat and exact receipt, then open Docs for the official raw-source proof. Preflight Library's diagnosis-only definition using “Use question” and an explicit Run, reopen its recent definition (ensure old proof clears and there is no automatic query), and verify Data reports last readiness and describes ingestion-time reconciliation without displaying private counts. Verify the safe generated withholding tab separately.
5. In a separate terminal preflight `uv run --locked python -m trace_clinical.demo`. It creates its own labeled generated folders and prints safe named PASS/FAIL evidence, not real data. During recording run the actual command or capture the completed execution honestly with any pauses edited out. Do not manufacture successful output.

## Prepare a separate, generated-only withholding example

The exact commands below were preflighted with an offline installed locked wheel. The derived fixture reconciled 60 generated rows (55 accepted, four rejected, one duplicate); both aggregate API routes returned the same uniform withheld response without a count or receipt. It is a deliberately separate local dataset, not a modification of the organizer's files. Run preparation **off camera**. The source server stays on port 8000; the derived fixture uses port 8001.

From the repository root (Bash):

```sh
DEMO_ROOT=$(mktemp -d)
uv run --locked python -c 'import sys; from pathlib import Path; from tests.support.fixture_contract import build_fixture; build_fixture(Path(sys.argv[1]), qualifying=9)' "$DEMO_ROOT/input"
uv run --locked trace ingest --data-dir "$DEMO_ROOT/input" --state-dir "$DEMO_ROOT/state"
uv run --locked trace audit --state-dir "$DEMO_ROOT/state"
uv run --locked trace serve --state-dir "$DEMO_ROOT/state" --port 8001
```

PowerShell equivalent (from repository root; same commands, native temporary path syntax):

```powershell
$demoRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("trace-demo-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $demoRoot | Out-Null
uv run --locked python -c 'import sys; from pathlib import Path; from tests.support.fixture_contract import build_fixture; build_fixture(Path(sys.argv[1]), qualifying=9)' "$demoRoot/input"
uv run --locked trace ingest --data-dir "$demoRoot/input" --state-dir "$demoRoot/state"
uv run --locked trace audit --state-dir "$demoRoot/state"
uv run --locked trace serve --state-dir "$demoRoot/state" --port 8001
```

In the separate browser tab `http://127.0.0.1:8001/`, run the official preset and confirm only the generic withheld state: no cohort count or receipt. If showing operator reconciliation in the recording, use only this labeled generated-data report, never the organizer-input report. On screen do not expose the deliberately chosen below-threshold fixture size, source rows, keys, private paths, or the tracker.

## Target: 95-second demo

| Time | On screen | Narration |
|---|---|---|
| 0–10s | Research view on actual approved organizer snapshot; click Run, show verified 66 if reproduced by the frozen candidate | “Equal counts can hide different patients. TRACE only releases a count when independent SQL and Python calculations agree on membership.” Read the actual result, not an expected constant. |
| 10–25s | Explain question and fixed caveat; open actual receipt and Docs verification | “Diabetes can occur on any date. Age is measured at the earliest accepted metformin start; HbA1c must be above 5.7% on a later written calendar day. This is a count over accepted records. The receipt documents exact accepted-snapshot query agreement. At publication, the independent raw-source gate checks four fixed protocols; the official question retains its visible raw-source proof.” |
| 25–45s | Library: Use question on Diabetes diagnosis, inspect actual draft, explicitly Run. Return to Library, reopen recent definition; show populated editor and no old result. | “The same aggregate API supports diagnosis, medication and laboratory research. Library restores only editable query definitions in this session, never past counts or receipts. Rerunning requires an explicit action.” Read only actual released results if shown. |
| 45–55s | Data overview with actual last readiness check and four source roles; do not show the organizer operator report | “The approved dataset completed row reconciliation at ingestion, not a live audit. Detailed rule impact counts remain in the local private operator report.” Optional quick cut to the **generated-only** 60=55+4+1 audit evidence, not original input counts. |
| 55–67s | Switch to clearly labeled generated fixture at port 8001; Run, generic withheld and no receipt | “This derived case tests the minimum release rule. Unsupported or unsafe queries return the same count-free response; no receipt. Repeated-query differencing remains a limitation.” Do not display the known sub-ten fixture count. |
| 67–95s | Terminal: actual `uv run --locked python -m trace_clinical.demo` and completed generated outcomes | Show actual invalid calendar date, orphan reference and unsupported unit outcomes, then equal-size wrong-membership rejection if time; mention the separately verified T020 standalone-membership mutation regression: a wrong same-size standalone set stops publication even while official membership remains unchanged. “These are deliberately generated cases; no organizer rows were altered. The proposal and AI log disclose limits and what AI got wrong.” |

The installed eight-case corruption demo passed all named outcomes during preflight. Record the real execution again or capture the completed run honestly; if it is slow, trim waiting, never fabricate results. Play the final video from start to finish with sound and confirm the submission link works independently. Keep the result and bad-input evidence visible long enough to read. The one-page proposal and AI log carry further details.

## Finalist practice

Explain why same-count/different-members is a failure and why independent source checks for four fixed protocols catch normalization disagreements outside the official intersection; distinguish this from arbitrary accepted-snapshot query receipts. Explain why earliest START precedes age filtering, how written datetimes preserve calendar-day semantics, why only one valid event may match the lab predicate, row accounting and private pseudonymization. Run a new diagnosis/drug/lab question and practice a comparator change on a derived fixture plus its test. Never mutate the organizer files.

The owner controls recording, approval and submission. No automatic upload or submission.
