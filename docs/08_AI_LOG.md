# AI Usage and Engineering Decision Log

This living log is a starting record; update as work occurs. Do not invent AI failures, benchmark figures, or implementation results.

| Phase | Tool / assistance | Human decision, correction or rejection | Evidence |
|---|---|---|---|
| Problem selection | ChatGPT compared the three briefs | User selected Problem 3 after reviewing all briefs; no implementation reused from Clinical ARM | Event PDFs and discussion |
| First principles | ChatGPT proposed TRACE architecture and reported dataset reconnaissance | Favor small Python/DuckDB aggregate pipeline; independently verify reconnaissance rather than treating model report as proof | First-principles response; verification pending |
| Engineering guidance | JARVIS reviewed MIT-licensed pstack principles and authored TRACE-specific docs | Tool-agnostic engineering guide; no Cursor-dependent automation | ENGINEERING.md |
| Planning | AI-assisted product, technical and UX documentation | Plans only; no code or verified answers at this stage | docs/01_INDEX.md |

For every later entry record date, tool/model if known, scope, what it produced, observed mistakes or rejected ideas, how fixed, and verified evidence. No secrets or patient-level records. Log deliberate test mutations as controlled experiments, not deployed errors. Preserve source credits and licenses. The final one-page proposal summarizes material AI use, mistakes and human corrections concisely.
