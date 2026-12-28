# TRACE Engineering Guidelines

**TRACE — Transparent Research Analytics and Cohort Evaluation**

This is the engineering contract for every human or coding agent contributing to TRACE. Read it before changing code. The goal is trustworthy, reproducible clinical research counts with no disclosure of individual patient records. The organizer's Problem 3 brief is authoritative; requirements outrank preferences in this guide. The owner-approved [architecture decision](docs/10_ARCHITECTURE_DECISION.md) resolves earlier proposals; [implementation plan](docs/11_IMPLEMENTATION_PLAN.md) defines ownership. Work within the hackathon window, use only the supplied synthetic dataset and derived test data, and disclose AI assistance and upstream reuse.

Adapted from Lauren Tan (@poteto)'s [pstack engineering principles and playbooks](https://github.com/cursor/plugins/tree/main/pstack), distributed under MIT. The original copyright and license are reproduced below. These rules are harness-agnostic: they work with ChatGPT/Codex, Grok Bot, or a human engineer. No Cursor-specific commands, paid model prescriptions, autonomous external actions, or platform-dependent workflow machinery are required.

## 1. Engineering principles

| Principle | Rule for TRACE |
| --- | --- |
| Laziness protocol | Solve the requirement with the fewest necessary concepts and smallest complete diff. Remove duplicate decisions; avoid boilerplate and speculative abstractions. |
| Foundational thinking | Define the data shapes, contracts, ownership, and access patterns before writing logic. Establish test and execution foundations before expanding features. |
| Redesign from first principles | If a new requirement changes an invariant, reconsider the design as if that requirement had always existed. Update all affected callers, tests, documentation, and examples. |
| Attack the premise | If two attempts fail the same gate, stop patching. State and test their shared assumption with an observation that could falsify it. |
| Subtract before adding | Remove dead paths, redundant validators, unused dependencies, and orphan references before introducing new machinery. |
| Minimize reader load | Prefer explicit names, local state, pure calculations, short paths from input to output, and direct control flow. Collapse forwarding wrappers that add no value. |
| Outcome-oriented execution | Converge on a reliable final state. Do not preserve throwaway compatibility code just to smooth an internal migration; verify each declared boundary. |
| Experience first | The researcher's experience and the maintainers' ability to understand the system matter. Deliver fewer complete, accessible workflows over many incomplete screens. |
| Exhaust the design space | When a consequential design question genuinely has multiple plausible answers, test two or three inexpensive alternatives. Do not prototype trivial decisions. |
| Build the lever | For substantial repeatable work, create a small runnable check or script that a reviewer can execute. No unnecessary tooling platform. |
| Model the domain | Represent clinical criteria, events, units, and results explicitly. Prefer typed structures and bounded option sets over scattered branch chains; keep simple code simple. |
| Boundary discipline | Validate untrusted CSV data, CLI input, configuration, and query requests at their entry points. Keep business rules independent of transport details and use validated domain values internally. |
| Type system discipline | Separate raw identifiers from pseudonyms; distinguish dates, numeric measurements, categorical measurements, and units. Reject invalid combinations explicitly. Derive shared schemas from their owner. |
| Idempotency | Repeating ingestion must converge to an equivalent clean result, never inflate row counts, and never expose an incomplete run. Account for crash and retry behavior. |
| Migrate callers then remove legacy APIs | For an internal API change, migrate every caller and remove obsolete paths in the same coherent change. Preserve external compatibility only when required. |
| Separate shared state | Prefer isolated work and a single owner for each mutable resource. One writer publishes the dataset; concurrent readers must not see partial results. Coordinate writes structurally. |
| Prove it works | Execute the real command or endpoint, inspect the actual result, and compare to an explicit expected outcome. Compilation, a screenshot alone, or an agent's self-report is not proof. |
| Fix root causes | Reproduce the problem, investigate evidence, locate the original defect, make the smallest justified fix, and verify at the same surface. |
| Sequence verifiable units | Each slice starts from a known state, changes one meaningful thing, and ends with a runnable check. Order dependent work so evidence remains interpretable. |
| Test behavior, not implementation | Assert observable answers, errors, row accounting, privacy decisions and state transitions. Tests must catch incorrect behavior and survive equivalent refactoring. |
| Explain the number | Define the metric, expectation and measurement method first. Report environment, dataset, repetitions and uncertainty; rule out cached, skipped, or failed work. |
| Guard context | Keep reviews focused on relevant files and facts. Summarize large artifacts; avoid repeatedly printing raw CSVs or feeding them to agents. |
| Keep execution moving | Make reasonable, reversible decisions within the approved scope. Flag uncertain clinical assumptions and ask for product decisions when genuinely necessary. Do not publish, force-push, delete data, or contact third parties without appropriate approval. |
| Encode lessons in structure | A repeated defect should become an enforceable schema, regression test, lint rule, or script. Do not rely on another warning in a prompt where a deterministic guard can work. |

