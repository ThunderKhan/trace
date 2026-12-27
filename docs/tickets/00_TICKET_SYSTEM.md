# TRACE Ticket System

Status: approved framework and backlog. Research and architecture decision recorded in ../10_ARCHITECTURE_DECISION.md; ticket links in ../11_IMPLEMENTATION_PLAN.md. No implementation yet.

This process is adapted from the user's Manware video reference (research → implementation → independent testing) and the project's [engineering guidelines](../../ENGINEERING.md). Use local Markdown tickets in this directory. Do not automatically create GitHub issues.

## 1. Vertical slices, not horizontal batches

A backend ticket owns one narrow observable capability end-to-end through its necessary data access, domain logic, API/CLI boundary and tests. It is not a task to write every schema, every controller, or every repository method first. Keep frontend tickets separate from backend implementation, but make each frontend ticket a complete user interaction against the agreed API contract. A ticket can be demonstrated or tested independently; prefer few meaningful tickets over dozens of tiny edits. Use a fresh agent/context for each ticket.

## 2. Independence is mandatory

**Default: no ticket depends on the completion of another implementation ticket in its parallel wave.** Every ticket must be startable, implementable and verifiable independently once shared contracts are established.

Before creating a parallel wave:
- Agree on minimal data shapes, public contracts, error semantics, test fixtures, privacy boundaries, module ownership and common tooling.
- Establish a small shared foundation only where objectively necessary. Do not confuse a shared contract with a dependency on another agent's implementation.
- Assign disjoint file/module ownership. Shared files, registries, dependency manifests, migration ordering and integration edits have one designated owner. Two worktrees can still conflict if both modify the same files.
- Provide independent, hand-labeled fixtures or contract test doubles where a neighboring component is unfinished. Final verification must use real components together; passing stubs alone is not completion.
- If a genuine blocker exists, record it, why it is unavoidable, and its exit criterion. Restructure slices or use contract seams to remove unnecessary blockers. Never fabricate independence, split tickets horizontally, or make one agent wait merely for another's code.
- Separate the final integration/ship gate from implementation tickets. Integration naturally requires the completed artifacts; it does not make parallel implementation sequential.

## 3. Ticket lifecycle

Use one file per ticket, named `T001_SHORT_TITLE.md` (incrementing stable ID; no renumbering existing tickets). Use [01_TEMPLATE.md](01_TEMPLATE.md). The ticket is a behavioral contract, not a prewritten implementation. Reference exact spec sections, state ownership, acceptance criteria, and independent verification steps. Include no fabricated results.

Statuses: DRAFT → READY → IN_PROGRESS → IN_REVIEW → DONE; BLOCKED when a genuine constraint prevents work; CANCELLED if scope is removed. Research/approval must settle scope and contracts before READY. A ticket entering review includes commit, commands, test output and limitations. DONE means acceptance criteria verified and integration status recorded, not merely generated code. Reopen on regression or changed requirements. No self-approval substitutes for fresh verification.

## 4. Agent workflow

1. Read [STATE.md](../../STATE.md), [AGENTS.md](../../AGENTS.md), [ENGINEERING.md](../../ENGINEERING.md), the assigned ticket and its referenced specs. Confirm branch, scope, contracts and own acceptance criteria. Never start unassigned or blocked work.
2. Research unresolved details against primary docs, actual input and existing code. Record assumptions and decisions. Use applicable imported skills selectively; do not load the entire catalog.
3. Implement the smallest complete vertical slice in its own branch/worktree. Keep changes within owned paths. If a shared contract must change, request coordination, document the change and notify affected owners.
4. Add behavior-level tests, including negative/boundary cases. Run the actual slice on deterministic fixtures, record precise evidence and check the diff for leakage, correctness, complexity and regressions.
5. Send the branch/diff to a fresh independent reviewer to check acceptance, design principles, regression tests and actual behavior. Reviewer reports PASS / FAIL / INCONCLUSIVE with evidence. Fix root causes and rerun checks; do not hide failures or weaken tests.
6. Integrate verified changes through the designated owner (small, focused commits and explicit review), verify the combined system and update the state ledger. Do not merge/deploy without the user's approval.

## 5. Git worktrees and parallel ownership

Example only, run after T000 and approval using the agreed baseline:

```sh
git worktree add -b ticket/T001 ../trace-T001 main
git worktree add -b ticket/T002 ../trace-T002 main
git worktree list
```

Each checkout is another local directory of the same repo, with its own working tree and branch. Use the agreed integration baseline (not necessarily main if the user directs otherwise); do not share one writable checkout. Do not force-push, remove a worktree with uncommitted changes, delete branches, or make unrelated changes. Only the designated integration owner updates shared status, manifests or integration paths. Individual ticket evidence goes in that ticket or its review; one owner reconciles STATE.md to avoid status-file conflicts.

## 6. Evidence and handoffs

A handoff includes scope, owner, actual branch/commit, changed files, verification commands/results, pending review, and any blocker/decision. Scope boundaries and the assigned acceptance criteria matter more than verbose progress narratives. Keep the ledger current with evidence, not guesses. Final end-to-end verification on the supplied synthetic dataset must follow the project verification plan and privacy policy. Do not submit data or secrets. Execute only approved, assigned tickets after prerequisites are verified; no implementation without owner direction.
