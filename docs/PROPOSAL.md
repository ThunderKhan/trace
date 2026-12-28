# TRACE — Transparent Research Analytics and Cohort Evaluation

**Dumroo Hackathon 2026 · Problem 3 · Ayan Khan**

**66 verified distinct patients · 1,891,032 input rows reconciled · 8/8 corruption checks passed**

**Problem and design.** TRACE turns the organizer’s four synthetic clinical CSVs into one validated, private dataset. A one-command Python/DuckDB pipeline accounts for every row, normalizes dates, supported drug ingredients and equivalent units, uses stable keyed patient links, redacts categorical free text, and publishes atomically. A local operator-only report exposes exact rule counts. FastAPI supports bounded, parameterized aggregate queries with no patient records and a minimum release count of ten.

**Original feature: Verify.** Equal counts can hide different people. This motivated an independent membership comparison. The official preset’s raw-source Python evaluator checks normalized SQL; every supported query independently checks membership over the same accepted snapshot. A released-result receipt records query, count, version, scope and method without identifiers; it is not a signature. Generated bad inputs exercise invalid dates, orphan references, incompatible units, a wrong comparator and a same-count membership swap.

**Reproducible proof.** The installed core returned 66: diabetes SNOMED 44054006 at any date, age ≥18 at earliest accepted metformin START, HbA1c LOINC 4548-4 >5.7% on a strictly later written day. Independent membership, private audit and redaction checks passed. Full ingest: 325.35 s, peak RSS 1.18 GiB. Seven HTTP query shapes: median/max 230/482 ms; real Chromium verified receipt download and withholding. Hosted Linux 352 passed / 1 skip; Windows 349 passed / 4 platform skips (one upstream warning each). Independent seven-case acceptance, 27 targeted tests and all eight installed corruption checks passed.

**Limits and omitted scope.** Counts describe accepted records, not complete histories; unresolved drug identity or unsupported units are excluded or block affected queries. Pseudonyms and threshold suppression do not defeat repeated-query differencing. Production would need authentication, limits on overlapping queries, disclosure-ledger checks or formal privacy budgets. Optional date shifting was omitted to avoid changing calendar boundaries; real-patient use, external terminology, public hosting and multiuser infrastructure are out of scope.

**AI log and provenance.** ChatGPT/JARVIS and GPT-6.2 Astra Ultra agents assisted research, implementation and independent review. AI errors in decimal coercion, drug matching, receipt validation and Windows ACLs prompted fixes. The audit corrected orphan medication evidence, arbitrary text retention and missing operator reporting. Only organizer MITRE/Synthea Coherent data (CC BY 4.0) and derived test fixtures are ingested. The 833036/captopril veto is informed by NLM/DailyMed, not an imported mapping. Core code is new; reusable tooling is attributed.

[GitHub repository](https://github.com/ThunderKhan/trace) · [Core proof 347a904](https://github.com/ThunderKhan/trace/pull/21) · [AI log](https://github.com/ThunderKhan/trace/blob/main/docs/08_AI_LOG.md) · [Green CI](https://github.com/ThunderKhan/trace/actions/runs/52234689038)
