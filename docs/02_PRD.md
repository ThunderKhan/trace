# Product Requirements Document — TRACE

**TRACE: Transparent Research Analytics and Cohort Evaluation.** Status: approved scope for implementation during Dumroo Hackathon 2026, Problem 3. See [architecture decision](10_ARCHITECTURE_DECISION.md) and [implementation plan](11_IMPLEMENTATION_PLAN.md). The official brief and event rules are the governing source; this document is not a claim of completed work.

## Goal and users
Enable a researcher to ask how many synthetic patients satisfy explicit clinical criteria and trust the answer without seeing an individual record. The primary user is a local researcher; the judge must be able to rerun the tool on a different compatible folder and change a question in a 15-minute finalist call. This is research analytics, not clinical decision support or medical diagnosis.

## Requirements
| ID | Requirement | Observable acceptance |
|---|---|---|
| PR-01 | Ingest the four supplied CSV files in one configurable run | All inputs have mutually exclusive accepted/rejected/duplicate dispositions; one local store; a rerun is equivalent |
| PR-02 | Normalize dates, generic drug names and supported units | Explain rules and affected row counts; preserve distinct measurements; reject unsupported ambiguity safely |
| PR-03 | Protect patient identity | Stable pseudonyms inside private storage; no personal identifiers, individual records or raw rejected rows released |
| PR-04 | Query diagnosis, medication and lab values | Reusable validated aggregate API; no arbitrary SQL or hardcoded answer |
| PR-05 | Answer required metformin/HbA1c cohort | Distinct patients with diabetes SNOMED 44054006 on any date, age ≥18 at first metformin START, HbA1c LOINC 4548-4 >5.7% on a strictly later calendar day |
| PR-06 | Refuse counts below 10 | 0–9 and valid unsupported/target-ambiguous queries uniformly withheld, exactly 10 eligible when supported; document combined-query differencing risk |
| PR-07 | Break the system deliberately | Show ≥3 new derived bad input cases and safe, observable handling |
| PR-08 | Verify and explain | Independent cohort comparison internally, hand-labeled end-to-end fixture, audit accounting, one-page proposal with real AI log and limitations |
| PR-09 | Reproducible delivery | Public repository without source data, one-command run for any compatible folder, demo link and resume; no secret keys |

## Experience
Provide a functional researcher web interface with an editable official query template, clear permitted result or suppression, rule explanations, data quality summary, and Verify status backed by actual checks. The API remains usable without the UI. Use the fixed accepted-normalized-records scope caveat for every count; no full raw-source or clinical completeness claim. Final dashboard visual design will be directed and supervised by the owner later; functional UI work proceeds independently. No raw patient table or drill-down, no arbitrary logic editor, no account or cloud dependency. Optional privacy-safe reproducibility receipt may include dataset fingerprint, query criteria, pipeline version, release decision, and duration; no exact suppressed count or membership.

## Success
Judging weights: correctness 25, privacy/safety 25, code quality 20, original thinking 15, demo/explanation 15. Core success is behavior demonstrated on actual supplied data and hand-labeled derived fixtures, not a polished dashboard alone. No invented dataset result. Date shifting is optional; if added, its invariance must be proven. ML, GPU, real medical data, auth, collaboration, large framework, and live deployment are out of MVP scope.
