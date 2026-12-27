# Hackathon Submission and Evidence Checklist

Event: Dumroo Hackathon 2026 Problem 3. Start Dec 27 at 7 PM IST; suggested code freeze Dec 28 at 3 PM IST; deadline Dec 28 at 7 PM IST. Tracking website is the only submission route. Top ten internship opportunity is per organizer announcement, not a guaranteed offer. Do not include the private tracking link in public repository.

- [ ] Correct public GitHub repo and README with verified setup and one-command run using a compatible folder; no source dataset, dumped store, credentials, personal CV or raw patient data committed.
- [x] Complete mandatory ingestion, normalization, privacy and aggregate query API; required research question computed over accepted-source snapshot with explicit limitation; ≥3 deliberate bad input cases exercised.
- [x] Final local tests and verification, clean installed package, real browser behavior and small cohort suppression established. The owner still records the submission video.
- [ ] Short demo video link: run preset, explain clinical criteria, demonstrate alternate query, bad inputs, privacy suppression and Verify. No fabricated result.
- [ ] One-page proposal: problem, actual design, rationale, tests and measured result, limitations, omitted features and why, AI log (what tools helped, mistakes, corrections/rejected suggestions), upstream reuse attribution.
- [ ] Resume PDF or DOCX (submitted privately through tracker, do not commit).
- [ ] Optional live link only if safe; no PPT required.
- [ ] Verify submission receipt before deadline. Finalist call: explain code, answer new research question and make small live modification. Prepare by understanding normalization, date/age logic, SQL criteria and privacy rules.

## Final release evidence gate

- [x] T010 supported-query independent verification, T011 released receipt and T012 real corruption demo merged and independently verified.
- [x] [One-page proposal](PROPOSAL.md) revised with exact final measured result and limits.
- [x] [Demo runbook](DEMO_RUNBOOK.md) exercised on the final native app; video capture/review remains with the owner.
- [x] Locked local tests on Linux and Windows, wheel installation outside the repo with paths containing spaces; no supplied dataset in hosted fixtures. Hosted CI is tracked separately on the release PR.
- [x] Exact final source run (local), safe released result and verification; private reconciliation and resource measurements. No public diagnostic or suppressed count leakage.
- [x] Final source audit (tracked files and relevant history) and attribution passed. Release commit/link recorded in PR; resume kept private.

The [release evidence](RELEASE_EVIDENCE.md) records the final installed-wheel result and verified functionality. Hosted CI, final video link, private resume and actual submission receipt must be checked separately; the owner controls the recording and submission. No final dashboard visual redesign was performed.

## AI and provenance log
Maintain `08_AI_LOG.md`. Record actual work, not invented errors or outcomes; add a clear upstream license notice for reused files. Core project must be built during event. Use only supplied synthetic data and derived fixtures. No additional patient dataset. Frozen evidence corresponds to the exact submitted commit.
