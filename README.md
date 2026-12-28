# TRACE

**Transparent Research Analytics and Cohort Evaluation**

A local, privacy-gated clinical data pipeline for Dumroo Hackathon 2026, Problem 3. TRACE turns the organizer's four synthetic CSV files into a validated, pseudonymized DuckDB snapshot and a small browser-based aggregate research workbench. It uses Python, SQL and independent deterministic verification, not a trained model or external clinical API.

## Run locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use Python 3.12. The committed `uv.lock` pins the dependency resolution.

Clone this repository and run from its root. `uv run --locked` automatically installs the locked environment and project when needed; no separate dependency installation command is required.

Extract **only the organizer-supplied dataset** into a folder containing exactly these source files:

| File | Purpose |
|---|---|
| `patients.csv` | Patient linkage and birth date |
| `conditions.csv` | Diagnosis codes and dates |
| `medications.csv` | Medication exposure and ingredient evidence |
| `observations.csv` | Numeric or categorical observations and units |

Headers follow the organizer's CSV schema. Records may be reordered, there may be extra or missing valid observations, and the folder may contain different patients; the reference row totals are not acceptance constants.

Choose a separate, owner-private **state directory outside Git and outside the input folder**. TRACE creates a new private directory itself and refuses unsafe existing ACLs, conflicting keys or concurrent access. Do not precreate it with broad permissions or share it, and keep the original dataset unchanged.

### Windows (PowerShell)

```powershell
uv run --locked trace start --data-dir "D:\Dataset CSV" --state-dir "$env:LOCALAPPDATA\TRACE-private"
```

### Linux (POSIX shell syntax)

```bash
uv run --locked trace start --data-dir "$HOME/trace-input" --state-dir "$HOME/.local/share/trace-private"
```

