# T002 — Pseudonymize patients and establish diagnosis linkage

| Field | Value |
| --- | --- |
| ID | T002 |
| Type | Backend vertical slice |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Identity/diagnoses worker (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t002 (proposed) |
| Parallel wave | Independent implementation |
| Blocked by | T000 only |
| Spec references | PR-02/03/05; ADR private keys and dates; verification plan |

## Goal

Provide deterministic patient linkage and valid diagnosis events without exposing names, addresses or original identifiers.

## Scope and explicit non-goals

Treat source IDs as opaque exact keys; reject blank or invalid edge whitespace under contract. HMAC-SHA256 with versioned domain, random 32-byte local key, atomic first creation, separate private file and fail if established key absent/changed; detect collisions. Persist only needed pseudo-link and birth date. Drop direct PII and unnecessary IDs; retained event/encounter IDs only if needed, separately namespaced. Reject conflicting patient records and orphan dependent events; validate diagnosis dates, preserve any-date diagnosis semantics and nullable STOP. Output known patient map and typed records.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/identity.py, diagnoses.py; tests/test_identity.py, test_diagnoses.py.

Use parsed records and independent fixture keys from T000, no actual CLI/ingestion dependency. Key generation helper owned here, composer supplies key and lifecycle. No API or query-specific filters.

## Acceptance criteria

- [ ] Same exact source ID joins all four event types deterministically using configured secret; different IDs/namespace or new secret distinct; reject collision, missing established key, conflicting patient ID.
- [ ] Malformed date or unknown parent safely rejected with recorded reason; valid diagnosis retained regardless of date relative to drugs.
- [ ] No direct names/address/IDs in normalized output, audit, exceptions or logs. Pseudonymized data still private; don't claim anonymity.
- [ ] Duplicate logic shared contract applied, no implicit ID coercion (001 vs 1; case distinct).

## Verification plan

Hand-label fixture linkage, known HMAC vector, collision/missing key tests, orphan diagnosis and conflicting patient inputs. Test retained schema and PII canaries; runtime integration deferred T008.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