## 2. Scope and architecture

- Default to the simplest complete solution: Python, DuckDB SQL, a validated aggregate API, and a lightweight interface if it earns its place. These are proposed choices, not a mandate to add unnecessary infrastructure.
- Separate ingestion, normalization, clinical query semantics, privacy enforcement, and presentation by responsibility. One process and one analytical store are enough unless measured evidence proves otherwise.
- Keep business logic independent of HTTP and UI; the required research question and custom supported questions must use the same query mechanism.
- Prefer parameterized queries and allowlisted criteria/operators to arbitrary SQL, generic workflow engines, or duplicated query implementations.
- No ML training, LLM inference service, accounts, cloud deployment, microservices, real patient data, or additional dataset is required for the core brief.
- Preserve readable code: clear names, narrowly scoped functions, explicit errors, minimal mutable state, consistent formatting, and comments that explain non-obvious rationale rather than narrating code.
- Do not add code just to look sophisticated. Do not hide incomplete functionality behind mocks, placeholder results, catch-all exceptions, hardcoded counts, or invented clinical mappings.
- Add dependencies only when they remove material risk or complexity. Pin reproducible versions, preserve required notices, and record why each is needed.

## 3. Non-negotiable domain contracts

### Dataset and ingestion

- Accept the four CSVs from a configurable data folder, not fixed IDs, fixed rows, or an embedded result. Keep inputs read-only. Never commit the source dataset, generated dataset, credentials, secret keys, or sensitive outputs.
- Explicitly parse schema, date formats, numeric values, codes and units; do not trust CSV type inference blindly. Use the calendar dates as written.
- Every input row must be accounted for exactly once: accepted + rejected + removed duplicates = input rows. Record transformation counts separately so they do not double-count disposition.
- Remove only genuinely identical repeated records under a documented rule. Same patient, test and date alone do not prove duplication. All accepted clinical events must reference an accepted patient.
- Normalization must be explicit and explainable. Use source-derived generic medication mappings including supported combination ingredients; no external runtime terminology dataset without organizer permission; handle unknown or ambiguous data without inventing equivalence. Convert units only when clinically justified; do not treat body-surface-area-adjusted and unadjusted values as interchangeable. Missing units for categorical values are not automatically invalid.
- Audit every rejected or removed row using safe source ordinals, reason codes and action. Retain parser raw lines only transiently if required to process them; never expose raw patient details in logs, reports or API responses. Count each failed row once even when it has multiple errors.
- Publish an atomic, complete database snapshot. A failed ingestion must not replace the last valid snapshot. A repeat run over identical input and the same pseudonymization key produces equivalent analytical results.

### Research correctness

The required count is distinct patients with a diagnosis of type 2 diabetes (SNOMED 44054006, on any date), age at least 18 on the earliest metformin start date, and at least one HbA1c (LOINC 4548-4, percent) strictly above 5.7 on a strictly later calendar day.

- Determine first metformin exposure **before** applying the age condition. A later adult refill cannot erase a first exposure before 18.
- Compute age by actual calendar birthdays, not the difference between year numbers or the count of January boundaries. Specify treatment of leap birthdays if encountered.
- A same-day lab is excluded regardless of timestamp. An HbA1c of exactly 5.7 is excluded. Count each qualifying patient once irrespective of multiple diagnoses or measurements. The approved estimand is accepted, source-derived normalized records, with fixed scope caveat; credible target-linked ambiguous evidence withholds the target globally, not per selected subgroup. Do not claim complete raw clinical histories.
- Input order, equivalent supported normalization, and exact duplicates must not change the result. Do not add an unsupported diagnosis-before-medication constraint.
- Query definitions use validated fields, explicit comparison operators and supported temporal relationships. Incompatible combinations must fail clearly rather than silently changing meaning.
- New compatible inputs and questions must work without editing source code or inserting patient IDs.

