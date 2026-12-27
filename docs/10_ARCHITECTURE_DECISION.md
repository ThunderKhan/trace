# TRACE — Architecture and Research Decision

**Approved by the project owner, 27 Dec 2026, after a 15-minute six-reviewer design review.** This record governs any conflicting earlier proposals. Implementation has not started.

## Goal and evidence

Researchers must be able to obtain accurate, reproducible, privacy-gated distinct-patient counts from a configurable folder of the organizer's four synthetic CSVs, with explainable row dispositions and normalization. No individual records may be released. The original Problem 3 PDF governs the required query, small-count threshold, submission and alternate-folder requirement.

| Checked finding (research report, not integrated application) | Result / limitation |
| --- | --- |
| Input rows | 1,891,032; 1,249 exact observation duplicates |
| Structural issues | no orphans or invalid populated dates reported; 70 reversed optional medication STOP dates |
| Medication descriptions | 148/164 (90.24%) explicitly list generic ingredients; 16 ambiguous/brand-only |
| Medication rows | 369,779/371,210 explicit (99.61%); 1,431 ambiguous; code-description conflicts may overlap, so remeasure final dispositions |
| Medication conflict | code 833036 vs supplied captopril description; public NLM/DailyMed evidence contradicts it; quarantine, never invent replacement ingredient |
| Units | five codes with conflicting units; no unsafe conversions |
| Cohort reconnaissance | SQL and independent Python membership agreed on 66; 15/15 labeled direct-rule cases; not the final app result |
| Isolated performance | DuckDB load/selected checks 3.17s, queries 56/34 ms, reference scan 5.86s; no full pipeline/Windows benchmark |
| Reviewer synthetic memory probe | 200K eight-field tuples +126 MiB, approximate 935 MiB linear estimate at 1.48M; actual machine RSS not measured |

## Architecture alternatives and vote

Six senior reviewers evaluated three options after a ≥5-minute primary-source research phase and ≥15-minute overall review.

| Option | Tradeoff | Vote |
| --- | --- | --- |
| A. Strict Python CSV + DuckDB + FastAPI + static UI | Small embedded analytical store, explicit accounting, no DB/frontend server dependency | 6 |
| B. Python + SQLite | Reliable fallback; query/index and exact scaled-number proof needed; no demonstrated advantage | 0 |
| C. DataFrame/Polars or separate services/UI | More dependencies, duplicated representations, uncertain reject accounting; no measured need | 0 |

Approved A. Python 3.12, tested/pinned DuckDB 2.0.1 appender, Pydantic, FastAPI/Uvicorn, pytest, locally served HTML/CSS/JS, no remote model or DB. Native reproducible CLI first; Docker optional later. Prefer one local process per invocation. Build candidate with one writer, publish only after checking; serve approved read-only snapshot on 127.0.0.1, no live rebuild. Use an import package `trace_clinical` (not stdlib `trace`), console script `trace`. Pin dependencies and wait to claim actual commands until implemented/tested. Functional web interface is included as a separate frontend workbench. The owner supplies the exact dashboard visual reference and supervises final UI design later; no final aesthetics or visual polish are approved now.

## Medication scope vote and dissent

**L: 5 votes; S: 1 vote.** Owner approved L: counts are exact over accepted normalized, source-recorded evidence, not exhaustive clinical history. The source-only mapping cannot be assumed complete. Suppress/withhold a target if *credible target-specific* unresolved evidence exists independently of selected cohort filters, e.g. explicitly target-linked contradictory code/name, partial combination, or malformed earlier target START. Fully opaque names without a source-evidence target link are quarantined, not assumed clinically non-target. Every result has a fixed scope caveat; private audit explains limitations. A small percentage of opaque rows does not prove absence of a clinically relevant earlier exposure. The dissent preferred withholding for any possibly target-opaque row to preserve complete raw-source inference; it is recorded and not dismissed.

**Approved estimand:** distinct eligible patients within accepted, source-derived normalized records under the published rules. In UI and reports: “Count from accepted, normalized records. Excluded or unresolved source records are not included. This result does not establish completeness of the original patient histories.” Verify status applies only to the specific implemented preset and snapshot/estimand; no raw-source-complete claim or hardcoded 66. If target-linked ambiguity blocks it, report withheld rather than fabricate success. Structural invalid rows are excluded under documented rules. If independent private sensitivity research can prove membership invariant under all plausible opaque assignments, document it as extra evidence only; do not claim it without a measured check.

Organizer PDF says use only supplied and derived test data, and generic drug normalization. Public terminology research informs validation and QC, not imported runtime data. No bundled RxNorm external mapping or live lookups unless organizer explicitly permits; if authorized, assess versioned licensed reference-only rules separately and reverify. Source-derived labels and code-consistency rules remain portable to different folders; no source patient IDs or hardcoded answers. Explicit generic and supported combinations, no guessing brand-only ingredients. Do not treat the projected 14,845 quarantine count as final: unresolved/contradiction categories must reconcile without double counting.

## Frozen design intent (T000 makes executable)

