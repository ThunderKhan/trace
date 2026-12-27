# Hackathon Submission and Evidence Checklist

Event: Dumroo Hackathon 2026 Problem 3. Start Dec 27 at 7 PM IST; suggested code freeze Dec 28 at 3 PM IST; deadline Dec 28 at 7 PM IST. Tracking website is the only submission route. Top ten internship opportunity is per organizer announcement, not a guaranteed offer. Do not include the private tracking link in public repository.

- [ ] Correct public GitHub repo and README with verified setup and one-command run using a compatible folder; no source dataset, dumped store, credentials, personal CV or raw patient data committed.
- [ ] Complete mandatory ingestion, normalization, privacy and aggregate query API; required research question computed over accepted-source snapshot with explicit limitation; ≥3 deliberate bad input cases exercised.
- [ ] Full tests and verification; reproduce from clean install; real demo captures; confirm small cohort suppression.
- [ ] Short demo video link: run preset, explain clinical criteria, demonstrate alternate query, bad inputs, privacy suppression and Verify. No fabricated result.
- [ ] One-page proposal: problem, actual design, rationale, tests and measured result, limitations, omitted features and why, AI log (what tools helped, mistakes, corrections/rejected suggestions), upstream reuse attribution.
- [ ] Resume PDF or DOCX (submitted privately through tracker, do not commit).
- [ ] Optional live link only if safe; no PPT required.
- [ ] Verify submission receipt before deadline. Finalist call: explain code, answer new research question and make small live modification. Prepare by understanding normalization, date/age logic, SQL criteria and privacy rules.

## AI and provenance log
Maintain `08_AI_LOG.md`. Record actual work, not invented errors or outcomes; add a clear upstream license notice for reused files. Core project must be built during event. Use only supplied synthetic data and derived fixtures. No additional patient dataset. Frozen evidence corresponds to the exact submitted commit.
