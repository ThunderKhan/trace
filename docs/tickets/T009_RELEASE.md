# T009 — Package, verify and prepare honest submission evidence

| Field | Value |
| --- | --- |
| ID | T009 |
| Type | Release integration |
| Status | IN_REVIEW |
| Priority | P0 |
| Proposed owner | Release owner / project owner (unassigned) |
| Reviewer | Fresh independent reviewer, unassigned |
| Branch / worktree | ticket/t009 (proposed) |
| Parallel wave | Release |
| Blocked by | T000–T008 and T010–T012 completed; exact release review and hosted CI pending |
| Spec references | PR-08/09; submission checklist; CI spec; organizer deadline |

## Goal

Produce a reproducible public code submission and demo that a fresh judge can run on any compatible folder with the prescribed privacy safeguards.

## Scope and explicit non-goals

Package tested native CLI/installed static assets, clean dependency lock/pinned fallback, documented setup, one pipeline command and local serve command. Test from outside repo/path with spaces and offline once deps available. CI on derived non-sensitive tests only; no dataset/key/db/secret upload. Add Lighthouse only now against real local UI/derived fixture and sanitized reports; optional Docker only if native verified and time. Final one-page proposal, actual AI log/errors/corrections, short demo of actual required result + three bad inputs and Verify, resume kept private. No deployment or public sharing of raw records.

## Independence and ownership

Owned paths (proposed layout frozen by T000): pyproject/lock adjustments coordinated; README.md; .github/workflows as appropriate; docs/08_AI_LOG.md, docs/07_SUBMISSION.md; evidence and proposal, tests/release/*.

Release depends on real integration; no earlier workers own shared packaging. Use actual command/results, not placeholders. Submission only with owner approval and before deadline.

## Acceptance criteria

- [x] Clean installed wheel, one-command actual pipeline, documented serve and real exact-source Linux/Windows fixture tests; alternate folder demonstrated.
- [x] Git-tracked files and relevant history scanned for dataset/key/private artifacts; zero source/pseudonym/key matches or sensitive artifact paths; MITRE and upstream notices preserved. Hosted CI uses generated fixtures only.
- [x] Lighthouse explicitly deferred (no score claimed); real native-browser verification completed. No deployment.
- [x] Proposal, AI log, actual native 8-check demo, final real result/receipt browser proof and recording runbook prepared with verified limitations. Owner records the video.
- [ ] Final exact commit, link, demo and private resume ready; project owner reviews/submits using tracker before hard 7 PM IST.

## Verification plan

Clean native wheel/lock install in isolated workspace, integration checks, CI fixture and optional Lighthouse, actual functional browser demo, git scan, review checklist. Report verified commit, results and remaining limitations.

## Handoff

- Final source baseline: 91a40ec (all implementation and enhancement tickets merged); T009 adds documentation/CI/release checks and a scoped native Windows default-owner correction to retain the owner-private ACL rule; no clinical logic or existing access grants change.
- Installed enhancement-baseline commands and results: [release evidence](../RELEASE_EVIDENCE.md), 322 Linux, 319 native Windows + 3 POSIX skips, full supplied-data count 66 and independent Verify passed, 8/8 demo, actual browser receipts.
- Independent reviewer/verdict and hosted CI: awaiting final release PR checks.
- Remaining owner steps: final supervised visual design if desired, recording/link, private resume and actual tracker submission. No deployment.
- Final limitations: accepted-source scope, differencing, no full-data Windows performance or massive alternate-input resource guarantee.

Read [the ticket system](00_TICKET_SYSTEM.md), [STATE.md](../../STATE.md), [architecture decision](../10_ARCHITECTURE_DECISION.md), and [ENGINEERING.md](../../ENGINEERING.md). Do not claim unrun proof.
