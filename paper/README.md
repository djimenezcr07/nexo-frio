# Nexo Frío | Technical paper

[Read the conference-style paper](nexo-frio.pdf). This is an independent portfolio demonstration based entirely on fictional commercial outcomes. It is not an IEEE publication, a peer-reviewed study, or a food-safety protocol.

## Rebuild from the repository root

Install the root Python dependencies and a TeX distribution with pdfLaTeX, BibTeX, IEEEtran, PGF/TikZ, booktabs, cite, hyperref, and the standard Times-compatible fonts. A complete TeX Live installation works. The compiled paper is included for readers without TeX. Keep the relative path to `outputs/figures/` intact.

```sh
python -m src.run
python -m src.v2
python paper/evidence.py
python paper/rebuild_v2_evidence.py
cd paper
pdflatex -halt-on-error nexo-frio.tex
bibtex nexo-frio
pdflatex -halt-on-error nexo-frio.tex
pdflatex -halt-on-error nexo-frio.tex
```

The two simulation commands are optional when rebuilding the included snapshot. The original evidence script independently reconciles the held-out lots in `outputs/audit.csv` against `outputs/results.json`. It computes the paired queue overlap, two break-even thresholds, calibration deciles, and fixed-site staffing stress test. It writes `policies.tex` and `deciles.tex`. Run it without Python's optimization flag so numerical checks remain active. The manuscript discusses seed 731 for the principal experiment and a separately simulated shifted period in the version 2 extension. Its additional table is generated from the exported version 2 evidence; the narrative is not a dynamic report. If you change the data or assumptions, revisit the narrative and the assertions before publishing anything.

## Evidence map

- Fig. 1: schematic in the source, based on `sql/schema.sql` and the experiment's decision clock.
- Figs. 2, 4, and 5: vector plots from `src/figures.py`; Fig. 3: observed versus predicted rejection frequencies in ten equal groups derived from the audit export.
- Tables I, II, and IV: split, prediction, and hub summaries in `outputs/results.json`. Table III: reconstructed selections; see also `outputs/ablation.csv`. Table V: supplementary within-hub ranking in `evidence.py`. The site-specific scenario is distinct from the main pooled dashboard.
- `references.bib`: cited research and technical sources in order of first use. Both the synthetic generator and the economic parameters are scenario choices, not external estimates.

## Formatting

The source uses unmodified [IEEEtran](https://ctan.org/pkg/ieeetran) 1.8b in conference mode and the IEEEtran BibTeX style. The class and bibliography style are standard TeX packages and are not vendored. See the [IEEE Author Center conference templates](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/authoring-tools-and-templates/) and [IEEE Editorial Style Manual](https://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/IEEE-Editorial-Style-Manual-for-Authors.pdf). Figures are explanatory or derived from the simulation; illustrative photography is intentionally outside the empirical paper. The acknowledgment discloses AI assistance. A particular conference may impose its own page limit, anonymity rules, rights notices, or PDF validation requirements.
