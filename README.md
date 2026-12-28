<p align="center">
  <img src="docs/assets/trace-wordmark.svg" alt="TRACE" width="217" height="80">
</p>

<p align="center"><strong>Turn clinical CSVs into independently verified, privacy-gated research counts.</strong></p>
<p align="center">Transparent Research Analytics and Cohort Evaluation</p>

<p align="center">
  <a href="pyproject.toml"><img alt="Python 3.12" src="docs/assets/badge-python.svg"></a>
  <a href="pyproject.toml"><img alt="DuckDB" src="docs/assets/badge-duckdb.svg"></a>
  <a href="pyproject.toml"><img alt="FastAPI" src="docs/assets/badge-fastapi.svg"></a>
  <a href="src/trace_clinical/static/"><img alt="Native HTML, CSS and JavaScript" src="docs/assets/badge-frontend.svg"></a>
  <a href="https://github.com/ThunderKhan/trace/actions/workflows/tests.yml"><img alt="Linux and Windows CI" src="https://github.com/ThunderKhan/trace/actions/workflows/tests.yml/badge.svg?branch=main"></a>
  <a href="LICENSE"><img alt="MIT license" src="docs/assets/badge-license.svg"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> · <a href="#how-verification-works">Architecture</a> · <a href="#measured-evidence">Results</a> · <a href="docs/01_INDEX.md">Documentation</a>
</p>

<p align="center">
  <img src="docs/assets/trace-research-rounded.svg" alt="Live TRACE workspace showing the official cohort criteria, 66 distinct patients, independent membership agreement, and receipt controls" width="100%">
</p>

<p align="center"><em>A real official query on the organizer-supplied synthetic dataset. Only the aggregate result, selected criteria and verification evidence are shown.</em></p>

## What is TRACE?

TRACE is a local clinical-data research workbench built for Dumroo Hackathon 2026, Problem 3. It validates and normalizes four synthetic healthcare CSVs, publishes a private DuckDB snapshot, and answers bounded cohort questions through a browser or API.

**Equal counts can hide different cohorts.** TRACE compares the exact private patient memberships produced by independent implementations, not just the totals. A mismatch stops publication or release rather than silently returning a plausible number.

- **Validated ingestion** — account for every input row, normalize dates and supported clinical evidence, use stable keyed pseudonyms, and redact unnecessary categorical text.
- **Research workbench** — edit diagnosis, medication and laboratory criteria; load four starter questions from the Library; reopen recent definitions without storing results. The Data view explains source roles and real readiness.
- **Verified aggregates** — independently check each supported query against the accepted snapshot, withhold counts under ten, and view or download a receipt only for a released answer.
- **Reproducible proof** — private normalization audit, atomic publication checks, eight real generated corruption demonstrations, and measured supplied-data and generated stress tests.

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) with Python 3.12 available. Clone TRACE and run from the repository root.

```bash
git clone https://github.com/ThunderKhan/trace.git
cd trace
```

### 1. Prepare the input

