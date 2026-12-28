# TRACE — Verifiable research engine extension

Owner approved these enhancements after the working core returned 66 qualifying patients and independent raw-source membership matched exactly. Preserve that baseline: T008 is a prerequisite, T009 release follows the enhancement wave. The objective is visible, testable trust, not speculative architecture or more infrastructure.

## Two precise verification claims

- **Raw-source publication gate:** T014 independently compared the prescribed question only. T020 extends this to four fixed protocols (official preset, diabetes diagnosis only, metformin exposure only, HbA1c >5.7% any date) with the same independent raw scans. Compare each private membership set or unavailable state before thresholding; any discrepancy prevents publication. Snapshot approval requires the new private verification-scope marker. Only the existing official-preset raw proof is visible; no claim that an arbitrary custom request received raw-source evaluation. Exact T020 [release evidence](RELEASE_EVIDENCE.md#t020-four-protocol-publication-gate) passed.
- **Every supported research query:** SQL and an independently implemented Python evaluator agree on exact private membership over the same accepted, normalized immutable snapshot. This proves query-logic equivalence within the declared scope; not correctness of all source records or medical/vocabulary completeness. Both share the same accepted private source, not separate clinical truth. Never claim a predictive accuracy percentage.

Neither evaluator consumes the other's implementation. A small immutable indexing pass over accepted patients, diagnosis code membership and earliest ingredient exposures is built once on the pinned read-only snapshot. On-demand numeric observations are retrieved by a bounded code-only projection in chunks; independently recheck code, kind, canonical unit, value comparator and day on one event. Use direct calendar anniversary, independent Decimal arithmetic and explicit set membership. No persistent query histories. Exact membership compared even for small supported cohorts; release only if agreement and count ≥10. Unsupported, blocked, below-threshold or disagreement all yield the same count-free withheld envelope.

Measured read-only prototype against approved supplied snapshot: small index built in 2.59s, process RSS 152.6 MiB (baseline 86.2); hybrid per-query median/max 480.2/3038.4ms across seven supported shapes; full lab pre-index added 21.79s and RSS 411.9 MiB, median/max 38.9/3064.6ms; broad repeated scans median/max 11.03/41.80s. Exact membership agreed for all measured shapes. These are research prototype measurements in concurrent cloud, not release performance or guaranteed Windows timings. Adopt small hybrid index and measure final actual outputs.

## Privacy-safe receipt

Both POST /query (existing response) and POST /query/verified (receipt-bearing response) use the *same* single verified release operation. No unverified bypass. Only a released count ≥10 gets a receipt; withheld responses have identical shape and no receipt. Receipt v1 contains canonical validated QuerySpec, released count, fixed accepted-record scope, pinned rules version, random approved-snapshot reference, method `accepted-snapshot-query-equivalence-v1`. No source paths or hashes, patient IDs/pseudonyms/member hashes, key/metadata secrets, suppression reason, low counts, query history, or claim of signing. Repeat within the same approved snapshot/rule/query is deterministic; random reference identifies this local snapshot only. Functional web shell may display/download exact captured response, final visual dashboard design remains deferred.

## Corruption demonstration

A stand-alone local command uses generated synthetic test inputs and fresh private temporary directories only. It actually runs ingestion and verification, including invalid calendar date, orphan, unsupported unit, linked ambiguity and deliberate incorrect comparator / same-count membership swap. Display named PASS/FAIL and safe reason/status only; no raw identifiers, paths, memberships or suppressed counts. No mutation of the supplied dataset.

## Implementation order

T010 owns independent query evaluator + verified release gate (shared API lifecycle patch). T011 owns receipt schema, receipt endpoint and plain functional download; it follows T010 wire/interface review. T012 owns isolated generated corruption demo and can start in parallel with T010 from approved T008. T009 packaging/release follows all three. Final native and cloud verification, complete full-data re-run, real browser, privacy scan, honest demo/proposal/AI log. Maintain explicit acceptance checks and fresh reviewer; no unrelated deployment or final dashboard visual design.