- Strict Python CSV (explicit encoding, newline='', strict reader, named header shape, logical source ordinal; width mismatch recoverable if framing known; uncertain quoting/encoding abort). Deduplicate complete parsed row before trimming/truncation/dropping fields. Do not dedup same patient/date alone. Stable canonical source ordinal; row accounting fixed priority and separate rule hits. Keep raw tuples transient, exact equality; profile actual memory, no hash-only dedup. Bounded validated appender batches, explicit transaction and error abort. Fallback exact private staging only if measured memory requires it; never mix raw staging into published DB.
- One normalized store and safe private rejection/removal ledger; no raw parser text or identifiers. Patient Id/PATIENT link becomes HMAC-SHA256 with random persistent private secret, domain separation and collision checks; drop unused names/address/government IDs, retained event identity only if necessary and pseudonymized. Input folders read-only, private output state not in repo. No key regeneration if established state exists. On Windows use a genuinely private directory; chmod alone does not establish ACL protection.
- Dates: validate complete written date/timestamp and keep written calendar date, not UTC conversion. Actual birthday age, leap birthdays March 1 in non-leap years as declared policy, earliest accepted target START before age. Any-date diabetes diagnosis. HbA1c 4548-4 in %, strict >5.7 and later calendar day; same event must satisfy value/unit/timing. Distinct patients only.
- Canonical lab units frozen by code/rule; globulin 10834-0 g/L, g/dL ×10 exact; 33914-3 plain mL/min quarantined (area normalization cannot be inferred), keep indexed form; three enzyme codes quarantine incompatible IU-like labels without assay evidence. Valid categorical blank unit allowed; nonfinite/numeric malformed values rejected. Profile precision/scale before freezing `DECIMAL(P,S)` ≤38 and reject excess precision; no silent float division/rounding.
- Typed bounded AND query: optional diagnosis, ingredient, one numeric lab predicate, age at first use and relative timing require ingredient. At least one filter; exact decimal string + permitted units/comparators; bind values, allowlist operators, no arbitrary SQL/IDs/negative exclusions. Support standalone diagnosis/drug/lab plus combined examples. Generic 422 for schema-invalid, 503 unavailable; valid but unsupported, target-blocked, and counts 0–9 have exactly one count-free `{"status":"withheld"}` response; released response `{"status":"released","count":N}` N≥10 only. Avoid public dynamic capability/vocabulary oracle, input echo, intermediate counts, complementary totals, patient keys, audit details, logging raw errors. Fixed caveat across all queries. Explain differencing residual risk in writing; no formal anonymity/security claim.
- Independent Python reference for official preset compares private qualifying membership to SQL, not just count. No shared production normalization/date/query code; share written contract and HMAC encoding only. Mark scope/coverage limits honestly. Labeled full four-file fixture checks ingestion→API, deliberate wrong predicate detects failure, alternate folder and no-hardcoding tests. Verify actual published snapshot, not mocked data.
- One local query builder/dashboard: official preset, editable fields, aggregate result/withheld, static source limitation, dataset readiness, safe quality summaries, Verify tied to exact snapshot/preset. No patient lists, stage funnels or rare-code catalogue. No CDN, external analytics, storage of query history, debug errors or stale count; local loopback, no-store, fixed static assets, bounded requests. Private operator audit preserves exact rule counts required by brief.

## Test that could disprove the selected design

Before broad coding, prove the declared data/query contract against a hand-labeled four-file derived fixture and actual installed DuckDB appender. Include ≥10 qualifying, 9 suppressed variant, underage first+adult refill, equality and same-day exclusion, split lab events, irrelevant and target-linked ambiguity, duplicates, orphan, bad width/invalid date, unknown unit. Test private working memory and failure publication on Windows, then full input and alternative folder. Fail readiness or revise design if contract, runtime, normalization scope or verification cannot be supported. No fake CI or proof claims.

## Primary references

[Python CSV](https://docs.python.org/3.12/library/csv.html), [DuckDB appender](https://duckdb.org/docs/2.0/clients/python/appender), [DuckDB transactions](https://duckdb.org/docs/2.0/sql/statements/transactions), [numeric types](https://duckdb.org/docs/current/sql/data_types/numeric), [date functions](https://duckdb.org/docs/current/sql/functions/date), [DuckDB concurrency](https://duckdb.org/docs/2.0/connect/concurrency), [LOINC 10834-0](https://loinc.org/10834-0/), [LOINC 33914-3](https://loinc.org/33914-3/), [UCUM](https://ucum.org/ucum), [NLM RxNorm history](https://lhncbc.nlm.nih.gov/RxNav/APIs/api-RxNorm.getRxcuiHistoryStatus.html), [FastAPI validation](https://fastapi.tiangolo.com/tutorial/handling-errors/), [OpenSAFELY labeled tests](https://docs.opensafely.org/ehrql/how-to/test-dataset-definition/), [ONS differencing](https://www.ons.gov.uk/methodology/methodologytopicsandstatisticalconcepts/disclosurecontrol/policyonprotectingconfidentialityintablesofbirthanddeathstatistics), [DORA small batches](https://dora.dev/capabilities/working-in-small-batches/). Source clinical CSVs never included. No actual code or performance result from this review.
