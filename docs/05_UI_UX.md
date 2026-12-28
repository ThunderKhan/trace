# UI / UX Specification

Status: verified functional core; T017 researcher-dashboard candidate pending owner approval. One focused clinical research workbench, not a generic admin dashboard. The UI is optional for the competition; its job is to make the actual research API and verification proof easy to use and explain. Never fabricate counts, timings, proof or statuses.

## Research

The desktop sidebar contains Research, Library, Data and Docs (the Verification view), retaining the same icon spine and label edge. The desktop rail starts collapsed; its original TRACE mark reveals the same expand glyph on hover or keyboard focus, and the toggle or Ctrl+Shift+S (if delivered by the browser) changes width without moving rows, refetching, or changing the query. Icon links retain accessible names and tooltips. Mobile uses a compact labeled top navigation. The default workspace presents the exact question, selected clinical criteria summary, one Run query button and a single Edit criteria link, alongside the result/proof region. The result is initially absent; the panel explains that running the query reveals a verified aggregate. On a receipt-validated release, render plain tabular count, independent SQL/Python exact membership check over accepted records, fixed scope caveat and view/copy/download of the exact captured receipt. The native modal displays only the validated receipt text used for download and clears on close, navigation or query invalidation. Withheld is always count-free and shows the same fixed release-policy explanation and accepted-record caveat without a specific cause. No patient-level data, low-count charts, history-completeness claims or dummy cards.

## Build a query

Separate native editor with optional diagnosis, medication and lab criteria joined by AND, no arbitrary OR or NLP. Fields are labelled; diagnosis may occur on any date; age is at earliest accepted medication start; one lab event must meet all its code/comparator/exact decimal/unit/timing conditions. Without medication the age and relative timing criteria are unrepresented (timing resets to any date). Reset restores preset. Editing or reset invalidates the prior answer and receipt; navigation alone keeps values. Invalid input focuses the first affected field without a query request. Run returns to Research with the actual result state.

## Research library and Data

The Library offers four fixed clinical protocol starters. Selecting a template or a recent canonical definition replaces the editable draft and invalidates prior current proof; Run is always explicit. Up to five recent definitions exist only in the current browser session memory, deduplicated; no result, status, timestamp, timing, receipt, patient data or persistent storage. The Data view describes fixed expected source schemas and publication rules. The last exact readiness check determines whether prior ingestion reconciliation can be stated, never a fresh audit; unavailable or offline clears that proof. No source counts or row-level data are exposed.

## Verification

The Docs route contains a static valid-query reference (no dataset-derived vocabulary enumeration). Actual official-preset raw-source status is separate from accepted-snapshot per-query proof; the inline last-checked status appears only for an exact released official preset (not snapshot-bound to the receipt across server restarts). The owner removed the bottom evaluation-path card; the Docs verification and query reference still explain actual method and accepted-record boundaries without intermediate counts or imagined stages. Explain the proof boundaries and privacy limitation; show an actual completed-query trace and measured client end-to-end time only for verified released results. Refresh retrieves actual health and quality status. Copyable generated corruption-demo and private operator-report terminal commands never imply browser execution or show supplied-data private counts. No raw/pseudonymous IDs.

## Visual and interaction guidance

Neutral edge-to-edge research dashboard with no exterior frame, shadow or gutter; the centered workspace content remains appropriately width-constrained on large screens. Original mark, self-hosted Public Sans with 400/500/600/700 hierarchy and tabular lining numbers, MIT Tabler outline icons, one dark-blue action, native tactile grouped fields and subtle motion. Ingot Vigil and Axon details adapted from supplied reference; no decorative chart or repeated navigation/action. No permanent readiness or verification badge; readiness failures offer Retry. Real request-linked spinner with no manufactured stages. Action feedback for actual receipt download initiation and command copy. Use visible focus, dynamic heading focus, keyboard operation, 44px targets, no horizontal overflow, reduced motion, no-JS safe fallback and adequate contrast. Mobile stacks the same content. No external network requests or new runtime dependencies.

## Demo

Run the exact official question, inspect the permitted count, membership proof and downloadable receipt. Edit a real criterion and rerun; show safe withheld result. Use the Verification view to distinguish proof scope and actual generated terminal demo. Freeze tested commit and obtain owner visual approval before merge or recording.
