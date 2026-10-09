# Composition fill for manuscript Figure 3

Adds Monte Carlo trials targeted at the empty cells of the manuscript's Figure 3 (CI maps over H2
mole fraction vs. dominant impurity, and H2 vs. first-year water production for H2-rich systems), so
every filled cell comes from actual OPGEE runs rather than the surrogate.

- `recon.py` rebuilds Figure 3 from the manuscript per-trial lifetime CIs and the trial_data inputs.
  Cells: H2 2.5 mol% x impurity 1 mol%; water production 0.25 million bbl/yr (year-1 WOR x 0.1 bbl/d x 365).
- `sample_fill.py` (pass 1) draws composition (and, for panel b, first-year water) uniformly inside each
  empty cell and every other input from the manuscript MCS distributions: wells U{1..50}, depth
  U(328, 13126) ft, EUR U(0.5, 5) BCF/well, WGR U(0, 399) bbl/MMscf, PSA slip U(0.07, 0.3), PSA suction
  U(64.7, 500) psia, reservoir pressure gradient U(0.3, 0.46) psi/ft (0.45 for H2 low P), reinjection
  switch Bernoulli(0.7) for H2-rich. Methane and acid cells get >= 1 trial per configuration; methane and
  acid gas are also extended to 90-95 mol% H2 (`panel == 'a'`) to fill panel (a).
- `sample_fill2.py` (pass 2) adds two trials to every cell still empty after pass 1 (pass-1 gaps were
  OPGEE non-convergence, which the manuscript MCS also drops).
- `setup_mcs.py` writes per-year trial_data with the manuscript recipe (GOR x 0.9^year, WOR = WGR x GOR / 1e6;
  checked to reproduce all 30 years of the manuscript trial_data to machine precision) into a copy of the
  panel's merged_model.xml; `build_runs*.py` + `run_chunk.sh` run all 30 years per trial.
- `merge_plot.py` computes lifetime CI (production-weighted over 30 years, trials with all 30 years only,
  as in the manuscript), merges with the manuscript trials and redraws Figure 3.
- `compare.py` checks reruns of manuscript trials against the manuscript per-year CIs.

Model version: runs use the code the manuscript MCS used, so new cells are consistent with the existing
ones: this branch with commits 9e24c04 (per-trial fugitive rates), e1b749a and 0354810 (NG import)
reverted, H2 GWP100 = 14.4 in tables/GWP.csv, `drilling_fracturing_multiplier = 1`, and
`OPGEE.OverwriteExplicitValues = True` in ~/opgee.cfg (needed for trial data to override the model XML).
This reproduces manuscript per-year CIs exactly for all six panels, except amine AGR late years
(lifetime CI +0.4 to +1.7% on three trials checked).

Paths at the top of the scripts point at the author's working directories; adjust before reuse.
