# Electricity-source scenarios for the geologic-H2 manuscript

Re-runs the six manuscript Monte Carlo panels with the site's electricity imported from the
U.S. grid, renewables or a diesel generator (`electricity_source` attribute) instead of onsite
tail-gas generation, paired trial-by-trial with the manuscript runs.

- `setup_runs.py` copies each panel's MCS directory (trial_data, merged_model.xml) and injects the
  new attributes into merged_model.xml.
- `run_chunk.sh CONFIG SCENARIO ANALYSIS TRIALS BATCH YEARS` runs one batch of trials at the sampled
  years (0,2,5,9,14,20,27).
- `analyze.py` builds lifetime CI per trial: manuscript 30-year CI + production-weighted
  (scenario - base) difference on the sampled years. Grid, renewable and diesel all follow from one
  external-supply run because CI is linear in the electricity emission factor.
- `figures.py` makes the figures; `make_ef_xlsx.py` builds the emission-factor source workbook.

Paths at the top of the scripts point at the author's working directories; adjust before reuse.
The manuscript runs used H2 GWP100 = 14.4 (tables/GWP.csv H2 row).
