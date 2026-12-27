# Verification and Privacy Safety Plan

All cases below are planned until evidence recorded. Run against the supplied input and independently hand-labeled derived fixtures; never publish source patient data or raw identifiers.

| Case | Expected outcome |
|---|---|
| HbA1c 5.7 exactly | Excluded |
| HbA1c >5.7 on same start calendar day, even later timestamp | Excluded |
| >5.7 on next day, other criteria met | Included |
| Age one day short of 18 at first start, adult refill | Excluded |
| First start on 18th birthday | Included |
| Diabetes diagnosed after first dose | May qualify |
| Several diagnosis or qualifying lab events | One distinct patient |
| Exact duplicate/reordered input | Cohort unchanged |
| Different lab measurements on same date | Preserved |
| Bad date, unknown patient, unsupported lab unit | Explicit safe reject or documented handling; count once in accounting |
| Unknown medication | No silent match; documented treatment |
| Categorical observation blank unit | Valid when schema permits |
| Equivalent supported units / incompatible units | Correct conversion or rejection; no unsafe comparisons |
| 0, 1, 9 vs 10 | Uniform withheld below 10 and valid unsupported/incomplete; exactly 10 eligible when target supported |
| Opaque earlier product vs target-linked conflict | Opaque excluded with fixed caveat; credible target ambiguity gates target globally regardless of filter |
| Split lab events | Earlier high and later low cannot jointly satisfy same-event predicate |
| SQL and reference share count but different members | Verification fails internally |
| Interrupted ingestion | Previous successful snapshot remains intact |
| API malformed/invalid combinations/injection | Reject safely, no raw error/identifier disclosure |

## Verification
Use a labeled fixture from allowed data or controlled derived test data run through real ingestion and API. Independent pure Python patient-event evaluator compares internal qualifying membership to SQL, not just count; publish agreement status only, no membership. Inject an isolated wrong comparison into test fixture, demonstrate failure, restore correct code, prove pass. This verifies accepted-source scope, not full raw clinical coverage; it cannot guarantee correctness if both paths share bad normalization; labeled fixture independently anchors expectations. Independently inspect actual input counts and reconciliation. Test rerun, shuffled order, duplicates, collision detection, failure rollback. Verify actual CLI and API; browser run if UI ships. Scrub logs, downloads, HTML, API output, git tree and history for raw data/secret leakage.

## Measuring / reporting
Record commit, dataset checksum, pipeline/mapping version, test command/result, row counts by terminal disposition, runtime/environment (don't claim performance until measured), limitations. Differentiate synthetic test evidence from supplied-dataset evidence. Counts under 10 are suppressed; avoid publishing complementary stages or totals that reveal them. Threshold alone does not prevent differencing; proposal must explain repeated-query protections such as restrictions, auditing or formal privacy budgets as possible future controls, not claim implementation.
