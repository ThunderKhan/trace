# TRACE short demonstration runbook

The verified T014 `trace-v2` installed-wheel candidate returned 66 with raw-source Verify and accepted-snapshot membership agreement, reconciled all 1,891,032 rows, and passed all eight generated corruption cases and actual browser receipt testing. Record the actual frozen submission commit after the T015 visual decision; repeat preflight on that exact candidate. No recording or upload is implied by this plan. Do not display real or synthetic source rows, raw/pseudonymous patient IDs, exact private audit counts from supplied data, keys, paths, or the submission tracker.

## Before recording

1. On the chosen final candidate, `uv run --locked` automatically installs the locked project environment. One-command startup is `uv run --locked trace start --data-dir <input-folder> --state-dir <private-state>`; the following separate ingest/audit/serve steps are useful for private preflight verification. Extract the organizer CSVs outside Git; choose an owner-private state directory outside the input and checkout.
2. Run `uv run --locked trace ingest --data-dir <input-folder> --state-dir <private-state>`. Wait for successful publication. Don't reuse an old-version snapshot or claim an earlier result as current.
3. On the freshly ingested current-rules candidate, run `uv run --locked trace audit --state-dir <private-state>` with no server running. Confirm reconciliation and rule hit counts privately; do not capture this supplied-data output. Show the command with placeholders or use only derived-fixture reporting when filming.
4. Serve: `uv run --locked trace serve --state-dir <private-state>`. Open `http://127.0.0.1:8000/`; check readiness, actual official query, visible caveat and exact receipt, then open Verification for the official raw-source proof. Preflight an alternate query and safe withheld result.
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
| 0–10s | Research view on actual approved organizer snapshot; click Run, show verified 66 if reproduced by the frozen candidate | “TRACE does not simply count. It independently verifies that the SQL and Python answers contain exactly the same patients.” Read the actual returned result. |
| 10–25s | Explain question and accepted-record caveat; download and open actual receipt | “The question uses earliest metformin start, age at that start, strictly later calendar-day HbA1c above 5.7%. The answer counts distinct patients in accepted records. The receipt gives the query, rule version, result and verification scope without identifiers.” |
| 25–42s | Verification, then Edit criteria: uncheck medication and lab for diagnosis-only; Run | “Official raw-source proof is separate. Supported custom questions independently match membership over the accepted snapshot.” Read the actual alternate result; don't promise an unmeasured value. |
| 42–55s | Switch to separately labeled generated fixture at port 8001, Run | “This derived example checks the minimum release rule. Unsupported or unsafe queries share this same count-free response; no receipt. Suppression alone cannot stop repeated-query differencing.” |
| 55–70s | Optional generated-only operator audit output | “Every source row is accounted for. This generated example reconciles 60 rows into 55 accepted, four rejected, and one duplicate. The private operator report records exact reasons and rule hits.” Skip if time; never show the supplied-data operator report. |
| 70–95s | Terminal: actual `uv run --locked python -m trace_clinical.demo` and generated outcomes | Show at least actual invalid calendar date, orphan reference and unsupported unit outcomes. The eight-case preflight also caught a wrong comparator and an equal-size wrong membership set. “These are deliberately generated failures, not hidden failures on the organizer dataset. The proposal and AI log record what changed and why.” |

The installed eight-case corruption demo passed all named outcomes during preflight. Record the real execution again or capture the completed run honestly; if it is slow, trim waiting, never fabricate results. Play the final video from start to finish with sound and confirm the submission link works independently. Keep the result and bad-input evidence visible long enough to read. The one-page proposal and AI log carry further details.

## Finalist practice

Explain why earliest START precedes age filtering, how written datetimes preserve calendar-day semantics, why only one valid event may match the lab predicate, row accounting and private pseudonymization. Run a new diagnosis/drug/lab question and practice a comparator change on a derived fixture plus its test. Never mutate the organizer files.

The owner controls recording, approval and submission. No automatic upload or submission.
