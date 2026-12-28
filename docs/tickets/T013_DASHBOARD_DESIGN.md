# T013 — Judge-facing TRACE research dashboard

Owner approved dashboard design from provided CRM/analytics reference components, four images, Quiet Desk and Loopo. Translate style, not product semantics; retain functional TRACE and its verified privacy boundary. Final design is owner-supervised: publish separate draft PR and screenshots before merge.

## Goal
Make TRACE's differentiator impossible to miss: clinical question → verified aggregate → reproducible receipt; show the stronger prescribed-preset raw-source proof separately. A researcher should be able to construct and run supported filters without needing a tutorial.

## Design direction and scope
- Calm, premium scientific workspace. Light restrained cool-neutral/ivory canvas, crisp ink, one deep dark/contrast result tile and a distinctive verification accent, strong hierarchy and optical alignment. Compact navigation anchored to actual sections, clear active states, no decorative dead actions. Borrow visual layout inspiration from supplied files, Loopo's coherent soft surfaces, Quiet Desk's quiet tactile treatment; all implementation original and no reference code/assets copied without verified license/attribution.
- Original trace/lineage vector motif (two paths converge, prescription/source proof distinct from query equivalence); native icon glyphs and restrained data visualization only of *actual allowed data*. No fabricated chart values, hardcoded 66, raw/pseudonymous IDs, private audit/rejection counts, or implied real-time metrics. Source inputs can be described as the four expected types; dataset readiness/verification only from safe API. No network/CDN, no new runtime dependencies.
- Preserve canonical form and existing IDs/contracts, exact decimal strings, request validation, preset/custom selection, source Verify, query verification method, captured receipt download, reset/obsolete-response protection, uniform withheld/no reason/count, offline/503 and keyboard focus. No clinical semantics/API changes.
- Proof panel with aggregate and explicit query-equivalence success only when released. Preset source proof only from /quality bound to approved preset. Display accepted-record caveat. Clearly marked synthetic corruption-demo section: honest command/check descriptions, no pretend live status or fabricated chart. Explain exact verification scope/limitations without overcrowding.
- Thoughtful CSS microinteractions, loading feedback, focus states, receipt download confirmation, no persistent polling, no misleading dynamic metrics, prefers-reduced-motion. Responsive at 320, 390, 768, 1024, 1440, 1920; no clipping or scroll traps, sufficient contrast, accessible semantics, keyboard operations and no broken unneeded controls.

## Ownership
Design reference and review agents read-only. Implementation owns static index.html/styles.css/app.js and scoped browser tests; integrate original inline vector assets without adding external files unless coordinated. Backend, clinical logic, CI, core package and approved release immutable unless genuine necessary fix separately authorized. Fresh review by functional, accessibility and visual specialist.

## Acceptance
- [ ] Owner-provided visual style interpreted into TRACE (not copied CRM content); original coherent visual identity, no generic dashboard filler or fake charts.
- [ ] Actual installed local application against generated fixture and supplied approved snapshot shows baseline, verified preset and arbitrary query, exact downloaded receipt; all prior privacy/error/race tests pass, no third-party requests, no raw IDs or count below threshold.
- [ ] Real Chromium 320,390,768,1024,1440,1920, keyboard focus order and reduced motion, contrast, no-JS safe fallback, stable layout and responsive controls; independent reviewer and screenshots for owner.
- [ ] Source diff scoped; full locked regression plus hosted CI if available. No merge until owner approves dashboard visuals; no deployment/submission.

## Handoff
Implementation commit, commands/results, screenshots, independent checks and owner visual review: pending.
