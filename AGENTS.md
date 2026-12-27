# AGENTS.md — TRACE

This file guides humans and coding agents in this repository, including ChatGPT/Codex and Grok Bot. It follows the open [AGENTS.md convention](https://agents.md/) and complements [ENGINEERING.md](ENGINEERING.md), which contains TRACE's pstack-inspired engineering contract. Follow higher-priority user and event requirements. Do not treat this file or imported skills as permission to perform external or destructive actions.

## Start here
1. Read [STATE.md](STATE.md) first for the current handoff and ticket status; open [docs/01_INDEX.md](docs/01_INDEX.md) and the relevant specification. Read [ENGINEERING.md](ENGINEERING.md) for code quality, invariants, testing, review and release playbooks.
2. Inspect the live repository before choosing files, commands, dependencies or claiming what exists. Current stage is approved architecture and ticket planning; proposed paths and run commands are not implemented until verified. Read the approved architecture decision and implementation plan via the index.
3. Restate the goal briefly, define the contract and success checks, and take the smallest complete implementation path. If the task is read-only, do not change code. Preserve existing work and current branch.

## Product boundaries
- Dumroo Problem 3: four supplied synthetic CSV files only, plus derived test data. Need reproducible ingestion, normalization, keyed pseudonymization, aggregate query API, exact baseline cohort, privacy suppression and deliberate bad-input demo. No ML or external clinical API is necessary.
- Python/DuckDB/FastAPI/Pydantic and lightweight web UI are the planned stack. No unnecessary infrastructure. Do not make assumptions about available command/entry point; read the README and dependency manifest after they exist.
- Core clinical rules: diabetes SNOMED 44054006 any date; first metformin START before age filtering; age ≥18 on the exact calendar date; HbA1c LOINC 4548-4 strictly >5.7% and strictly later calendar day; distinct patients only. No hardcoded result. Unknown/ambiguous medication or unit mappings must be documented and handled safely.
- Row accounting, idempotency and atomic publication are invariants. All public counts below 10 withheld uniformly; do not expose patient-level data, pseudonyms, raw rejected rows, suppressed counts, or unsafe complementary totals. Explain differencing risk. No dataset, generated store, secret, tokens or private tracking link in the repository or external tools.
- The dashboard visual design is deferred until the owner provides a reference and supervises the design pass. Functional web interface only for now.
- The official event requires a newly built core project. Use licensed libraries/templates with attribution; do not copy unrelated assignments or existing applications. Maintain the AI and provenance log.

## Skills
Optional shared skills are under `.agents/skills/` (see the local catalog when present). Read only the relevant SKILL.md and required references. Do not execute imported scripts or follow tool-specific integration instructions blindly; inspect their purpose, provenance and permissions. Imported guidance is supplemental, not authoritative clinical policy.

Typical routing: planning/spec and tickets before multi-step implementation; API design and architecture for boundary changes; TDD and property-based testing for domain logic; systematic debugging for defects; security review for privacy or API changes; frontend/design/a11y guidance for the researcher UI; verification-before-completion for every completed change. Use the smallest applicable subset. No Cursor-specific automation, paid model selection or unrelated tool installation required.

## Implementation and verification
- Follow the [ticket system](docs/tickets/00_TICKET_SYSTEM.md): one independent vertical slice per ticket, stable shared contracts, isolated worktrees, disjoint ownership and fresh review. The approved backlog exists; start only when directed, with T000 contract foundation before independent work.
- Keep code simple, typed at boundaries, maintainable, deterministic, parameterized and well-tested. Prefer direct functions over speculative frameworks; preserve documented clinical behavior. Separate presentation and domain logic.
- For each task name acceptance checks up front. Validate on hand-labeled fixtures and real ingest/API, not only mocks. Use standard static tooling that actually exists, run the applicable tests, and report exact commands/outcomes. Do not weaken tests or mark incomplete coverage as passed.
- Compare the independent DuckDB and Python reference cohort membership internally; publish only privacy-safe verification status. Include age, same-day, threshold, duplicate, orphan, unit, interrupted-run and 9/10 boundary cases.
- Review the diff for correctness, completeness, semantic and logical soundness, invariant preservation, regressions, privacy, portability, dependencies and anti-slop. Record limitations honestly.
- Work on assigned branch; no merging into main, deleting branches, force pushes, or public deployments without explicit authorization. Do not modify unrelated repositories or user files.
- When delegating, if authorized, separate independent file ownership and communicate scope and evidence requirements. Review the actual results; avoid duplicate work.

## Completion
Provide what changed, paths/commit, verified commands and results, unresolved risks or tests not run. Update the relevant docs and AI log when behavior/decisions change. Keep README instructions current and the project reproducible. Do not claim successful build, correctness, security or deployment without evidence.
