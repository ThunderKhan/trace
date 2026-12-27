# T004 — Normalize laboratory observations and exact units

| Field | Value |
| --- | --- |
| ID | T004 |
| Type | Backend vertical slice |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Laboratory worker (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t004 (proposed) |
| Parallel wave | Independent implementation |
| Blocked by | T000 only |
| Spec references | PR-02/04/05; ADR units and precision; official PDF |

## Goal

Provide accepted lab events that are comparable by code, numeric value, written day and canonical unit without guessing.

## Scope and explicit non-goals

Dedup full-field raw tuple under contract, then normalize written day/value/type and patient map. Distinguish numeric and categorical observations; valid text blank unit can remain; invalid/unknown numeric unit rejected or quarantine. Verify decimal precision/scale before cast; no float. HbA1c code 4548-4 percent exact. Globulin 10834-0 canonical g/L; g/dL ×10 exact. For 33914-3 don't relabel unindexed mL/min to area-indexed; for 6768-6, 1742-6, 1920-8 don't treat [iU]/L as U/L without evidence. Fixed documented capabilities; other observed labels normalized only when supported. No automatic clinical plausibility correction.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/observations.py, mappings/lab_units.*; tests/test_observations.py.

Use fixture parsed rows, fake known-patient map and validated types from T000. Output lab event tuple and safe rule hits/capability metadata; T005 uses agreed schema. No SQL/query/UI edits.

## Acceptance criteria

- [ ] Correct unit conversions preserve exact values, same unit per supported numeric code; incompatible/unknown units safely quarantined; source-row count affected documented.
- [ ] Exact 5.7/5.7001 and overprecision/nonfinite values handled without rounding; date conversion respects written calendar day.
- [ ] Distinct same-day observations retained; exact duplicates removed per contract. Wrong patient/date/value rejected. Categorical observation with blank unit not blanket rejected.
- [ ] Target-linked unsupported lab evidence gates supported numerical comparisons when needed, consistently independent of selected cohort. No raw records released.

## Verification plan

Run parameterized lab normalization fixtures for observed five conflicts, equivalent g/L↔g/dL, same-day offset, nontarget unsupported and malformed record. Check decimal equality and reason accounting.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
