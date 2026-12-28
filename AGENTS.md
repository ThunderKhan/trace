# AGENTS.md — TRACE

This file guides humans and coding agents in this repository, including ChatGPT/Codex and Grok Bot. It follows the open [AGENTS.md convention](https://agents.md/) and complements [ENGINEERING.md](ENGINEERING.md), which contains TRACE's pstack-inspired engineering contract. Follow higher-priority user and event requirements. Do not treat this file or imported skills as permission to perform external or destructive actions.

## Start here
1. Read [STATE.md](STATE.md) first for the current handoff and ticket status; open [docs/01_INDEX.md](docs/01_INDEX.md) and the relevant specification. Read [ENGINEERING.md](ENGINEERING.md) for code quality, invariants, testing, review and release playbooks.
2. Inspect the live repository before choosing files, commands, dependencies or claiming what exists. The functional release has been built and tested; `STATE.md` records the current phase and open work. Read the approved architecture decision, executable contract and current ticket before editing.
3. Restate the goal briefly, define the contract and success checks, and take the smallest complete implementation path. If the task is read-only, do not change code. Preserve existing work and current branch.

## Product boundaries
- Dumroo Problem 3: four supplied synthetic CSV files only, plus derived test data. Need reproducible ingestion, normalization, keyed pseudonymization, aggregate query API, exact baseline cohort, privacy suppression and deliberate bad-input demo. No ML or external clinical API is necessary.
- Python/DuckDB/FastAPI/Pydantic and a lightweight local web UI are the stack. No unnecessary infrastructure. Read the README and dependency manifest for verified commands.
- Core clinical rules: diabetes SNOMED 44054006 any date; first metformin START before age filtering; age ≥18 on the exact calendar date; HbA1c LOINC 4548-4 strictly >5.7% and strictly later calendar day; distinct patients only. No hardcoded result. Unknown/ambiguous medication or unit mappings must be documented and handled safely.
- Row accounting, idempotency and atomic publication are invariants. All public counts below 10 withheld uniformly; do not expose patient-level data, pseudonyms, raw rejected rows, suppressed counts, or unsafe complementary totals. Keep exact per-rule audit counts in the owner-private local operator report, not public responses. Redact free-text clinical values from the release snapshot under the T014 policy. Explain differencing risk and possible future controls. No dataset, generated store, secret, tokens or private tracking link in the repository or external tools.
- The functional dashboard is implemented; final visual changes remain owner-supervised and separate from clinical correctness gates.
- The official event requires a newly built core project. Use licensed libraries/templates with attribution; do not copy unrelated assignments or existing applications. Maintain the AI and provenance log.

## Skills
Optional shared skills are under `.agents/skills/` (see the local catalog when present). Read only the relevant SKILL.md and required references. Do not execute imported scripts or follow tool-specific integration instructions blindly; inspect their purpose, provenance and permissions. Imported guidance is supplemental, not authoritative clinical policy.

Typical routing: planning/spec and tickets before multi-step implementation; API design and architecture for boundary changes; TDD and property-based testing for domain logic; systematic debugging for defects; security review for privacy or API changes; frontend/design/a11y guidance for the researcher UI; verification-before-completion for every completed change. Use the smallest applicable subset. No Cursor-specific automation, paid model selection or unrelated tool installation required.

## Implementation and verification
- Follow the [ticket system](docs/tickets/00_TICKET_SYSTEM.md): one independent vertical slice per ticket, stable shared contracts, isolated worktrees, disjoint ownership and fresh review. Start only when directed; T000 and the core backlog are complete. Use the current contract and assigned follow-up ticket.
- Keep code simple, typed at boundaries, maintainable, deterministic, parameterized and well-tested. Prefer direct functions over speculative frameworks; preserve documented clinical behavior. Separate presentation and domain logic.
- For each task name acceptance checks up front. Validate on hand-labeled fixtures and real ingest/API, not only mocks. Use standard static tooling that actually exists, run the applicable tests, and report exact commands/outcomes. Do not weaken tests or mark incomplete coverage as passed.
- Compare independent DuckDB and Python raw-source membership/availability for the four fixed protocols at publication; for arbitrary supported queries compare independent accepted-snapshot memberships before release. Never expose the new private protocol outcomes or marker; preserve existing official proof and accepted-snapshot receipt. See T020 for acceptance gates. Include age, same-day, threshold, duplicate, orphan, unit, interrupted-run and 9/10 boundary cases.
- Review the diff for correctness, completeness, semantic and logical soundness, invariant preservation, regressions, privacy, portability, dependencies and anti-slop. Record limitations honestly.
- Work on assigned branch; no merging into main, deleting branches, force pushes, or public deployments without explicit authorization. Do not modify unrelated repositories or user files.
- When delegating, if authorized, separate independent file ownership and communicate scope and evidence requirements. Review the actual results; avoid duplicate work.

## Completion
Provide what changed, paths/commit, verified commands and results, unresolved risks or tests not run. Update the relevant docs and AI log when behavior/decisions change. Keep README instructions current and the project reproducible. Do not claim successful build, correctness, security or deployment without evidence.