The single `start` command performs a fresh complete ingest (including independent private verification and atomic publication), then serves that newly approved snapshot. It holds the same private state lock through publication and server shutdown, so a concurrent command cannot replace the input between the two steps. A failed rebuild stops without serving a previous snapshot. The full supplied dataset can take several minutes to ingest; the terminal prints the local URL when the build succeeds. Open [http://127.0.0.1:8000](http://127.0.0.1:8000/) for the research workbench. Stop with Ctrl+C. Use `--port 8001` if the default port is busy. The server binds to loopback only.

For operator workflows, the separate commands remain available: `trace ingest --data-dir <input-folder> --state-dir <private-state>` and `trace serve --state-dir <private-state>` using the same `uv run --locked` prefix. Run an audit after ingest and before starting the server. Re-ingest under any new normalization rules version or verification-scope version before serving or reporting. T020 extends the private publication check while preserving public `trace-v2` normalization semantics and receipt method: old v2 snapshots lack the required private `source_verification_scope=four-fixed-protocols-v1` marker. Rebuild with `trace start` or `trace ingest` using the same owner-private state directory and linkage key; do not delete the key or reuse a stale proof. A failed rebuild preserves the previous approved snapshot but does not automatically serve it.

### Optional dashboard shortcut

After the first successful fresh setup using the default Windows or Linux state directory above, stop TRACE with Ctrl+C. On subsequent runs, from the repository root:

```sh
npm run dev
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000/). This optional shortcut runs `uv run --locked trace dev` and serves the already approved local snapshot; it never locates input data, ingests it again, or bypasses verification. Node/npm are optional here: no `npm install` or JavaScript dependencies are needed. The direct equivalent is `uv run --locked trace dev`. Use `npm run dev -- --port 3001` if port 3000 is busy.

The shortcut uses the fixed default private state directory (`$env:LOCALAPPDATA\TRACE-private` on Windows or `$HOME/.local/share/trace-private` on Linux). If using another state directory, run `uv run --locked trace serve --state-dir <private-state>` explicitly. A missing, stale or unapproved store refuses startup; rebuild using the explicit `trace start` command and your actual dataset path above whenever the input, normalization rules or verification scope changes. All startup paths bind only to loopback.

For a previously downloaded locked environment, add `--offline` to `uv sync --locked` / `uv run --locked`. With standard pip you may install `python -m pip install -e .` and run `python -m trace_clinical ...`; the direct dependencies are pinned, but uv is the recommended reproducible transitive lock path.

## What the pipeline does

1. Read exact CSV records; account for every accepted, rejected or exact duplicate row.
2. Validate identifiers, dates, diagnosis/drug evidence and numeric units. Keep distinct same-day measurements. Convert only documented, equivalent units.
3. Replace source patient IDs with stable, keyed HMAC pseudonyms and discard identifying demographics unnecessary for research. Retain an operator-private audit of rejected/removed row ordinals and safe reasons. T014 also replaces categorical free text with a fixed redacted marker while retaining safe event metadata and counting affected rows.
4. Build a new embedded DuckDB snapshot in protected private staging. Independently compare four fixed protocol memberships with raw-source reference evaluation and publish the candidate atomically only when the private checks agree (T020 verified on the complete supplied input).
5. Serve read-only aggregate research queries. Independently compare exact accepted-snapshot membership for every supported query before release; unsupported, blocked, disagreeing, or counts under ten use the same count-free withheld response.

**Official cohort:** count distinct patients with diabetes diagnosis code `44054006` at any date, at least 18 years old at their first accepted metformin start, and an HbA1c observation `4548-4` strictly greater than `5.7%` on a strictly later calendar day. The earliest medication date is determined before the age filter; the lab's value, unit and date must refer to one event. No fixed count is embedded in the query.

See the [architecture decision](docs/10_ARCHITECTURE_DECISION.md), [exact contract](docs/contract.md) and [verification plan](docs/06_VERIFICATION.md).

The browser workbench uses the owner-supplied Ingot UI Vigil shell/control details and Axon request loader in a question-first researcher dashboard with selected criteria, exact aggregate and proof visible together and a dedicated native editor. Prior design iterations adapted MIT-licensed [Loopo (Ingot UI)](https://github.com/jubayer910/Loopo/tree/3821c708624462a2db61a8928272bde31769a5ef) design primitives and [Dot Tiles (Louis Studios)](https://dev.21st.dev/@louisstudios/components/dot-tiles) digit glyphs (current results use exact plain digits with a short accessible reel entrance); see the [packaged design notices and attribution](src/trace_clinical/DESIGN-NOTICES.txt). The self-hosted [Public Sans variable font](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/publicsans) includes its original [OFL-1.1 license](src/trace_clinical/static/public-sans-OFL.txt); [Tabler outline icon paths](https://github.com/tabler/tabler-icons/tree/169bd1f5f60ebfd2db9c9f74b8eb0f10fd860621/icons/outline) retain the original [MIT notice](src/trace_clinical/static/tabler-MIT.txt). Only actual verified aggregate results are rendered.

## Research workspace (T019 candidate)

Research runs a deliberately submitted query against the currently approved snapshot. Library offers four fixed, editable definitions: the official cohort, diabetes diagnosis (any date), metformin exposure (no age filter), and HbA1c above 5.7% (any date). “Use question” prepares the builder; it does not execute a query or prefill a count. A bounded current-page-session list retains the last five validated, completed submitted definitions only. Reopen a definition to edit and explicitly run it again, or clear the list. It is not a record of results: no counts, release/withheld states, proof, timing, receipts, patient identifiers or persistent/browser storage are retained in Library.

Data describes the four fixed input sources, their linkage and normalization policies, and the last actual readiness check. A healthy approved snapshot means row reconciliation completed during ingestion; Data does not run a fresh operator audit or expose its exact counts or reasons. Offline/unavailable state cannot present current approval as proof. Docs explains the two verification scopes, private operator report and actual generated corruption command. The existing receipt view/copy/download always uses one validated captured released response, not a retained result from Library.

The approved T019 workflow passed independent native Chromium and privacy checks; see [its acceptance ticket](docs/tickets/T019_RESEARCH_LIBRARY_DATA.md).

## Local operator audit (T014)

With the server stopped and an approved snapshot freshly built under the current rules:

```bash
uv run --locked trace audit --state-dir <private-state>
```

The read-only local JSON report lists each source's total, accepted, rejected and duplicate rows, plus counts by rejection reason, duplicate reason and normalization-rule hit. Omitted reasons/hits mean zero. This exposes exact **row** counts to the operator; keep it private (do not post, film or redistribute supplied-data reports). It refuses stale, unsafe, locked, unapproved or inconsistent state. The public API cannot return the report. Demonstrate accounting publicly using derived fixtures only. See [verification](docs/06_VERIFICATION.md).

## API

All routes are local and read only with respect to the approved snapshot.

- `GET /health` — readiness
- `GET /quality` — fixed accepted-source caveat and official preset verification status
- `POST /query` — bounded, independently verified aggregate research query
- `POST /query/verified` — the same verified release, with a reproducible research receipt only for a released count

Example request body:

```json
{
  "diagnosisCode": "44054006",
  "ingredient": "metformin",
  "minAgeAtFirstUse": 18,
  "lab": {"code":"4548-4","unit":"%","operator":">","threshold":"5.7","timing":"after"}
}
```

An independently verified supported query with at least ten members returns `{"status":"released","count":10}` (illustrative count). Other valid queries return `{"status":"withheld"}`; malformed requests use a generic error. The receipt-bearing route adds a closed JSON artifact: canonical query, count, fixed scope, rule/version and random local snapshot reference, and the accepted-snapshot equivalence method. It never includes source identifiers, member sets or suppression reasons; it is not a cryptographic signature. The browser can download the exact captured receipt for a released query. There is no patient-level endpoint, public audit dump, raw SQL execution or external model call.

## Verification and limits

TRACE has two different verification boundaries. The T020 publication gate extends independent raw-source comparison beyond the official preset to the three fixed Library protocols (diabetes only, metformin only, HbA1c >5.7% any date). It compares exact private memberships and per-protocol unavailable states with normalized SQL before the release threshold; a mismatch refuses publication and leaves the previous approved file intact. The existing public official-preset proof remains the only raw-source proof status exposed. All supported research queries independently compare SQL and Python membership on the **same accepted snapshot** before release. The receipt proves that accepted-snapshot query agreement, not arbitrary raw-source checks or completeness of source histories or terminology. See [T020](docs/tickets/T020_RAW_PROTOCOL_VERIFICATION.md) for the exact acceptance gate; the fresh integrated evidence is recorded in [release evidence](docs/RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate).

Run the real, generated-data-only corruption demonstration:

```bash
uv run --locked python -m trace_clinical.demo
```

It runs eight checks through actual ingestion and independent verification: invalid calendar day, orphan reference, unsupported lab unit, target-linked ambiguity, a deliberately wrong threshold comparator, same-size wrong cohort, hand-labeled baseline and restored result. It accepts no input/state paths, prints only named safe PASS/FAIL evidence and never changes the supplied dataset.

`uv sync --locked --extra test` installs the test environment. Run `uv run --locked --extra test python -m pytest -q`. The tests use hand-labeled generated cases, not included patient files. `uv build --wheel` builds the native package, and `uv run --locked python tests/release/check_wheel.py dist` checks the application resources.

The T014 clean, installed-wheel `trace-v2` candidate released **66** distinct patients from the organizer's supplied data, with raw-source Verify passed and independent accepted-snapshot membership agreement. All **1,891,032** logical input rows reconciled; the source fingerprint was unchanged. The local operator audit verified every source total and reason subtotal, exposed named rule-hit counts privately, and confirmed the categorical-redaction count matches accepted text rows. The full native Linux ingest took 325.35 s (1,234,736 KiB peak RSS); seven actual receipt-bearing HTTP query shapes had median/max latency 230.04/482.46 ms. These are measured T014 historical results, not acceptance constants or performance guarantees. The fresh T020 build reproduced **66** from **1,891,032** reconciled source rows, all four fixed private exact memberships agreed, and the linkage key/source bytes were unchanged. Measured full ingest: **290.75 s** and 1,221,396 KiB peak RSS (~1.16 GiB); seven actual receipt-bearing query shapes median/max 246.33/453.88 ms. These separately observed timings are not a controlled speed comparison.

Exact code check: **352 Linux tests passed, 1 platform-specific skip; 349 hosted Windows tests passed, 4 platform-specific skips** (one upstream dependency deprecation warning). Actual installed Chromium receipt/browser workflow, 11 Chromium fixture cases, eight generated corruption cases and an alternate compatible input's withholding all passed. The [T014 candidate](https://github.com/ThunderKhan/trace/commit/347a904e85a5a7c00b045de14add2dc0d68fa8fa) and [two-platform CI](https://github.com/ThunderKhan/trace/actions/runs/52234689038) record the evidence; the final documentation-only update does not change runtime or tests. See [release evidence](docs/RELEASE_EVIDENCE.md), [one-page proposal](docs/PROPOSAL.md) and [demo runbook](docs/DEMO_RUNBOOK.md). The exact T020 code/launcher candidate [`c520da3`](https://github.com/ThunderKhan/trace/commit/c520da3586092d8f69e05d2c18b5acaad02685cb) passed hosted [Ubuntu 399 / Windows 397 tests](https://github.com/ThunderKhan/trace/actions/runs/52270104686) (2/4 platform skips, one upstream test dependency warning); 32 browser tests, installed actual receipt/Library/Data, optional npm launch and 8/8 generated corruption cases also passed. A separate deterministic [5-million-row generated stress test](docs/evidence/scale_stress_t020.md) also passed; this is row-volume feasibility, not a production benchmark. The owner-approved final release is merged to [main `00c3f87`](https://github.com/ThunderKhan/trace/commit/00c3f87dd20cfc58255a182d204269b25328e57f), exact evidence tree `7db3ac73be9e54fe7e8862300c81101fd29c40c0`, after [final hosted CI](https://github.com/ThunderKhan/trace/actions/runs/52275995507) passed on the matching pre-merge tree. Demo recording and submission remain separate, not completed.

The result describes **accepted, normalized records**, not a complete clinical history. Unresolved medicine identity or incompatible numeric units are excluded; credible target-linked ambiguity blocks affected comparisons. No external terminology dataset is bundled or queried; the 833036/captopril rejection rule is explicitly informed by public NLM/DailyMed validation, not an imported remapping. A stable pseudonym is not anonymization; a small-count threshold does not prevent differencing across repeated queries. See [future disclosure controls](docs/06_VERIFICATION.md#differencing). TRACE is a local synthetic-data research demonstration, not a clinical decision system or a production multiuser service. Larger incompatible inputs and full-data Windows performance have not been established.

## Attribution and license

Source data: the organizer supplied a four-file subset matching the Synthea Coherent Data Set managed by [The MITRE Corporation, Registry of Open Data on AWS](https://registry.opendata.aws/synthea-coherent-data/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); source registry checked 27 December 2026). Walonoski et al., *The “Coherent Data Set”: Combining Patient Data and Imaging in a Comprehensive Synthetic Health Record*, Electronics 2022, 11(8), 1199. [DOI](https://doi.org/10.3390/electronics11081199). TRACE processes and normalizes the supplied subset locally; no patient dataset or generated private snapshot is redistributed here.

TRACE code is [MIT-licensed](LICENSE). The adapted pstack engineering guidance and imported portable skill library retain their original [notices](ENGINEERING.md) and [license provenance](.agents/skills-catalog.md). These are tooling and documentation references, not prebuilt TRACE application code. See the [AI usage log](docs/08_AI_LOG.md) and [submission evidence checklist](docs/07_SUBMISSION.md).
