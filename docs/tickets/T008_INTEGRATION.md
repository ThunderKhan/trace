# T008 — Compose the real CLI and prove the integrated pipeline

| Field | Value |
| --- | --- |
| ID | T008 |
| Type | Integration |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Root integration owner (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t008 (proposed) |
| Parallel wave | Integration |
| Blocked by | T001–T007 independent slices reviewed |
| Spec references | MVP; ADR frozen contracts; verification plan; all prior tickets |

## Goal

Run the full configurable pipeline in one actual command; publish only a complete verified private snapshot; demonstrate research question and bad inputs through functioning API and plain frontend. Final dashboard appearance deferred for owner-supervised design.

## Scope and explicit non-goals

Wire narrow domain modules into one transaction and snapshot, in actual order reader→patient map→diagnosis/meds/obs→reconciliation→independent preset verification→publish. CLI `trace ingest --data-dir <folder> --state-dir <private>`, `trace serve --state-dir <private>` use same functions (optional run composition only if safe). Fail nonzero on fatal ingest or verification mismatch, never silently present stale snapshot as newly successful. No live rebuild while read-only serving. Keep metadata/audit/version in same atomically approved DB; raw stage separate; key separate. Integrator owns shared changes only with review.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/compose.py, cli.py, __main__.py; tests/integration/*; integration-only glue.

Integration legitimately depends on completed slices, not parallel code development. One composer connects interfaces. Preserve scope caveat and target capability. Use actual supplied data locally; independently recompute reported reconnaissance 66 only as benchmark context, not acceptance constant.

## Acceptance criteria

- [ ] One command runs on supplied and second compatible folders; actual row input=accepted+rejected+duplicates, every rejected/removed row safe reason; source data unchanged.
- [ ] Verified private membership SQL/reference agrees within declared scope; hand-labeled fixture actual CLI→API reproduces expected counts and mutation disagreement; no 66 hardcode.
- [ ] At least three deliberate bad-input cases demonstrated. Whole-run failure leaves previous approved snapshot unchanged; no stale publish; locked file, missing key and alternate folder behavior tested.
- [ ] API actual responses 0/1/9 withheld identical, 10/11 eligible, target-linked ambiguity and all unsupported states withheld; no raw, pseudo-ID or small-count leaks in output/audit/log/browser. Read-only quality and Verify bound to actual snapshot.
- [ ] Real functional browser interface loads actual API, query preset and alternate questions, stale/error states. Record measured full ingest runtime/RSS, limits and exact commit honestly.

## Verification plan

Run full pytest and clean CLI, hand-labeled second folder, reorder/duplicate and failure probes, actual local supplied data, private membership and privacy canaries, browser/API. Review integrated diff independently; do not publish artifacts containing source rows.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