### Privacy and safety

- Replace identifiers with stable pseudonyms using an appropriate keyed cryptographic mapping, with collision checks and externally managed secrets. Do not carry names, addresses, government IDs or unnecessary identifying fields into the analytical output.
- The public interface only releases authorized aggregate information. No raw patient rows, patient lookup, per-person membership lists, arbitrary SQL, identifiers, row-level debugging data or sensitive exception payloads.
- Refuse counts below 10, including 0 and 9; exactly 10 is eligible if target capability allows. Valid unsupported/incomplete and small counts share one count-free `withheld` response. Apply the same policy to every public count, including intermediate cohort stages and any related quality breakdown that could expose individual information.
- Small-count suppression is not sufficient against differencing across multiple queries. Explain the residual risk and practical mitigations in the proposal; do not claim complete privacy or legal compliance from pseudonymization alone.
- Do not send dataset contents or identifying rows to external tools, agents or services. Use only safe summaries and derived non-identifying fixtures. Use the supplied synthetic data under event rules.
- If date shifting is pursued, apply one consistent offset per patient to every relevant date; explicitly test that age and temporal semantics preserve the required cohort. Defer if correctness cannot be demonstrated.

## 4. Verification contract

Every new behavior needs a concrete observable success condition, and relevant negative cases. Write independent expected outcomes from the brief, not from the production implementation.

Minimum evidence before submission:

1. A small, hand-labeled fixture exercised through ingestion and the real aggregate API. Include an eighteenth birthday, an underage first prescription followed by an adult refill, a same-day lab, an exact 5.7 result, a qualifying later lab, a diagnosis after first medication, repeated rows, and 9/10 privacy boundaries. This protects against two implementations sharing the same mistaken normalization.
2. At least three bad-input demonstrations, including invalid date, orphan patient reference, wrong or unsupported lab unit, and a query that attempts to isolate an individual. Show safe failure, correct row disposition and no privacy leakage.
3. Row-accounting reconciliation for all four supplied files; inspect actual output independently. Profile actual data before trusting claims about duplicates or units.
4. Independently calculate four fixed protocols (including the required cohort) with normalized SQL and a raw-source reference implementation using different logic. Compare private sets and unavailable states, not merely counts, before thresholding; a mismatch aborts publication. For arbitrary supported queries independently compare accepted-snapshot SQL/Python memberships before release. Expose only the existing official proof and privacy-safe receipt. State shared assumptions and limits. A deliberately wrong rule must fail a hand-labeled boundary test.
5. Re-run ingestion with the same data, reorder test inputs, and test handling of exact duplicates. Verify a failed run cannot publish a partial database.
6. Test the actual CLI, API and relevant user-facing workflow. Negative results and incomplete coverage are reported honestly; tests using stubs are not evidence of live behavior.
7. Review data leakage in outputs and logs, query parameters and injection boundaries, dependency/license notices, and execution instructions. Run formatting, linting, type checks and tests appropriate to chosen tooling. Build and install in a clean environment.

For every claim, label whether it is measured, inferred, or not yet tested. Report commands, relevant results, commit, data version, and remaining limitations. Do not weaken assertions, skip tests to turn CI green, or calculate an expected result using the algorithm under test.

## 5. Playbooks

Use the smallest applicable workflow. These playbooks adapt pstack's workflows for a solo project and any approved AI tooling. They do not require an agent-specific runtime.

### Investigation (read-only)

Locate the relevant contract, implementation and primary evidence. Trace input to output. Separate verified facts from assumptions. If deciding between alternatives, identify the decision and tradeoffs. Report findings without changing code until asked.

### Feature

