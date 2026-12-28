# TRACE functional release evidence

Source baseline: **`91a40ec8f3e4a44bd8d285d7f77e1b64a4f9afb4`** (T000–T008 and T010–T012 merged). The clean installed wheel's 26 runtime files were compared byte-for-byte with this baseline. T009 adds documentation, hosted checks and release verification scripts, plus a narrowly scoped Windows default-file-owner correction discovered by the hosted test job. The clinical rules and Linux data-processing logic are unchanged. The release PR records the final Git head, repeat checks and hosted results separately.

## Supplied-data installed baseline result

A fresh private directory outside Git, including paths with spaces, was used to run the actual **installed wheel** and the organizer's supplied-file equivalent (matching source fingerprints documented in the contract).

| Check | Observed result |
|---|---|
| Native ingest from clean offline locked installation | Exit 0, approved candidate published |
| Total logical source rows | 1,891,032; each source total exactly reconciles with accepted + rejected + duplicate |
| Source integrity | Fingerprint unchanged; source files not modified |
| Linkage and approval | Exact HMAC linkage independently checked; no raw source IDs retained as patient keys; proof bound to approved snapshot |
| Official privacy-gated cohort query | Released **66** distinct patients |
| Raw-source official preset Verify | Passed |
| Accepted-snapshot independent query equivalence | Passed for released official preset and measured supported custom queries |
| Full-data native Linux ingestion | 641.45 s elapsed; 1,242,236 KiB peak process RSS (~1.18 GiB) |
| Seven receipt-bearing HTTP shapes on actual installed server | Median 1,897.55 ms; max 2,478.0 ms |

Timing was measured on the shared Linux research worker with concurrent work, not a benchmark guarantee. Full-data Windows speed/RSS and very large alternate-folder disk-spill/resource limits are not established. Per-source private rejection/accounting details, patient or pseudonym sets and key/fingerprint values remain private. Below-ten or unresolved/disagreeing results release neither a count nor receipt.

## Reproducibility and behavior

- Fresh locked Linux enhancement-baseline test environment: **322 passed**, 289.11 s; one upstream Starlette/httpx deprecation warning.
- Exact native Windows enhancement baseline, independently reviewed: **319 passed, 3 POSIX-specific skipped**, 147.12 s; same upstream test warning. Actual native ACL, key mismatch/refusal, concurrent server locking, verified API/receipt and installed generated demo passed. No supplied-data Windows run.
- The first hosted Windows run correctly refused a new candidate: elevated runners had an Administrators-group default file owner despite the owner+SYSTEM-only DACL. T009 keeps the exact privacy guard, sets only the current process's default creator owner to its user within the native state-lock context when needed, and restores it on exit. Generated regressions check nested/concurrent contexts, failure paths, newly created private artifacts and an unchanged preexisting ACL. No account privilege, OS-wide setting or existing source/state ACL is changed. See final PR checks for the exact rerun.
- Offline lock check, wheel build, resource/no-private-file checks, exact byte comparison and clean installed commands passed. Used `uv sync --locked --offline --no-install-project` followed by offline wheel installation with no additional dependency resolution. The package was run outside the checkout with spaces in the environment, data and state paths.
- The installed generated alternate folder yielded uniform count-free withholding from both query routes, no receipt, and raw-source Verify withheld. Hand-labeled fixture tests cover 0/1/9/10/11, date boundaries, exact decimal/units, stable linkage, mutation and failure recovery.
- Installed `python -m trace_clinical.demo` passed **8/8**: baseline, invalid calendar day, orphan, unsupported lab unit, target-linked early medication withholding, deliberately inclusive comparator rejection, same-count membership swap rejection and restored correct preset. No source paths or individual data emitted.
- Real installed native loopback API and Chromium on the final actual-data snapshot: official preset and arbitrary supported queries, equivalent decimal receipt canonicalization, identical old route count, exact captured JSON keyboard download, stale/reset/invalid/offline response, mobile width, uniform suppressed response and no storage/external requests/private canaries passed.

The supplied data is intentionally not in the repository. To reproduce, follow [README](../README.md). Run the local unit/integration suite from the repository root:

```bash
uv sync --locked --extra test
uv run --locked --extra test python -m pytest -q
uv build --wheel
uv run --locked python tests/release/check_wheel.py dist
```

The optional real-browser release check requires locally available Playwright and Chromium, the installed native `trace` executable, and an already approved private snapshot:

```bash
python tests/release/native_browser.py --trace-executable <installed-trace> --state-dir <private-state>
```

