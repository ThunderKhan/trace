# T020: measured five-million-row generated stress test

**Observed PASS**, 28 December 2026. This is a deterministic, generated-only row-volume feasibility test of the exact installed [T020 release candidate `2d18ddc`](https://github.com/ThunderKhan/trace/commit/2d18ddcd7db83108862f948eac1293118b8fb960), tree `9e6694d44bf478da0e836e114ac0f15893b64760`, not a second clinical dataset or a claimed production-capacity/linear-scaling benchmark. The original organizer input was not read or duplicated by the stress runner. [Raw generated-only aggregate measurements](scale_stress_t020.json) are retained for reproducibility, not shown in the public research interface.

## Workload and independent expectation

The runner constructs 500 logical source rows per generated patient, using hand-labelled repeating groups. At 10,000 synthetic patients, this produces 5,000,000 rows: 10,000 patients, 100,000 conditions, 1,000,000 medications and 3,890,000 observations. The generator creates distinct event records rather than repeated copies, with known invalid-date, orphan, unsupported-unit, unknown-ingredient, and duplicate controls; categorical redaction, written-day boundaries, numeric conversion, and medication date correction are exercised. The generated data has intentionally limited vocabulary and a regular distribution. It is not representative clinical data.

An independently reviewed analytic label construction predicts exact memberships for the four fixed protocols: official 2,000; diabetes diagnosis only 7,000; metformin exposure only 7,000; HbA1c above 5.7 any date 8,000. The complete measured run matched those generated hand-label **sets**, not merely counts, against normalized SQL, accepted-snapshot Python and the independent raw-source Python evaluator. All four private publication checks passed. Counts here are **solely from invented fixtures**, not the organizer dataset or actual patient membership.

| Measure | Observed, one complete run |
|---|---:|
| Source rows | 5,000,000 |
| Accepted / rejected / exact duplicates | 4,999,200 / 500 / 300 |
| Source bytes | 427,467,012 (407.7 MiB) |
| Generated-file creation (separate from ingest) | 40.22 s |
| Native cold ingestion, including reconciliation and four independent publication checks | 562.13 s (8,894.69 logical rows/s) |
| Native ingest peak child RSS | 2,616,744 KiB (2.50 GiB) |
| Approved DuckDB snapshot | 131,608,576 bytes (125.5 MiB) |
| Additional independent post-ingest membership check | 28.57 s |
| Native server startup | 6.69 s |

All source accounting, known rejection and duplicate reasons, normalization/redaction, exact memberships, approval marker and native API receipts passed. The generated source and approved snapshot bytes remained unchanged during the verification and research queries. Both the unsupported-criterion and zero-result queries returned a uniform count-free withheld envelope, without a receipt.

The native loopback API measured three sequential receipt-bearing requests per fixed protocol (12 total), after server readiness:

| Generated protocol | Median | Maximum |
|---|---:|---:|
| Official | 688.78 ms | 792.70 ms |
| Diagnosis only | 33.07 ms | 66.56 ms |
| Metformin only | 148.12 ms | 260.48 ms |
| HbA1c above 5.7 any date | 454.62 ms | 477.84 ms |

## Reproduce locally on Linux

Run from the repository root on an adequate Linux machine (the runner reads `/proc` and `resource`, so this optional benchmark is Linux-specific; TRACE's actual application has separately passed Windows CI). Install `uv` as in the README. Use a new owner-private location outside any Git checkout with several GiB free, enough RAM, and no competing large workload. The runner uses the locked environment, creates its own generated CSVs, refuses existing destination directories, uses the native `trace` entry point, and stops the ingest at resource/time safety limits. Do not point it at the organizer dataset, existing state, or a shared directory. The generated data is not committed.

```bash
BENCH_PARENT=$(mktemp -d "$HOME/trace-scale.XXXXXX")
uv run --locked python scripts/scale_stress.py --root "$BENCH_PARENT/run" --patients 10000
```

For a fast smoke test, use `--patients 100` (50,000 generated rows); the exact runner's preliminary 50k native proof passed before the 5M test. If input and owner-private state need separate storage, use `--state-root <new-private-directory-outside-Git>`. The default 40-minute limit can be configured via `--timeout-seconds`; the runner also checks available disk and memory. Generated artifacts and private key stay in the new private directories. Only `result.json` is suitable for sharing as the documented generated-only aggregate artifact. Do not publish generated CSVs, snapshot, linkage key or logs.

The tested script is [scripts/scale_stress.py](../../scripts/scale_stress.py), SHA-256 `0b499e3a4c7784b36a3481d56e1d5c2d721dacf991a1e7911c4a745865e66fee`. The observed aggregate [JSON](scale_stress_t020.json) SHA-256 is `1211daeef3586c0bbc3615e9771b9ace0ac0ce5ee2e3899370dc8611f3df8e39`. Exact script bytes and result are retained rather than generating a new favorable measurement.

## Environment and limits

One Debian 13 Linux x86-64 cloud run (kernel 6.18.64; AMD EPYC 7763 virtual host, 9 logical CPUs available, 9.73 GiB total memory; Python 3.12.16, DuckDB 2.0.1). Generated source on a real disk, private state/temp on a local tmpfs. No concurrent query-load measurement, high-cardinality vocabulary, repeated scale runs, or production hardware guarantee. The timings do not establish linear scalability or a performance improvement.

For comparison of scope only, the **different organizer workload** had 1,891,032 logical rows and the exact T020 native ingest measured 290.75 s / ~1.16 GiB peak RSS, with the independently verified official result of 66. Keep these two workloads distinct; neither timing is an acceptance constant and their ratio is not a controlled speed benchmark. See [official T020 release evidence](../RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate). No new clinical logic or runtime dependency was added to perform the test.
