# TRACE short demonstration runbook

**Verified functional runbook.** The final installed-wheel supplied-data run released 66 with raw-source Verify passed; actual native API/Chromium and generated corruption demonstration passed. Record the actual release candidate. Do not fake a result, capture individual rows, show raw/pseudonymous patient IDs, display private paths/keys, include the private submission tracker, or publish the generated database.

## Before recording

- Use a clean run of the final exact repository commit and locked dependencies.
- Extract the organizer's four CSV files outside public Git. Prepare a new owner-private state folder outside the input and repo; do not show source records.
- Run the real native pipeline: `uv run --locked trace ingest --data-dir <input-folder> --state-dir <private-state>`.
- Serve: `uv run --locked trace serve --state-dir <private-state>`; open `http://127.0.0.1:8000/`.
- Check readiness and final measured result, not the earlier reconnaissance. Keep the official dataset unchanged and use a separate generated fixture for corruption examples.

## Suggested 90–120 second flow

| Time | On screen | Narration |
|---|---|---|
| 0–15s | TRACE workbench, source file names/schema (no raw content) | “Four synthetic CSVs become one validated, linked, private analytical snapshot. Every source row is accounted for.” |
| 15–40s | Run official query preset on actual approved supplied snapshot | Explain diabetes any date, age at earliest metformin before age filtering, HbA1c strictly above 5.7 on a later written day, distinct patients. Read only the actual released count and fixed accepted-source caveat. |
| 40–60s | Show official Verify status; run a supported diagnosis/lab/drug alternate question | “The result is verified against an independent computation, not an assumed count.” Explain raw preset proof vs accepted-snapshot custom-query equivalence as verified in the final release. |
| 60–75s | Query an unsupported criterion, observe count-free withheld; edit/reset to clear old output | “Small counts and unsupported/ambiguous targets share one response. No individual records.” |
| 75–105s | Final verified receipt download and built-in derived-data corruption demo  | A receipt contains the canonical released query, result, version and verification method, not identifiers, audit details or cryptographic signature claims. Run `uv run --locked python -m trace_clinical.demo` to show actual detected invalid date, orphan reference, unsupported unit, target-linked withholding and controlled wrong-membership tests with entirely generated fixtures. |
| 105–120s | Brief architecture/AI log or README | “No model training or cloud services required. Source completeness/differencing remain limitations.” |

## Finalist practice

Be prepared to explain row accounting, the date/age boundary, exact units, why first exposure precedes the age filter, distinct-patient SQL, keyed linkage, and why independent equal counts alone are insufficient. Practice changing one supported comparator/query definition in a derived fixture and re-running the tests. Never use the original source files as mutation targets.

Keep recording short and honest. The owner records/reviews the final demo and submits the link privately; no automatic upload or submission.