1. State user outcome, constraints and observable acceptance criteria. Read existing code and requirements.
2. Define the data structure, integration boundary and smallest design that fully meets the specification. Verify unfamiliar assumptions cheaply.
3. Split independent work only where safe; establish blocking prerequisites first. Assign one owner to tightly coupled changes and avoid overlapping edits.
4. Implement the narrow behavior and tests. Verify each complete slice before expanding.
5. Inspect the diff for unnecessary layers, duplicated logic, dead code, insecure defaults and regressions. Run the real workflow and confirm its acceptance criteria. Commit focused, verifiable changes.
6. Report changes, evidence, risks, and any explicitly deferred requirement.

### Bug fix

Reproduce on the real failing surface; write a minimal failing regression when practical. Form and eliminate hypotheses using evidence, identify the root cause, implement the smallest fix it warrants, and rerun the original repro. Do not ship speculative fallback patches. Demonstrate before/after results.

### Refactor

Pin observable behavior before editing. Name the structural problem and target shape. Remove redundancy first, migrate callers, preserve the pinned contract and run an equivalence check. A refactor adds no behavior; if behavior changes, name that as a separate change. Keep the diff only if it genuinely reduces complexity.

### Prototype / decision

When implementation uncertainty matters, define the question and explore the cheapest discriminating experiments in an isolated scratch area. Compare based on observations, not preference alone. Treat prototypes as disposable; do not claim a prototype is production-ready. Build the selected approach through the feature workflow.

### Evaluation and performance

Predefine expected outcomes and baseline before measuring. Test equivalent work under comparable conditions. Report meaningful differences with runtime evidence and note inconclusive findings. For substantial experiments, use repeat trials, independent checks and controls where applicable. Optimize in this order: eliminate unused work, avoid repetition, reduce work, defer noncritical work, and only then consider concurrency or lower-level optimization.

### Multi-phase work

Plan only when scope justifies it. List dependencies, ownership, files and acceptance gates. Start with foundational work; advance when the previous gate passes. Do not allow rushed UI polish to displace correctness or safety. Keep decisions and unresolved risks in a short log that can be audited.

### Review and shipping

- Review against the requirement and invariants before style. Look for precondition/postcondition failures, boundary errors, off-by-one bugs, semantic or behavioral errors, nondeterminism, idempotency, state inconsistencies, privacy leaks, regressions, and incomplete functionality. Reject distracting changes.
- Use an independent review or a genuinely separate reference check when feasible. A reviewer must inspect actual evidence; do not claim independent approval just because the author reran their own tests.
- Keep each commit focused and ordered. PR titles describe the actual change; short PR bodies explain why, what changed, scope, meaningful tradeoffs, risk and verification.
- Before merge, verify the exact head, check required CI and applicable runtime gates, and confirm the branch/PR state. If code changes after verification, rerun relevant checks. Merge and external deployment only as authorized; do not silently alter unrelated branches or publish data.
- Maintain a short AI usage log: tools used, assistance provided, mistakes identified, and corrections or rejected suggestions. Attribution and honest submission history are required.
- The deliverable includes setup instructions, a public source repo without data, a short demo, and the one-page proposal; keep resume and submission links ready. Target the organizer's suggested code freeze, preserve time for recording and submission, and stop coding early enough to submit before the actual deadline.

## 6. Standard agent handoff

Every task brief should state goal, allowed scope/files, invariant, acceptance checks, restrictions and required evidence. If using multiple agents, assign distinct ownership; code-coupled work has one accountable owner. Review all changes before integrating them. Don't delegate the same task endlessly or spend tokens repeating already verified checks. No reliance on a particular model, proprietary agent runner, or external automation.

Finish reports with what changed, why the design is simple, exactly what passed or failed, what was not tested, and the next unresolved decision. Be candid rather than agreeable. Report blockers immediately with evidence and the smallest viable next step; never claim finished merely because code was generated.

## Attribution and upstream license

Adapted engineering principles and workflow concepts from [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan. TRACE-specific rules are original adaptations for this event, not a claim of endorsement. The upstream [license](https://github.com/cursor/plugins/blob/main/pstack/LICENSE) applies to the incorporated material:

```text
MIT License

Copyright (c) 2026 Lauren Tan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
