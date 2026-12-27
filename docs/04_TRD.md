# Technical Requirements Document

## Architecture and boundaries
Python application, DuckDB persistent analytical store, FastAPI/Pydantic API, pytest, lightweight locally served HTML/CSS/JS. Use one dependency declaration and documented one-command CLI. Suggested modules: ingestion and mappings, pseudonymization, query definitions/SQL, privacy release, verification, API adapters, presentation. Keep core calculations independent of web framework; use one write owner, atomic complete snapshots, read-only research access. Command signatures proposed, confirm actual implementation in README (do not invent successful commands).

## Data contract
Input: patients.csv (3,539), conditions.csv (35,874), medications.csv (371,210), observations.csv (1,480,409); total 1,891,032 rows per official brief. PATIENT points to patients.Id. These figures are baseline checks, not validation constraints for other folders. The reconnaissance reports 1,249 exact observation duplicates, 161 medication codes, 155 observation codes; independently reproduce before claiming them. Input path configurable; no raw artifacts uploaded.

Stage explicit schema/date/number parsing; terminal disposition per row: accepted, rejected, removed exact duplicate. Every event must reference an accepted patient. Keep distinct same-day measurements. Audit safe source ordinal/reason/action, not raw parser lines; one disposition per row even if multiple errors. Transformation counters separate. Keep original input immutable; transactional or atomic publication; rollback on failure, repeat run equivalent.

Private analytical tables: patients(pseudonym, birth_date), conditions(pseudonym, code, start/stop), medications(pseudonym, RxNorm code, start/stop, normalized ingredient mapping), observations(pseudonym, LOINC code, date, numeric or categorical value, canonical unit), restricted rejection ledger. Use HMAC with stable secret (not committed), detect collisions, remove unnecessary identifiers. Combination drug ingredient bridge avoids duplicating events.

## Clinical normalization
Version and document mappings across all observed medications including brands and combinations; normalize case and use known RxNorm codes/ingredient labels. Code 860975 observed for metformin, verify against actual data; no ambiguous substring inference or silent unknown match. Document treatment for unfamiliar codes. Investigate unit conflicts 33914-3, 10834-0, 6768-6, 1742-6, 1920-8; document valid dimensional conversions vs incompatible or unsupported units; body-surface-area-adjusted vs unadjusted is not inherently equivalent. Categorical blank units may be valid; numeric records require validated units.

## Core cohort
Diabetes diagnosis code 44054006 any date; metformin first START (minimum calendar date before age filtering); completed age ≥18 on first start; an HbA1c LOINC 4548-4 value >5.7%, later *calendar day* than earliest start. Use dates as written, calculate birthday correctly (not year boundary difference or division by 365); count distinct patients once. No additional timing rule for diagnosis. Document leap birthdays and invalid dates; trace exact SQL against independent Python oracle.

## API (proposed)
- POST /query, bounded optional diagnosis code, medication ingredient, minimum age at first medication, lab code, comparison, threshold, unit, temporal relationship; validate compatible combinations/operators; parameter bind values and allowlist structural SQL. The preset uses same mechanism.
- GET /quality: approved safe aggregate accounting/normalization/verification stats; no raw rejected rows; suppress privacy-sensitive breakdowns.
- GET /health: dataset readiness and non-sensitive version.
- GET /: lightweight interface.
Unknown/incompatible inputs clearly rejected without echoing sensitive values. Counts 0–9 return a uniform suppressed result with no precise count; count ≥10 eligible. No public pseudonyms, membership, patient lookups, arbitrary SQL, unsafe exports. Explain residual differencing risk and possible query restrictions/budget in writing; not required to implement full protection.

## Reliability
Use typed request/domain structures; test error cases, collision, malformed CSV, unknown patient, invalid unit/date, and reruns. Independent Python reference compares membership privately with DuckDB. Verify on labeled fixtures through ingestion and API (shared normalization can be wrong). Pin versions; no credentials/data in Git. See verification plan and ENGINEERING.md.
