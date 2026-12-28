# T017 — Meaningful researcher dashboard

Status: DONE — owner-approved redesign, exact engineering gates passed; merged via PR #22.

The live T016 startup on the owner's laptop returned the actual 66-patient cohort. The owner found the minimal separate research screen insufficient: it needed a genuine sidebar, visible criteria/result/verification together, and a clear explanation of the evaluation path.

## Scope

- Edge-to-edge viewport workspace with no detached exterior frame; persistent desktop sidebar with only actual Research and Docs (Verification) routes; on mobile a compact top navigation. Shared icon spine, label edge, 44px targets, touching siblings and active state; user-requested desktop rail defaults to collapsed, mark/expand affordance and Ctrl+Shift+S toggle derived icon rail preserves row geometry, focus, accessible link names and query state, single reduced-motion-safe active picker; no decorative menus or unrelated actions.
- One research workspace: dynamic summary of selected diagnosis, medication/age-at-earliest-start and one-event lab/comparison/timing criteria, actual deliberate Run and dedicated Edit criteria route, exact receipt-validated result and accessible in-app JSON view/copy/download, independent accepted-snapshot membership proof and actual client end-to-end request time. Last-checked official raw-source status is shown inline only for the exact released official preset, explicitly not a snapshot-bound receipt proof across server restarts; custom queries cannot silently inherit that status. The separate Verification view remains available.
- Owner removed the four-step bottom Research card. Existing Docs proof and static query reference explain the real accepted-snapshot methodology without simulated progress. No intermediate or unsafe patient counts, new quality API or operator-private totals, patient records, misleading charts, fake source/browse stages, or invented query capability. Empty, pending, withheld and unavailable remain honest (fixed uniform release-policy text, no individual reason); previous result and receipt clear on criteria change.
- Preserve actual request lifecycle loader, synchronized exact-target reel, native criterion editor, privacy and T016 one-command startup; no backend or dependency changes.

## Acceptance

- Actual approved-state screenshots and independent owner approval.
- Browser regressions: shared sidebar spine/labels/touch sizes, source-proof scope, selected criterion summary and dynamic invalidation, receipt, uniform withholding, loading/result stable layout, keyboard/history, reduced motion, forced colors and 320–1920 reflow.
- Fresh exact hosted Linux/Windows checks and native one-command generated-fixture browser proof passed. Owner approved the final merge; submission remains separate.
