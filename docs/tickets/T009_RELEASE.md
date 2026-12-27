# T009 — Package, verify and prepare honest submission evidence

| Field | Value |
| --- | --- |
| ID | T009 |
| Type | Release integration |
| Status | BLOCKED |
| Priority | P0 |
| Proposed owner | Release owner / project owner (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t009 (proposed) |
| Parallel wave | Release |
| Blocked by | T008 complete with real result and verification evidence |
| Spec references | PR-08/09; submission checklist; CI spec; organizer deadline |

## Goal

Produce a reproducible public code submission and demo that a fresh judge can run on any compatible folder with the prescribed privacy safeguards.

## Scope and explicit non-goals

Package tested native CLI/installed static assets, clean dependency lock/pinned fallback, documented setup, one pipeline command and local serve command. Test from outside repo/path with spaces and offline once deps available. CI on derived non-sensitive tests only; no dataset/key/db/secret upload. Add Lighthouse only now against real local UI/derived fixture and sanitized reports; optional Docker only if native verified and time. Final one-page proposal, actual AI log/errors/corrections, short demo of actual required result + three bad inputs and Verify, resume kept private. No deployment or public sharing of raw records.

## Independence and ownership

Owned paths (proposed layout frozen by T000): pyproject/lock adjustments coordinated; README.md; .github/workflows as appropriate; docs/08_AI_LOG.md, docs/07_SUBMISSION.md; evidence and proposal, tests/release/*.

Release depends on real integration; no earlier workers own shared packaging. Use actual command/results, not placeholders. Submission only with owner approval and before deadline.

## Acceptance criteria

- [ ] Clean installation, actual one-command configurable pipeline, documented serve route, real smoke and tests on exact release candidate; reproducibility on alternate folder demonstrated.
- [ ] Git-tracked files and relevant history/CI/output scanned for dataset/key/private artifacts; only licensed materials and safe fixture files; MITRE attribution and upstream notices preserved.
- [ ] Lighthouse if implemented runs actual local page not placeholder, local derived fixture, no external report uploads; record results or honest limitation. No optional deployment needed.
- [ ] Proposal covers design/limits/omissions/AI log; demo demonstrates actual release-gated result or honest withheld limitation, bad inputs, independent verification. No invented metrics or fake 66.
- [ ] Final exact commit, link, demo and private resume ready; project owner reviews/submits using tracker before hard 7 PM IST.

## Verification plan

Clean native wheel/lock install in isolated workspace, integration checks, CI fixture and optional Lighthouse, actual functional browser demo, git scan, review checklist. Report verified commit, results and remaining limitations.

## Handoff

- Implementation commit / changed paths: Pending
- Actual commands and results: Pending
- Independent reviewer/verdict: Pending
- Remaining risks and limitations: Pending
- Integration state: Pending

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
