# Minimum Viable Product

The MVP earns the mandatory rubric first. Every gate below is a deliverable with a repeatable check, not a promise of current implementation. [Approved implementation plan](11_IMPLEMENTATION_PLAN.md) specifies independent parallel slices after T000; this is a milestone checklist, not a sequential dependency chain.

| Sequence | Work | Exit criteria |
|---|---|---|
| 1 | Input profiling and CLI foundation | Four expected headers examined; actual row totals recorded; configurable input; data ignored by Git |
| 2 | Atomic ingestion & normalization | Row dispositions balance; duplicates, orphan refs, invalid dates, nulls and unit/medication mappings auditable; stable pseudonyms; no raw identities released |
| 3 | Aggregate query engine | Diagnosis, medication, numeric lab and bounded combinations; official cohort uses same query path; strict age/date/value logic; 0–9 withheld |
| 4 | Verify and regression | SQL and independent Python membership agree internally; hand-labeled fixture validates actual ingest/API; deliberate wrong rule fails; at least three bad inputs tested |
| 5 | Minimal API and functional web interface | Research form + quality/Verify view (final visuals under owner supervision later); clear states; no patient-level access or suppressed counts; actual end-to-end check |
| 6 | Release pack | Clean install, one-command execution, public repo sanitized, demo and one-page proposal with real AI log, resume ready |

## Priorities
P0: all six stages, including correctness and safety before UI polish. P1: receipt if privacy-safe, thoughtful UI refinements, optional date-shift test (only if time and no regression). P2/deferred: unrestricted rule builder, saving cohorts, FHIR, production auth, multi-tenant infrastructure, ML, cloud hosting, agent network. Documentation is not implementation.

## Timebox
Event started Dec 27, 7 PM IST; suggested freeze Dec 28, 3 PM IST, not a hard rule per organizer clarification; hard submission Dec 28, 7 PM IST. Reserve time for demo, final audit and upload. If behind, drop P1 before reducing any mandatory requirement.
