# T007 — Implement the functional researcher web interface (final dashboard visuals deferred)

| Field | Value |
| --- | --- |
| ID | T007 |
| Type | Frontend vertical slice |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Frontend worker (first available) (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t007 (proposed) |
| Parallel wave | Independent implementation |
| Blocked by | T000 only |
| Spec references | PR-08; UI/UX; ADR dashboard; API fixture |

## Goal

Provide the plain functional browser interface needed to test: edit preset/clinical filters, run a query, inspect allowed count or withheld response, safe data-quality and independent Verify status.

## Scope and explicit non-goals

Use local static HTML/CSS/JS served same-origin, basic accessible structure and no final visual design. The owner provides exact dashboard UI reference and supervises visual work later; design polish and final aesthetic decisions out of scope. No extra frontend server/Node, CDN, third-party telemetry, fake metrics, personal records or per-stage count charts. Editable bounded controls, fixed examples, no observed rare-code catalogue. Run explicitly; clear stale result on input or request, prevent late responses overwriting new result. Display global accepted-snapshot caveat consistently; withheld panel no number or individual reason; Verify only exact preset/snapshot status. Quality shows approved safe summary, not private audit. Accessible focus/contrast/keyboard/responsive controls; readiness/empty/error states.

## Independence and ownership

Owned paths (proposed layout frozen by T000): src/trace_clinical/static/index.html, app.js, styles.css; tests/ui/*.

Develop against T000 golden response examples and mock API only as tests; no T005 dependency to code. Don't change backend schema. Real API and browser smoke happen T008/T009; no placeholder success.

## Acceptance criteria

- [ ] Research preset, custom query form, validation, loading/error/no-data states and controlled reset work on fixture examples. Same withheld state for small/unsupported/incomplete; no stale count after changed filter.
- [ ] Released count ≥10 distinctly displayed with fixed scope caveat. Verify badge explicitly scoped, never implies all custom queries verified. Safe quality panel no raw rows or complement leaks.
- [ ] Keyboard, focus, contrast, functional responsive layout, no console errors; final visual appearance is out of scope; no external asset fetch, localStorage/query history, hidden private values or state traversal.
- [ ] Real browser run with actual API after integration; mocks cannot mark end-to-end DONE.

## Verification plan

Component/browser fixture checks success/error/withheld, race stale result and narrow screens; record actual integrated browser/API evidence later.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
