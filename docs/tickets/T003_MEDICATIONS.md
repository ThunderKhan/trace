# T003 — Normalize recorded medication ingredients and exposure evidence

| Field | Value |
| --- | --- |
| ID | T003 |
| Type | Backend vertical slice |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Medication worker (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t003 (proposed) |
| Parallel wave | Independent implementation |
| Blocked by | T000 only |
| Spec references | PR-02/04/05; ADR terminology decision and dissent; original PDF |

## Goal

Produce defensible generic ingredient/exposure records from source descriptions and product codes, with explicit limitations, and prevent false first-use reasoning.

## Scope and explicit non-goals

Use data-derived reviewed generic rules, explicit product-code + description consistency, case/strength/form normalization under unambiguous grammar, handle combinations without splitting dosage slashes and without duplicating exposure. No imported external vocabulary dataset or live lookup absent organizer permission. Preserve product code/start, ingredient bridge and safe evidence status. 1,431 ambiguous records measured by descriptions only; overlap conflict may exist; count actual dispositions. Quarantine confirmed 833036 discrepancy rather than guess. Valid START preserved if optional STOP reversed (clear STOP, report rule hit); malformed required START rejected. Target capability gate for credible target-linked conflicting/unresolved earlier exposure, static snapshot-wide, not cohort-specific. Fully opaque classes quarantined under accepted-source scope caveat.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/medications.py, mappings/medications.* (source-derived rules only); tests/test_medications.py.

Use injected parsed medication rows and patient map from T000, not other workers' implementation. Query workers consume the frozen normalized exposure/ingredient/capability contract. Organizer clarification can improve mapping; no runtime network. Do not hardcode metformin product or 66; exact source-specific conflict review documented and tested.

## Acceptance criteria

- [ ] Explicit generic names, case variants, forms and supported combinations resolve reproducibly into generic ingredient association and one exposure, including alternate code with explicit name.
- [ ] Unknown, brand-only, contradictory or ambiguous products never guessed; report private safe coverage by disposition; no claim 99.61% patient or clinical accuracy.
- [ ] Malformation and optional STOP correction have explicit policy; earlier valid start retained; target-linked ambiguous earlier exposure gates affected ingredient globally.
- [ ] Known unrelated conflict does not block metformin; credible target ambiguity does, independent of selected diagnosis/age/lab filters. Under L fully opaque names excluded with fixed caveat, not proven non-target.
- [ ] No source PII or third-party terminology tables uploaded; documented evidence tiers and organizer constraint. Evidence and coverage recalculated from input.

## Verification plan

Use explicit generic/brand/compound case fixtures, targeted conflict, reversed STOP, eligible adult refill with preadult earlier target, unrelated unknown, truly opaque class. Compare coverage and shape, not hardcoded original count.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
