# TRACE one-page technical proposal

Import the ZIP as a new Overleaf project, select **pdfLaTeX** in the project
settings, set `main.tex` as the main file and click Recompile. TeX Live 2025
or a compatible current TeX Live release supports the packages used here.
No shell escape, external fonts, network image fetch, bibliography, or dataset
is needed. The original architecture figure and approved TRACE wordmark are included as scalable
vector PDFs (with editable SVG source). To compile locally: `pdflatex -interaction=nonstopmode -halt-on-error main.tex`
(run twice if links or document metadata need updating).

`trace.sty` adapts Evan Chen's `evan.sty` KOMA format and original bluebox theorem styling for the one-page A4
proposal, with Latin Modern fonts. Its original Boost Software License 1.0
and copyright notice are preserved in the derived style and in
`LICENSE-evan.txt`. Unrelated theorem environments, math shortcuts and
personal author settings have been omitted.

Upstream: https://github.com/vEnhance/dotfiles/blob/main/texmf/tex/latex/evan/evan.sty
Exact upstream Git blob: `755777f599d370b01a54abb1e31588ce5f6e51b0`.

The centered title wordmark is the exact repository `docs/assets/trace-wordmark.svg` (Git blob
`d2fa5b2607ac743357e6b3934de868c3bd6892e1`), converted to PDF without rasterization.
The tall top-to-bottom architecture figure is original to TRACE and is set alongside the design and verification prose. Each flow arrow is vertical.