Prepublication privacy audit: 1,454 tracked/historical path names and 1,336 reachable/staged Git blobs inspected; no sensitive dataset/key/DB path, source patient GUID, pseudonym or linkage-key match, and no matched credential-token pattern. The 213 imported skill documents retain their license catalog. This targeted audit is evidence against accidental publication, not a general secret-detection guarantee. No actual source data, generated databases, keys, receipts or private diagnostics are uploaded to hosted CI. The pinned two-platform workflow checks generated fixtures and package resources; check its actual final PR result in GitHub Actions. Lighthouse was deferred for the owner's later supervised UI work; no score is claimed.

The [proposal](PROPOSAL.md), [AI log](08_AI_LOG.md) and [demo runbook](DEMO_RUNBOOK.md) support the owner's final recording, resume and submission. No automatic deployment, video upload or event submission occurred.


## T014 rules-v2 audit and fresh release proof

Exact integrated code candidate [`347a904e85a5a7c00b045de14add2dc0d68fa8fa`](https://github.com/ThunderKhan/trace/commit/347a904e85a5a7c00b045de14add2dc0d68fa8fa), tree `87af52d70a6433b03a1a18e240efe66bf3a974b2` ([PR #21](https://github.com/ThunderKhan/trace/pull/21)). The final evidence-only documentation revision preserves all tested runtime and test files. The prior baseline above is historical. T014 restricts product identity evidence to accepted linked patients in both independent passes, redacts arbitrary categorical source values before storage, adds the owner-only audit command, and rejects stale `trace-v1` snapshots at API/CLI/report boundaries. Schema version remains 1 and re-ingestion preserves a legitimate existing linkage key; no old-rule state can be served or reported by the current rules. A new direct SQL fixture explicitly confirms non-redacted text violates the schema constraint while accepted categorical data remains nonnumeric.

| Check | Measured result on trace-v2 |
|---|---|
| Official input | PDF-linked original archive fetched; all four file size and research checksum-prefix matches; source fingerprint after ingest unchanged |
| Native installed wheel | Offline locked environment; wheel resource check and identical bytes for all 27 runtime source files; fresh private ingest exit 0 |
| Supplied input reconciliation | 1,891,032 input rows; all four accepted + rejected + duplicate totals and named reason subtotals matched |
| Categorical redaction and operator report | Real local `trace audit` independently checked rule counts; all accepted categorical cells contained only fixed marker, redaction hit count equals accepted text count; report remained private |
| Official aggregate research question | **66** distinct patients; independent raw-source Verify passed, same exact accepted-snapshot SQL and Python membership |
| Full-data Linux ingest | 325.35 s elapsed, 1,234,736 KiB peak RSS (~1.18 GiB); measured under local concurrent load, not a benchmark guarantee |
| Seven receipt-bearing native HTTP query shapes | Median 230.04 ms, maximum 482.46 ms |
| Local locked full suite | 352 passed, 1 platform-specific skip, one upstream test dependency warning (220.31 s) |
| [Hosted CI](https://github.com/ThunderKhan/trace/actions/runs/52234689038) | Ubuntu 352 passed/1 skip; Windows 349 passed/4 skips; lock, native command and wheel resource checks passed on both |
| Independent final regression review | 27 focused tests passed; confirmed orphan-neutral linked evidence, redaction and audit, stale rules refusal/rebuild, exact clinical boundaries |
| Real Chromium | Installed actual-data receipt/download, alternate queries, withheld, stale, offline and privacy passed; 11/11 fixture browser tests including stale receipt rejection passed |
| Compatible alternate fixture and deliberate corruptions | Clean installed build withheld a below-threshold fixture; audit reconciled; all 8/8 generated corruption outcomes passed |

Reproduce with the README's native commands after re-ingestion. Supplied-data detailed audit counts, raw source data, linkage key, private paths and membership never leave owner-private state. The browser shell in this candidate is the verified functional design; separate dashboard PR #17 stays under owner review. These engineering checks do not imply video recording, deployment or submission.


## T020 four-protocol publication gate

The exact tested code/launcher candidate [`c520da3586092d8f69e05d2c18b5acaad02685cb`](https://github.com/ThunderKhan/trace/commit/c520da3586092d8f69e05d2c18b5acaad02685cb), tree `874c84e7ea62c79bb09dea42d00ae778226d60fd`, was merged through [PR #23](https://github.com/ThunderKhan/trace/pull/23). The actual full-source build used the preceding core code [`5e2162c`](https://github.com/ThunderKhan/trace/commit/5e2162c41d9348f0a83abe84f59affbd80964070), tree `18b5f14bb783f6d3db28831ceafa28f621c7af1f`. The only subsequent runtime file change was the optional native CLI launcher; the installed final wheel bytes matched all 32 runtime resources, and the actual native API/browser was retested against the freshly approved snapshot. The final Credits-page removal preserves the clinical code and packaged notices; exact native installed browser and wheel checks passed on `2d18ddc`. The final generated stress evidence-only head [`8361d208`](https://github.com/ThunderKhan/trace/commit/8361d208536063de73c7a372bab2bc015bf5d69b), tree `7db3ac73be9e54fe7e8862300c81101fd29c40c0`, passed [hosted Linux/Windows CI](https://github.com/ThunderKhan/trace/actions/runs/52275995507) prior to the owner-approved merge into [main `00c3f87`](https://github.com/ThunderKhan/trace/commit/00c3f87dd20cfc58255a182d204269b25328e57f), identical tree. PR #23 was merged into [PR #22](https://github.com/ThunderKhan/trace/pull/22), then into main. Subsequent handoff documentation does not change runtime or tests.

| Check | Measured result |
|---|---|
| Source and compatibility | Previously verified original four-file source bytes unchanged; native old-scope `trace-v2` serve and audit refused; isolated fresh rebuild preserved legitimate linkage key and exact prior normalized memberships |
| Four raw-source gates | Independent exact raw vs normalized SQL membership agreement for all four supported fixed protocols before suppression; private marker bound to published snapshot; still only official raw status exposed publicly |
| Actual source rows and result | **1,891,032** logical rows reconciled; all source dispositions and private operator report matched; categorical text redaction checked; official **66** distinct accepted-record patients independently verified |
| Full installed native ingestion | 290.75 s elapsed, 1,221,396 KiB peak child RSS (~1.16 GiB), measured with concurrent local checks, not a controlled comparison to the historical T014 run |
| Seven native HTTP query shapes | Median 246.33 ms, max 453.88 ms; installed real receipt/download, alternate, uniform withholding, stale/offline and privacy passed |
| Independent generated regression | 56 raw reference tests (14 new), 9 composition, 36 marker/API/receipt focused, and 11 adversarial/metamorphic cases passed. Same-count standalone membership corruption outside the official intersection blocked publication and preserved old snapshot/key bytes; supported empty vs unavailable and below-ten sets checked privately |
| Local locked regression | 395 passed/1 platform skip on the publication candidate (238.09 s); subsequent optional launcher-focused 4 passed/1 platform skip, one upstream dependency warning on each |
| [Exact hosted code/launcher CI](https://github.com/ThunderKhan/trace/actions/runs/52270104686) | Ubuntu 399 passed/2 platform skips; Windows 397 passed/4 platform skips; one upstream test dependency warning each; lock, native command and wheel resource checks passed |
| Real browser and workspace | 32/32 fixture Chromium regressions (96.78 s); actual installed Library official editable draft, explicit Run, 66 exact receipt, definition-only recent and reopen invalidation, Data approval and no storage/external leakage passed |
| Installed alternate and corruption demo | Generated alternate folder both API routes returned exact count-free withheld; all 8/8 generated corruption cases passed |
| Local dev convenience | Actual generated native `npm run dev` served approved default owner-private state on loopback 3000, released verified receipt, retained identical snapshot bytes. No npm dependencies; requires a prior explicit successful current-scope ingest. |

The supplied-data detailed row audit, member sets, identifiers, keys and filesystem paths remain private. These measured results are not constants and do not prove clinical completeness, arbitrary raw-source query equivalence, prevention of repeated-query differencing, or a speedup benchmark. The owner-approved engineering freeze/merge is complete; actual demo recording and submission remain separate and outstanding.

### Separate generated row-volume stress check

The exact final T020 native package also passed a deterministic **5,000,000 generated-row** stress run (10,000 invented patients), with all four hand-labelled membership sets agreeing across raw-source, SQL and accepted-snapshot verification. All generated dispositions reconciled: 4,999,200 accepted, 500 rejected and 300 duplicates. Native ingest including publication checks took 562.13 s, peak child RSS 2.50 GiB; 12 sequential verified receipt requests across four shapes had maximum observed latency 793 ms. This is a one-run generated workload, not production capacity or a controlled speed comparison. The [measured stress report and reproduction command](evidence/scale_stress_t020.md), [safe generated aggregate JSON](evidence/scale_stress_t020.json) and [exact runner](../scripts/scale_stress.py) are retained separately from the verified organizer-data 66 result. No production runtime or data files added.
