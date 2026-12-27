# UI / UX Specification

Status: functional web specification approved; final dashboard appearance explicitly deferred pending the owner's reference and supervised design pass. No visual implementation approved. One focused clinical research workbench, not a generic admin dashboard. The UI is optional in the competition but supports a strong demo. Use the actual API; never fabricate data, statistics, times, or statuses.

## Preliminary visual direction (non-binding; owner to replace)
The ideas below are exploratory only. T007 must implement plain functional structure and accessible states, not finalize this look or perform a visual polish pass before the owner supplies the exact reference.
Restrained, scientific, editorial. Soft off-white background (#F7F8FA), deep slate (#17232D), muted teal (#145A5A) for primary controls; amber for caution and red for errors, with accessible contrast. System sans text, monospaced/tabular figures and clinical code labels. 8px spacing rhythm, quiet dividers, subtle corner radius, almost no shadows. Avoid generic gradients, decoration, endless cards, sidebars, fictional metrics. Max content width ~1200px; desktop two columns, narrow widths stack naturally; no clutter.

## Surfaces
**Header:** TRACE wordmark, dataset readiness/short fingerprint, Research and Data quality tabs. No login, avatar or navigation to fictional features.

**Research:** left form with editable diagnosis code/name; medication ingredient; age on earliest medication; lab code, comparator, threshold and unit; later-date relation. Preset loads official question; optional controls only appear when meaningful. Run explicitly; Reset restores preset. Fields have labels and inline validation; changing criteria invalidates stale result until rerun. Right panel displays permitted count prominently with rule trace (text, not cohort breakdown counts), source version and privacy status. Withheld state identical for all <10 and unsupported/target-blocked cases; no exact count in response, markup, downloads, logs or chart. Visible Verify PASS/FAIL/Not run only from actual check for exact preset/snapshot and accepted-source scope. Fixed caveat: excluded or unresolved source records not included; no claim of complete raw histories. Provide privacy-safe receipt only if it meets release constraints.

**Data quality:** table of four input files and safely disclosable accounting; normalization rules and summary of observed issues; original datasets never shown. Three or more controlled derived fixture demonstrations (invalid date, orphan, unsupported unit) with expected outcome, actual outcome and status. Don't mutate baseline data. Exact technical totals only when non-identifying; withhold sensitive breakdowns.

## Interaction and states
Loading, no dataset, invalid query, empty/missing configuration, error, withheld, verified and mismatch states are designed. A query runs once per deliberate action; clear loading and feedback, prevent duplicate execution, preserve form values. Readiness errors tell users the documented local run step. Use keyboard/focus, visible labels, accessible contrast, live status announcements and touch targets ≥44px. Respect reduced motion. No raw records, pseudo-ID drilldown, low-count charts, or leaking differences via related counts. No overbuilt animation. Run genuine browser checks at desktop and mobile width.

## Demo
Load official preset, show why criteria are strict, change lab threshold, inspect data quality and Verify, demonstrate test fixture failure and small-cohort suppression. Use real screenshots and results once built. No claim of working product before validation.
