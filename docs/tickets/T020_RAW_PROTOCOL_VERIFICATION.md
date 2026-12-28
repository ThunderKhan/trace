# T020 — Four-protocol independent raw-source publication gate

**Status:** DONE — engineering verified, owner-approved implementation and final merge through PRs #23 and #22 into main `00c3f87`. **Base:** verified trace-v2 core and T019 workspace. **Priority:** Final engineering assurance; not a new API or clinical estimand.

The official raw-source oracle and accepted-snapshot SQL/Python query checks cover different failure classes. Normalization defects outside the official intersection can affect standalone research queries while all previous checks agree. Extend the raw gate rather than adding infrastructure or guessing performance gains.

## Contract

- Independently evaluate four fixed complete definitions from the supplied source, using the existing source scans: official preset, diabetes diagnosis SNOMED 44054006 any date, metformin exposure by ingredient any age, HbA1c LOINC 4548-4 strictly >5.7% any date.
- Compare each unthresholded private raw-reference membership with normalized SQL (including supported empty/below-ten sets), and compare unavailable states distinctly from empty sets. A mismatch fails the candidate verification, so publication refuses and the last approved snapshot remains unchanged. No imported clinical mapping, patient data, new public diagnostics or receipt expansion.
- Bind approval to the current private `source_verification_scope=four-fixed-protocols-v1` marker and snapshot; only the actual four-protocol callback can stamp it. Pre-T020 v2 snapshots are stale for serving/audit; fresh ingestion retains the existing private linkage key. Public trace-v2 normalization semantics, official-only raw proof status and accepted-snapshot receipt method stay unchanged.
- Existing arbitrary supported queries still compare SQL/Python on the accepted immutable snapshot and fail closed uniformly; don't claim an independent raw-source check of arbitrary requests or complete source clinical histories.
- Keep the T014 measured 325.35 s / 1.18 GiB as historical baseline. Avoid repeated raw scans and benchmark the fresh T020 installed build; no speedup promise.

## Acceptance gates

- [x] Independently hand-anchor all four sets and unavailable cases. Compare supported empty/low counts before privacy withholding. Confirm standalone valid targeted failure blocks only affected raw protocol/preset scopes while irrelevant orphans remain excluded; no additional per-protocol output or patient IDs.
- [x] Deliberately inject a same-count wrong standalone membership outside the official cohort; official source comparison remains correct, but new gate rejects publication. Verify previous approved bytes/key preserved. Also prove wrong count/availability rejected and matching unavailable agreement handled correctly.
- [x] Run deterministic generated membership invariants (strict versus inclusive numeric threshold, increasing age/threshold, intersections, equivalent supported date/unit forms and input order/duplicates as applicable). Before/after can overlap on different events; do not assert a partition.
- [x] Pre-T020 marker refusal in serve/audit; one-command native start rebuilds fresh state with original key, no stale fallback. Preserve existing receipt, uniform withholding and private audit policy; fresh actual supplied data reconciles 1,891,032 rows and official accepted-record 66 if independently reproduced, four private agreements and actual resource/time measurements (record observed, never hardcode).
- [x] Exact installed-wheel generated alternate and eight corruption checks, browser/receipt/privacy, regression/native/hosted Linux/Windows tests and no data/key files or private diagnostics published. Record exact commit/CI and actual independent evidence in release notes and final proposal; no recording until owner approves readiness.

The integrated native installed wheel reproduced 66 from all 1,891,032 source rows with four actual private raw-source/SQL agreements and unchanged original linkage key/source bytes. Actual code/launcher candidate [`c520da3`](https://github.com/ThunderKhan/trace/commit/c520da3586092d8f69e05d2c18b5acaad02685cb), [hosted CI](https://github.com/ThunderKhan/trace/actions/runs/52270104686), and [release evidence](../RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate) record the measured gates. The final one-page proposal PDF is rendered and verified, including the separate [5M generated-row stress proof](../evidence/scale_stress_t020.md). Demo recording/submission remain separate outstanding deliverables.

The organizer PDF remains authoritative. The accepted-record scope and repeated-query differencing caveat remain. No submission or recording made.
