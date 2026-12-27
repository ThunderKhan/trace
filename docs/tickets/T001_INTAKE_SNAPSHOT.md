# T001 — Account for source rows and atomically publish a private snapshot

| Field | Value |
| --- | --- |
| ID | T001 |
| Type | Backend vertical slice |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Ingest/publish worker (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t001 (proposed) |
| Parallel wave | Independent implementation |
| Blocked by | T000 only |
| Spec references | PR-01/02/03; ADR ingestion, TRD; verification plan |

## Goal

Read a compatible four-file source folder precisely and publish a candidate only when its typed outputs and ledger reconcile. Invalid records are accountable without exposing raw values.

## Scope and explicit non-goals

Strict UTF-8 CSV with newline='' and logical ordinal, explicit headers/width, reorder by name, duplicate full parsed tuple before normalization; recoverable width rejection; abort on ambiguous quoting/encoding/missing input. Provide bounded sanitized appender and one-writer candidate transaction + checkpoint/close/reopen validation. Snapshot and safe metadata/ledger together, no raw staging persisted in published file. Use source fingerprint pre/post if input can change. Same-filesystem replace, no overwrite with active serve. Failed run preserves last approved state and returns failure.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/intake.py, snapshot.py; tests/test_intake.py, test_snapshot.py.

Own reader and writer utilities, not domain rules or CLI orchestration. Use T000 typed dummy outputs and fixture inputs; no T002–T007 dependency. Root composes in T008. Raw tuple dict simplest; measure actual RSS, exact separate transient staging only if needed; no hash-only dedup.

## Acceptance criteria

- [ ] Header reordered accepted; missing/ambiguous headers fail. Quoted comma/newline count one logical record; blank/width-invalid disposition deterministic; fatal framing fails snapshot.
- [ ] Exact repeated invalid row gives one canonical disposition and separate duplicates; same-day distinct rows not collapsed; counts reconcile per file and ledger contains safe ordinal/reason only.
- [ ] 8–32K validated batch appender or measured equivalent; no row-by-row bulk insert, no float rounding or raw staging in candidate DB.
- [ ] Injected flush/constraint/reconciliation failure cannot replace prior approved snapshot; no false success. Closed read-only reopen confirms metadata and normalized tables; Windows locked-file failure handled.
- [ ] Rerun same input logically equivalent; input unchanged before/after; report actual time and memory with clear scope.

## Verification plan

Use fixture reader, dummy normalized batches and injected failure/held lock. Compare row ordinals and accounting, actual file publication plus re-open. Run private canary scans (DB schema/audit/logs) and inspect actual memory before full run.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
