# Technical Requirements Document

## Architecture and boundaries
The [owner-approved decision](10_ARCHITECTURE_DECISION.md) freezes accepted-source scope, unit strategy, privacy envelope and ticket ownership; it takes precedence over exploratory design.
Python 3.12 application, DuckDB 2.0.1 embedded persistent analytical store, bounded appender, FastAPI/Pydantic API, pytest, lightweight local functional HTML/CSS/JS (visual design owner-supervised). Package `trace_clinical`, console `trace`; native CLI first. Use one dependency declaration and documented one-command CLI (`uv run --locked trace start --data-dir <input-folder> --state-dir <private-state>`); hold the same private state lock from fresh approved publication through loopback server shutdown. Separate ingest/audit/serve commands remain available. Suggested modules: ingestion and mappings, pseudonymization, query definitions/SQL, privacy release, verification, API adapters, presentation. Keep core calculations independent of web framework; use one write owner, atomic complete snapshots, read-only research access. See README for installed commands and see the verified T014 `trace-v2` candidate and the historical baseline in release evidence.

## Data contract
Input: patients.csv (3,539), conditions.csv (35,874), medications.csv (371,210), observations.csv (1,480,409); total 1,891,032 rows per official brief. PATIENT points to patients.Id. These figures are baseline checks, not validation constraints for other folders. The reconnaissance reports 1,249 exact observation duplicates, 161 medication codes, 155 observation codes; independently reproduce before claiming them. Input path configurable; no raw artifacts uploaded.

Stage explicit schema/date/number parsing; terminal disposition per row: accepted, rejected, removed exact duplicate. Every event must reference an accepted patient. Keep distinct same-day measurements. Audit safe source ordinal/reason/action, not raw parser lines; one disposition per row even if multiple errors. Transformation counters separate. Keep original input immutable; transactional or atomic publication; rollback on failure, repeat run equivalent.

Private analytical tables: patients(pseudonym, birth_date), conditions(pseudonym, code, start/stop), medications(pseudonym, RxNorm code, start/stop, normalized ingredient mapping), observations(pseudonym, LOINC code, date, numeric value or fixed redacted categorical marker under T014, canonical unit), restricted rejection ledger. Use HMAC with stable secret (not committed), detect collisions, remove unnecessary identifiers. Combination drug ingredient bridge avoids duplicating events.

## Clinical normalization
Version and document source-derived ingredient mappings including supported combinations; quarantine opaque brands, unknowns and contradictions; no external runtime vocabulary without organizer permission. normalize case and use known RxNorm codes/ingredient labels. Code 860975 observed for metformin, verify against actual data; no ambiguous substring inference or silent unknown match. Document treatment for unfamiliar codes; reported 1,431 opaque rows are a limitation, not evidence of no metformin. Use fixed accepted-source caveat and snapshot-wide credible target ambiguity capability. Investigate unit conflicts 33914-3, 10834-0, 6768-6, 1742-6, 1920-8; canonical globulin 10834-0 g/L (g/dL ×10 exact); document valid dimensional conversions vs incompatible or unsupported units; body-surface-area-adjusted vs unadjusted is not inherently equivalent. Categorical blank units may be valid; numeric records require validated units.

## Core cohort
Diabetes diagnosis code 44054006 any date; metformin first START (minimum calendar date before age filtering); completed age ≥18 on first start; an HbA1c LOINC 4548-4 value >5.7%, later *calendar day* than earliest start. Use dates as written, calculate birthday correctly (not year boundary difference or division by 365); count distinct patients once. No additional timing rule for diagnosis. Document leap birthdays and invalid dates; trace exact SQL against independent Python oracle.

## API and private reporting
- POST /query, bounded optional diagnosis code, medication ingredient, minimum age at first medication, lab code, comparison, threshold, unit, temporal relationship; validate compatible combinations/operators; parameter bind values and allowlist structural SQL. The preset uses same mechanism.
- GET /quality: fixed accepted-source scope and official raw-source verification status only. No row counts or audit reasons.
- POST /query/verified: same verified release gate with receipt only on release.
- T014: local operator-only audit CLI with server stopped, private state and exact source reconciliation/reason/rule-hit counts. No public audit API.
- GET /health: dataset readiness.
- GET /: lightweight interface.
Unknown/incompatible inputs clearly rejected without echoing sensitive values. Counts 0–9, valid unsupported and target-blocked queries return `{"status":"withheld"}` without count; supported N≥10 returns `{"status":"released","count":N}`. Generic 422/503 for invalid/unready. Static caveat describes accepted normalized records, not complete source histories. No public pseudonyms, membership, patient lookups, arbitrary SQL, unsafe exports. Explain residual differencing risk and possible query restrictions/budget in writing; not required to implement full protection.

## Reliability
Use typed request/domain structures; test error cases, collision, malformed CSV, unknown patient, invalid unit/date, and reruns. Independent Python reference compares membership privately with DuckDB. Verify on labeled fixtures through ingestion and API (shared normalization can be wrong). Pin versions; no credentials/data in Git. See verification plan and ENGINEERING.md.
