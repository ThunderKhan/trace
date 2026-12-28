# TRACE — Transparent Research Analytics and Cohort Evaluation

## Documentation index

| Document | Purpose |
|---|---|
| [01_INDEX.md](01_INDEX.md) | Navigation and specification order |
| [GETTING_STARTED.md](GETTING_STARTED.md) | Complete local setup, operator audit, API and measured evidence |
| [02_PRD.md](02_PRD.md) | Product requirements, users, judging priorities, acceptance |
| [03_MVP.md](03_MVP.md) | Scope, dependency-ordered stages, release gates |
| [04_TRD.md](04_TRD.md) | Technical architecture, data, clinical rules, API |
| [05_UI_UX.md](05_UI_UX.md) | Research workbench, visual design, interactions and states |
| [06_VERIFICATION.md](06_VERIFICATION.md) | Test fixtures, independent verification, privacy and evidence |
| [07_SUBMISSION.md](07_SUBMISSION.md) | Hackathon deliverables, deadline and final checklist |
| [08_AI_LOG.md](08_AI_LOG.md) | AI usage, engineering decisions and attribution |
| [09_CI.md](09_CI.md) | Build checks, Lighthouse action and release gates |
| [10_ARCHITECTURE_DECISION.md](10_ARCHITECTURE_DECISION.md) | Approved research review, votes, dissent and contract decisions |
| [11_IMPLEMENTATION_PLAN.md](11_IMPLEMENTATION_PLAN.md) | Original ten tickets, parallel ownership and integration path |
| [12_VERIFICATION_ENHANCEMENT.md](12_VERIFICATION_ENHANCEMENT.md) | Approved verification, receipts and corruption-demo extension |
| [contract.md](contract.md) | Executable pipeline, privacy, query and reporting contracts |
| [PROPOSAL.md](PROPOSAL.md) / [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md) | One-page proposal and short recording plan |
| [RELEASE_EVIDENCE.md](RELEASE_EVIDENCE.md) | Measured historical baseline and verified T014 rules-v2 proof |

## Ticket framework

- [00_TICKET_SYSTEM.md](tickets/00_TICKET_SYSTEM.md) — vertical slicing, independence, workflow and ownership.
- [01_TEMPLATE.md](tickets/01_TEMPLATE.md) — structured ticket template.
- [Implementation backlog](11_IMPLEMENTATION_PLAN.md#ticket-ledger) — approved T000–T009, one file per ticket.
- Extension tickets: [T010 query verification](tickets/T010_QUERY_VERIFICATION.md), [T011 receipt](tickets/T011_RESEARCH_RECEIPT.md), [T012 demo](tickets/T012_CORRUPTION_DEMO.md).
- Post-release corrections and submission gate: [T014 requirements audit](tickets/T014_AUDIT_FOLLOWUP.md), [T015 research brief redesign](tickets/T015_RESEARCH_BRIEF.md), [T016 one-command native startup](tickets/T016_NATIVE_STARTUP.md), [T017 researcher dashboard](tickets/T017_RESEARCH_DASHBOARD.md), [T019 research Library and Data](tickets/T019_RESEARCH_LIBRARY_DATA.md), [T020 four-protocol raw gate](tickets/T020_RAW_PROTOCOL_VERIFICATION.md).

## Root guidance

- [STATE.md](../STATE.md) — current phase, ticket ledger and agent handoffs. Read first.
- [AGENTS.md](../AGENTS.md) — entry point for coding agents and contributors.
- [ENGINEERING.md](../ENGINEERING.md) — engineering principles, invariants, verification and playbooks.
- [.agents/skills](../.agents/skills) — imported portable agent skills; use the relevant skill only.

Architecture and scoped counts were approved and the baseline release verified; T014 rules-v2 engineering gates also passed. Historical evidence and current candidate status are separate. Final dashboard appearance remains owner-supervised. The organizer's Problem 3 PDF and event rules are authoritative. Read the PRD, MVP and TRD first, then UI/UX and verification as needed. Keep docs synchronized with actual implementation and disclose deviations. Protect dataset and secrets; never commit or publish them.
