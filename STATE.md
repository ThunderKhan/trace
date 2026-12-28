# TRACE — Development State

**Current phase: verified functional release and T014 audit correction.** T000–T012 are merged; T014 audit corrections are merged after exact engineering verification. T013 remains a separate rejected visual checkpoint; T015 research-brief candidate is implemented on [draft PR #22](https://github.com/ThunderKhan/trace/pull/22); prior exact visual candidate passed all gates, and the owner-requested result motion follow-up needs fresh exact-candidate evidence and visual approval. Submission not yet made. Read this first.

- Documentation, ENGINEERING.md, AGENTS.md, 213 licensed skills and T000 executable contracts are merged into `main`.
- [Index](docs/01_INDEX.md), [approved architecture](docs/10_ARCHITECTURE_DECISION.md), [plan](docs/11_IMPLEMENTATION_PLAN.md), [ticket system](docs/tickets/00_TICKET_SYSTEM.md).
- Six reviewers completed research and debate; architecture approved 6–0, accepted-record scope approved 5–1 with dissent preserved. Owner approved this scope. No external vocabulary mapping imported; organizer clarification pending. The final installed build independently verified 66 qualifying patients; this is measured for the supplied input, never a hardcoded expected answer. Dashboard visual candidate [PR #17](https://github.com/ThunderKhan/trace/pull/17) is retained as a prior visual checkpoint; the functional web shell is complete.
- Owner authorized all implementation tickets, separate branches, independent testing and integration; added T010–T012. Final installed full-data proof reconciled 1,891,032 records, released 66 patients with raw-source Verify and accepted-snapshot query agreement; real browser receipt/download and eight generated corruption cases passed. Exact hosted Linux and Windows CI passed. Lighthouse deferred by owner; no public deployment or submission.

| ID | Capability | Status | Owner | Worktree | Verification | Integration |
| --- | --- | --- | --- | --- | --- | --- |
| T000 | Contract foundation | DONE | Foundation | ticket/t000 | 23 passed; independent review approved | [PR #2](https://github.com/ThunderKhan/trace/pull/2) merged |
| T001 | Intake / snapshot | DONE | Intake | ticket/t001 | 45 passed, 22 independent, exact decimal regression | [PR #7](https://github.com/ThunderKhan/trace/pull/7) merged |
| T002 | Identity / diagnoses | DONE | Identity | ticket/t002 | 66 passed, independently rerun | [PR #3](https://github.com/ThunderKhan/trace/pull/3) merged |
| T003 | Medication normalization | DONE | Medications | ticket/t003 | 70 passed; independently rerun, installed resource verified | [PR #8](https://github.com/ThunderKhan/trace/pull/8) merged |
| T004 | Observations / units | DONE | Observations | ticket/t004 | 63 passed, independently rerun | [PR #4](https://github.com/ThunderKhan/trace/pull/4) merged |
| T005 | Research / release API | DONE | API | ticket/t005 | 48 passed; independent review approved | [PR #6](https://github.com/ThunderKhan/trace/pull/6) merged |
| T006 | Independent Verify | DONE | Verify | ticket/t006 | 217 combined; 39 independent; conflict regression | [PR #5](https://github.com/ThunderKhan/trace/pull/5) merged |
| T007 | Functional frontend shell, visuals deferred | DONE | Frontend | ticket/t007 | 8 Chromium + independent focus/race tests | [PR #9](https://github.com/ThunderKhan/trace/pull/9) merged |
| T008 | Integration / full dataset proof | DONE | Integration | ticket/t008 | 253 Linux; 250 Windows / 3 skipped; full data and browser | [PR #10](https://github.com/ThunderKhan/trace/pull/10) merged |
| T009 | Packaging / submission evidence | DONE (historical engineering release) | Release | ticket/t009 | 322 Linux / 319 native Windows baseline tests; hosted checks, full-data, installed wheel/browser and privacy audit | [PR #16](https://github.com/ThunderKhan/trace/pull/16) merged |
| T010 | Verify every supported query | DONE | Verify | ticket/t010 | 269 full, 41 independent, 243 adversarial query checks | [PR #12](https://github.com/ThunderKhan/trace/pull/12) merged |
| T011 | Privacy-safe research receipt + functional download | DONE | Receipt / Frontend | ticket/t011, ticket/t011-frontend | 88 independent backend tests; 11 Chromium + real CLI/API/browser receipts | [PR #15](https://github.com/ThunderKhan/trace/pull/15), [PR #14](https://github.com/ThunderKhan/trace/pull/14) merged |
| T012 | Derived corruption demo | DONE | Demo | ticket/t012 | Eight real PASS outcomes; six focused tests, root independent review | [PR #13](https://github.com/ThunderKhan/trace/pull/13) merged |
| T013 | Visual dashboard | SUPERSEDED (unmerged) | Frontend | ticket/t013-dashboard | Prior separate candidate; owner rejected crowded direction | [PR #17](https://github.com/ThunderKhan/trace/pull/17) draft |
| T014 | Organizer-brief audit corrections | DONE | Integration | fix/audit-readiness | trace-v2; 352/349 Linux/Windows, real browser, 11 Chromium, 8 demo checks, reverified 66 | [PR #21](https://github.com/ThunderKhan/trace/pull/21) merged |
| T015 | Research brief / structured editor / verification | IN_REVIEW | Frontend | ticket/t015-research-brief | Prior exact visual candidate verified; motion follow-up requires fresh gate and owner approval | [PR #22](https://github.com/ThunderKhan/trace/pull/22) draft |

After T000’s approved, independently tested contract, T001–T007 can start simultaneously in isolated worktrees without dependencies on another implementation ticket. No shared file edits except designated owner. Actual integration/release naturally have prerequisites. Final visual refinements occur only with user direction, without holding backend work.

Next: complete T015 independent review and hosted gates, obtain owner visual approval, freeze the final candidate, record and review the real demo and submit via private tracker. Version `trace-v2` requires fresh ingestion; do not serve/report stale `trace-v1` state. One-page proposal, demo runbook, AI log and [actual T014 release evidence](docs/RELEASE_EVIDENCE.md#t014-rules-v2-audit-and-fresh-release-proof) document the engineering gates. No deployment/submission performed. Deadline Dec 28, 7 PM IST, suggested freeze 3 PM IST.