Extract the organizer-supplied four-file dataset from the Problem 3 brief. Its upstream source is the [Synthea Coherent Data Set](https://registry.opendata.aws/synthea-coherent-data/) (MITRE, CC BY 4.0); the full registry is **not** the exact hackathon subset. The input folder must contain these four files with the compatible source headers:

| Source | Role |
|---|---|
| `patients.csv` | Patient linkage and birth dates |
| `conditions.csv` | Diagnosis codes and dates |
| `medications.csv` | Medication exposure and ingredient evidence |
| `observations.csv` | Numeric and categorical observations, dates and units |

Keep the input read-only and choose a separate owner-private state folder **outside both the input and Git checkout**. No dataset or snapshot is distributed with the repository.

### 2. Ingest, verify and launch

**Windows (PowerShell)**

```powershell
uv run --locked trace start --data-dir "D:\Dataset CSV" --state-dir "$env:LOCALAPPDATA\TRACE-private"
```

**Linux (POSIX shell)**

```bash
uv run --locked trace start --data-dir "$HOME/trace-input" --state-dir "$HOME/.local/share/trace-private"
```

Replace the example input path with the actual extracted folder. The command installs the locked environment, performs fresh ingestion and independent publication checks, then starts the server on [127.0.0.1:8000](http://127.0.0.1:8000/). Wait until publication succeeds; stop with `Ctrl+C`. TRACE holds the state lock throughout and binds only to loopback. A failed build never silently serves an earlier snapshot.

### 3. Reopen the approved snapshot

After a successful first setup in the default state folder above, stop the server and use:

```bash
npm run dev
```

Open [127.0.0.1:3000](http://127.0.0.1:3000/). No `npm install` is needed; this optional shortcut calls `uv run --locked trace dev`. It does **not** ingest new input or bypass a stale verification scope. Rebuild with the explicit `start` command when the input, rules or proof scope changes, retaining the existing linkage key. For custom private state paths, use the separate `trace serve` command.

[Full setup, operator audit, alternate commands and API examples →](docs/GETTING_STARTED.md)

## How verification works

<p align="center">
  <img src="docs/assets/trace-verification.svg" alt="Two independent checks: exact raw-source versus normalized SQL memberships for four fixed protocols before atomic publication, then accepted-snapshot SQL versus Python agreement and privacy threshold before each aggregate release" width="100%">
</p>

**Snapshot publication.** A source-derived independent Python evaluator and normalized SQL compare private exact membership sets (or the unavailable state) for four fixed protocols: the official question, diagnosis only, metformin exposure only, and HbA1c above 5.7% on any date. Disagreement aborts the candidate and preserves the previous approved file. Only the existing official-preset raw-source proof is exposed publicly.

**Query release.** Every supported request is evaluated independently by SQL and Python over the same accepted, approved snapshot. Counts of at least ten are eligible for release only when membership agrees. Unsupported, blocked, disagreeing and smaller results share one count-free withheld response. The receipt documents this accepted-snapshot agreement; it is not a signature or a claim that arbitrary queries were independently evaluated against raw sources.

The official question counts distinct patients with diagnosis code `44054006` on any date, age at least 18 at the earliest accepted metformin start, and an HbA1c observation `4548-4` strictly above 5.7% on a strictly later calendar day. The earliest exposure is determined before age filtering, and the lab predicate must refer to a single observation.

**Local API:** `GET /health`, `GET /quality`, `POST /query`, and `POST /query/verified`. No raw SQL, patient-level endpoint, external model call or public operator-audit dump. See the [API request example](docs/GETTING_STARTED.md#api), [exact clinical contract](docs/contract.md) and [architecture decision](docs/10_ARCHITECTURE_DECISION.md).

## Measured evidence

Two separate, observed workloads; neither is a performance guarantee or a controlled speed comparison.

| | Organizer-supplied synthetic dataset | Independent generated stress fixture |
|---|---:|---:|
| Logical source rows | **1,891,032** | **5,000,000** |
| Independent fixed-protocol membership checks | 4 / 4 agreed | 4 / 4 agreed |
| Official cohort | **66 distinct accepted-record patients** | 2,000 generated hand-labelled patients |
| Native ingest including verification | 290.75 s | 562.13 s |
| Peak ingest memory (RSS) | 1.16 GiB | 2.50 GiB |
| Evidence | [Actual-data proof](docs/RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate) | [Generated stress report](docs/evidence/scale_stress_t020.md) |

The final application passed **399 Linux tests, 397 Windows tests, 32 browser regressions and eight installed corruption demonstrations** (platform-specific skips; see [final CI](https://github.com/ThunderKhan/trace/actions/runs/52277914021)). The generated 5M-row run reconciled every row and matched independently hand-labelled sets; it is one row-volume feasibility experiment, not representative production clinical data.

Reproduce the eight deliberate failure and restoration checks using only derived fixtures:

```bash
uv run --locked python -m trace_clinical.demo
```

For developers, run the locked [regression and wheel checks](docs/GETTING_STARTED.md#verification-and-limits); the separate [scale runner](docs/evidence/scale_stress_t020.md#reproduce-locally-on-linux) describes its environment, safety limits and reproduction steps. No source data is included in hosted CI.

## Privacy and limits

TRACE exposes only accepted-record aggregate research answers. Operator row accounting and normalization impacts remain private: stop the server and use the [local audit command](docs/GETTING_STARTED.md#local-operator-audit-t014), never publish the supplied-data report. Unresolved medication identities or incompatible lab units are excluded or block affected queries.

Pseudonymization is not anonymization, and small-count suppression alone cannot prevent differencing across repeated queries. The result does not establish completeness of clinical histories or terminology. TRACE is a local synthetic-data research demonstration, not a medical decision system or production multiuser service. See [verification and disclosure limitations](docs/06_VERIFICATION.md#differencing).

## FAQ

**Why DuckDB instead of PostgreSQL or an external database?** TRACE is an embedded analytical workload for one local operator. DuckDB keeps the private snapshot and SQL computation in one process, without running or securing a separate database service. This is a deliberate scope choice, not a universal database recommendation.

**Why verify twice?** Comparing raw-source and normalized memberships for four fixed protocols catches normalization errors before publication. Comparing SQL and independent Python on the accepted snapshot checks each supported research query before release.

**Is the result of 66 hardcoded?** No. It is the measured distinct-patient answer on the organizer's supplied accepted records. Other compatible inputs and edited supported questions are executed and checked afresh; their results may differ or be withheld.

**What does “withheld” mean?** No count or receipt is returned for an unsupported, blocked, disagreeing or below-ten result. TRACE deliberately does not reveal a specific reason. This threshold does not eliminate repeated-query differencing risk.

**Does the 5M-row test prove production scale?** No. It demonstrates one measured generated workload on a single Linux host, not arbitrary data, concurrency, horizontal scaling or clinical representativeness. An external distributed layer is outside this local prototype's scope.

**Why ingest once and then use `npm run dev`?** Fresh `trace start` validates and atomically approves input. The optional shortcut only serves an already approved default private snapshot and refuses stale or unavailable state; it never guesses input paths or reruns ingestion.

## Documentation and attribution

- [Detailed setup, local API and audit](docs/GETTING_STARTED.md) · [Documentation index](docs/01_INDEX.md)
- [One-page proposal](docs/PROPOSAL.md) · [Release evidence](docs/RELEASE_EVIDENCE.md) · [Demo runbook](docs/DEMO_RUNBOOK.md)
- [AI usage and decisions](docs/08_AI_LOG.md) · [Engineering principles](ENGINEERING.md) · [Agent guidance](AGENTS.md)

MIT-licensed [TRACE code](LICENSE). Source attribution: MITRE's [Synthea Coherent Data Set](https://registry.opendata.aws/synthea-coherent-data/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)); [Coherent Data Set paper](https://doi.org/10.3390/electronics11081199). The organizer provided the subset used for the official question. The README wordmark uses the original TRACE mark and local Public Sans. Licensed UI component, Public Sans and Tabler attribution is retained in [design notices](src/trace_clinical/DESIGN-NOTICES.txt); imported engineering and agent skill references retain their original [license provenance](.agents/skills-catalog.md). The clinical pipeline is original TRACE code, and dataset files, identifiers and private state are not redistributed here.
