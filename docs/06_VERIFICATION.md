# Verification and Privacy Safety Plan

The cases below define test expectations; [release evidence](RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate) records current verified engineering outcomes. Run against the supplied input and independently hand-labeled derived fixtures; never publish source patient data or raw identifiers.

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
| Categorical observation blank unit with a printable nonblank value | Valid when schema permits; T014 retains event metadata, replaces free text with `<redacted>`, accounts for `text_value_redacted` |
| Orphan medication description contradicts accepted-patient product identity | T014: orphan rejected and accounted for, does not poison linked product evidence; actual accepted-patient ambiguity still gates target |
| Owner-local audit report | T014: exact source reconciliation and each reason/hit; refused for stale, unsafe, unapproved or locked state; no public diagnostic route |
| Equivalent supported units / incompatible units | Correct conversion or rejection; no unsafe comparisons |
| 0, 1, 9 vs 10 | Uniform withheld below 10 and valid unsupported/incomplete; exactly 10 eligible when target supported |
| Opaque earlier product vs target-linked conflict | Opaque excluded with fixed caveat; credible target ambiguity gates target globally regardless of filter |
| Split lab events | Earlier high and later low cannot jointly satisfy same-event predicate |
| SQL and reference share count but different members | Verification fails internally |
| Standalone diagnosis/medication/lab membership swapped outside official cohort, unchanged official and standalone count | T020 refuses new publication and keeps prior approved snapshot unchanged |
| Matching unavailable per-protocol states, or matching supported empty/below-ten sets | Agreement checked privately before threshold; normal privacy release rules still apply |
| Approved v2 snapshot without current verification-scope marker | T020 audit/serve refuses stale proof; fresh ingest with the same linkage key is required |
| Interrupted ingestion | Previous successful snapshot remains intact |
| API malformed/invalid combinations/injection | Reject safely, no raw error/identifier disclosure |

## Verification
Use a labeled fixture from allowed data or controlled derived test data run through real ingestion and API. The T020 independent pure Python raw-source evaluator must compare all four fixed protocol memberships (official, diabetes only, metformin only, HbA1c >5.7% any date) with normalized SQL, using the same source scans, not just count; compare supported private sets even when below ten, and matching unavailable states without treating them as empty or proof of no disease. Any discrepancy aborts atomic publication. A separate independent Python evaluator compares all supported queries over accepted normalized records. Publish only the existing official raw-source proof and accepted-snapshot receipt; no additional source membership or status. See [T020](tickets/T020_RAW_PROTOCOL_VERIFICATION.md) for verified acceptance gates. Inject an isolated wrong comparison into test fixture, demonstrate failure, restore correct code, prove pass. This verifies accepted-source scope, not full raw clinical coverage. The four predefined raw checks reduce the shared-normalization blind spot for these protocols, but do not verify arbitrary source queries or every normalization rule. Labeled fixtures independently anchor expectations. Independently inspect actual input counts and reconciliation. Test rerun, shuffled order, duplicates, collision detection, failure rollback. Verify actual CLI and API; browser run if UI ships. Scrub logs, downloads, HTML, API output, git tree and history for raw data/secret leakage.

## Measuring / reporting
Record commit, dataset checksum, pipeline/mapping version, test command/result, row counts by terminal disposition, runtime/environment (don't claim performance until measured), limitations. Differentiate synthetic test evidence from supplied-dataset evidence. Counts under 10 are suppressed; avoid publishing complementary stages or totals that reveal them. Exact per-rule row counts are operator-private; derived fixtures can demonstrate them publicly. Rebuild under the current rules and validate the real audit CLI before final publication.

## Differencing

A researcher could submit overlapping permitted queries yielding 20 and 19 and subtract to infer a single person's contribution; a threshold of ten does not prevent that. A production system would authenticate researchers, constrain or preapprove overlapping cohort definitions, limit repeated/near-identical queries, and maintain a protected disclosure ledger checked before each release (including complementary groups). For broader exploratory access, study formal differential-privacy mechanisms and an enforced per-user privacy budget instead of claiming suppression guarantees anonymity. These controls, including authentication and query-history storage, are deliberately outside this local synthetic demonstration; no production or real-patient use is supported.
