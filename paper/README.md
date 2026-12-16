# Reproducing the natural geologic hydrogen LCA paper

This folder holds everything needed to reproduce the results in the main text and the Supplementary Information:
the sampled Monte Carlo inputs, the processed model outputs, and the scripts that turn them into every table,
number and figure. The OPGEE model code is the rest of this repository (OPGEEv4-GH2).

There are two ways to use it:

- **Rebuild all results from the committed data (about 5 minutes).** `bash run_analysis.sh` reruns stages 3b–8 below
  and writes every output to `outputs/`. No model runs are needed.
- **Rerun the model from the sampled inputs.** Stages 1–3 rebuild `data/` from scratch. That is 48,000 OPGEE
  trial-years for the base Monte Carlo and about 31,000 for the composition-fill and grid-import runs, so run it on a
  cluster or across many cores.

## Setup

```
conda env create -f ../py3-opgee.yml   # OPGEE model environment (Python 3.11), needed for stage 2
conda activate opgee
pip install -e ..                       # this repository's OPGEE
pip install -r requirements.txt         # analysis packages (stages 3-8)
```

Every script finds its files through `paths.py`, so nothing needs editing after cloning. Raw OPGEE run directories go
to `runs/` (not committed), or to the folder named by the environment variable `OPGEE_RUNS`.

## Folder layout

| Folder | Contents |
| --- | --- |
| `inputs/` | Fixed Monte Carlo inputs: `mcs/<config>/merged_model.xml` and `metadata.json` (OPGEE model per configuration), `trial_data_Y0.csv` (500 random-sampling trials per configuration), `new_trials.csv` (500 Latin-hypercube trials per configuration), `trial_inputs.csv` (all 6,000 trials with their keys) and `composition_fill_trials.csv` (828 extra trials covering composition space for the maps and the surrogate) |
| `data/mc/` | Processed base-case results, onsite tail-gas power: `lifetime_trials.csv` (per trial: inputs, 30-year emissions, hydrogen, CI), `lifetime_ci_by_process_category.csv`, `lifetime_energy_by_process.csv`, `trial_year_*.csv.gz` (per simulated year: emissions by process × gas × category, energy by process and carrier, CI by node, tail gas burned for power) and `trial_material_balance.csv.gz` |
| `data/power/` | `per_trial_ci_by_power_source.csv`: CI of 5,782 developments under onsite, renewable, grid and diesel power, with the CI₀ and kWh terms; `run_keys.csv` maps run rows to trials |
| `data/external/` | eGRID2023 subregion emission factors, simplified eGRID subregion outlines, the USGS hydrogen prospectivity raster (Gelman et al. 2025, combined score) and US state outlines |
| `outputs/` | Everything the scripts write: `figures/`, `mc_summary/`, `power/`, `surrogate/`, `si/`, `ch4_coproduct/`, `h2_leakage/`, `Supplementary_Data_1.xlsx` |

Configurations: (1) H₂-rich, high pressure; (2) H₂-rich, low pressure; (3) CH₄-bearing, high pressure; (4) CH₄-bearing,
low pressure; (5) acid-bearing, amine AGR; (6) acid-bearing, dehydration–PSA. In file names these are
`H2_rich_high_P_withGWP`, `H2_rich_low_P_withGWP`, `CH4_rich_high_P_withGWP`, `CH4_rich_low_P_withGWP`,
`acid_agr_withGWP` and `acid_dehyd_withGWP`.

## Pipeline

### Stage 1. Sampling (`01_sample/`)

The inputs in `inputs/` are the draws used in the paper, so this stage only documents where they came from.

- Random-sampling set (3,000 trials): OPGEE's Monte Carlo sampler over the distributions in main-text Table 1, stored as `inputs/mcs/<config>/trial_data_Y0.csv`.
- Latin-hypercube set (3,000 trials): `python sample_lhs_trials.py` writes `new_trials_<config>.csv` (seeds fixed in the script; identical to `inputs/mcs/<config>/new_trials.csv`).
- Composition-fill set (828 trials): `sample_fill.py` and `sample_fill2.py` targeted empty cells of an earlier composition map. They depend on that earlier run's outputs, so they are kept for provenance; the draws are in `inputs/composition_fill_trials.csv`.

### Stage 2. OPGEE runs (`02_run_opgee/`)

```
python 02_run_opgee/build_all.py                       # 6,000 base trials, onsite tail-gas power -> runs/work/, runs/jobs.txt
xargs -P 8 -L 1 bash 02_run_opgee/run_chunk.sh < runs/jobs.txt
python 02_run_opgee/build_power_runs.py                # composition fill (onsite) + grid-import runs -> runs/power/
xargs -P 8 -L 1 bash 02_run_opgee/run_chunk.sh < runs/power/jobs.txt
```

Each trial is simulated at years 0, 2, 4, 7, 11, 16, 22 and 29 (the grid-import runs at 0, 4, 11 and 29), and the
30-year totals are interpolated log-linearly. Per-year inputs follow the field decline: gas rate falls 10% per year
and the water-to-gas ratio is constant. 5,186 of the 6,000 base trials solve in every simulated year.

### Stage 3. Process the runs (`03_process_runs/`)

```
python 03_process_runs/process_level.py      # raw runs -> data/mc/ (lifetime and trial-year tables)
python 03_process_runs/material_balance.py   # raw stream outputs -> data/mc/trial_material_balance.csv.gz
python 03_process_runs/analyze_power_runs.py # raw imported-power runs + data/mc -> data/power/per_trial_ci_by_power_source.csv
python 03_process_runs/summarize.py          # data/mc -> outputs/mc_summary/ (CI statistics, process breakdowns)
```

Imported-power CI is linear in the electricity emission factor (CI = CI₀ + EF × E), so a single grid-import run per
trial gives the renewable and diesel cases as well.

### Stages 4–8. Results

`bash run_analysis.sh` runs all of these in order. Each script can also be run on its own (defaults need no arguments).

| Paper item | Script | Main inputs | Outputs (in `outputs/`) |
| --- | --- | --- | --- |
| Abstract and Results: CI distribution (5th–95th percentile 0.35–4.4, median 1.3, mean 1.79 kgCO₂eq/kgH₂) | `03_process_runs/summarize.py` | `data/mc/lifetime_trials.csv` | `mc_summary/ci_summary_all_trials.csv` |
| Fig. 2 as submitted (a, b and c in one figure) | `04_main/fig2_combined.py` | `data/mc/` lifetime and trial-year tables | `figures/fig2_combined.*` |
| Fig. 2a,b, CI distribution and by configuration | `04_main/fig2ab_distribution.py` | `data/mc/lifetime_trials.csv` | `figures/fig2ab_all_sim_distribution.*` |
| Fig. 2c, CI by process and hydrogen purity | `04_main/fig2c_process_breakdown.py` | `data/mc/` lifetime and trial-year tables | `figures/fig2c_process_breakdown_by_h2.*`, `fig2c_process_breakdown_by_h2_values.csv` |
| Power-source results: break-even and tail-gas power emission factors, hydrogen-leakage effect, policy shares (Results and Supplementary Table 2) | `04_main/r3r4_data.py`, then `04_main/r3r4_numbers.py` | `data/power/per_trial_ci_by_power_source.csv`, `data/mc/` | `power/per_trial_r3r4.csv`, `power/R3_R4_numbers.md`, `power/r4_pqualify.csv` |
| Fig. 3a,b, CI by power source and against grid emission factor | `04_main/fig3_styled.py` | `power/per_trial_r3r4.csv` | `figures/fig3a_*`, `figures/fig3b_*` |
| Fig. 4, probability of meeting each policy threshold | `04_main/fig4.py regulatory` (and `climate`) | `power/r4_pqualify.csv` | `figures/fig4_pqualify_*` |
| Fig. 5a–d, composition maps | `04_main/fig5_ci_map.py` | `data/power/per_trial_ci_by_power_source.csv` | `figures/fig5_composition_ci_map.*` and `fig5_composition_ci_map_cells.csv` |
| Extended Data Fig. 1, probability of qualifying across composition space | `04_main/fig5.py` | `data/power/per_trial_ci_by_power_source.csv` | `figures/fig5_composition_envelopes.*` and cell and boundary tables |
| Extended Data Fig. 2, comparison with other hydrogen routes | `04_main/ed_fig2_routes.py` | `data/power/per_trial_ci_by_power_source.csv` (base developments); NETL benchmarks (Henriksen et al. 2024, Table S-1) in the script | `figures/ed_fig2_routes.*`, `ed_fig2_routes_source.csv` |
| Surrogate model, Supplementary Table 7 and Note 5 accuracy | `05_surrogate/fit_surrogate.py` | `data/power/per_trial_ci_by_power_source.csv` | `surrogate/ci_surrogate_gbm.joblib`, `surrogate/validation_*.csv`, `surrogate/test_predictions.csv` |
| Sobol indices (Note 5) | `05_surrogate/sobol.py` | the surrogate model | `surrogate/sobol_indices.csv` |
| Fig. 5e, screening example and Sobol ranking | `05_surrogate/fig5c.py` | the surrogate model and Sobol indices | `figures/fig5c_surrogate.*` |
| Extended Data Fig. 3, narrowing one prospect with the surrogate | `05_surrogate/ed_fig3_narrowing.py` | the surrogate model | `figures/ed_fig3_narrowing.*`, `ed_fig3_narrowing_narrowing.csv` |
| Screening tool | `05_surrogate/predict_ci.py --h2 84 --ch4 13 --co2 2 --power renewable` | the surrogate model | printed CI distribution |
| Supplementary Table 6 and Note 4 regional numbers | `06_si/regional_grid.py` | `power/per_trial_r3r4.csv`, `data/external/egrid2023_subregion_ef.csv` | `si/subregion_ci_rescaled_full.csv`, `si/reference_values.csv` |
| Note 4 prospectivity statistics | `06_si/subregion_prospectivity.py` | `data/external/map/` | `si/subregion_prospectivity.csv` |
| Supplementary Fig. 1, prospectivity map | `06_si/fig_s1_prospectivity_map.py` | `data/external/map/`, `si/` | `figures/figS1_prospectivity_map.*` |
| Supplementary Fig. 2, grid emission factors and prospectivity | `06_si/fig_s2_grid_prospectivity.py` | `power/per_trial_r3r4.csv`, `si/` | `figures/figS2_grid_prospectivity.*` |
| Supplementary Figs. 3 and 4, surrogate parity and Sobol indices | `06_si/fig_s3_s4_surrogate.py` | `surrogate/` | `figures/figS3_*`, `figures/figS4_*` |
| Supplementary Table 3 and Note 6, methane co-product | `07_ch4_coproduct/ch4_coproduct_allocate.py` | `data/mc/` | `ch4_coproduct/ch4_coproduct_summary.csv`, `ch4_coproduct_per_trial.csv` |
| Supplementary Figs. 5 and 6, co-product flow diagram and CI | `07_ch4_coproduct/fig_s5_ch4_pfd.py`, `fig_s6_ch4_allocation.py` | `ch4_coproduct/` | `figures/figS5_*`, `figures/figS6_*` |
| Supplementary Table 8 and Note 7, hydrogen leakage | `08_h2_leakage/note7_h2_leakage.py` | `power/per_trial_r3r4.csv` | `h2_leakage/note7_*.csv` |
| Supplementary Fig. 7, CI against leak rate and against GWP | `08_h2_leakage/fig_s7_h2_leakage.py` | `h2_leakage/` | `figures/figS7_h2_leakage.*` |
| Supplementary Note 8 and Fig. 8, embodied emissions | `09_embodied/embodied_emissions.py`, `09_embodied/fig_embodied.py` | `data/mc/lifetime_trials.csv`, trial-year energy | `embodied/embodied_per_trial.csv`, `embodied/embodied_summary.csv`, `figures/figS_embodied.*` |
| Supplementary Data 1 | `06_si/supplementary_data_1.py` | `data/mc/`, `mc_summary/`, `inputs/mcs/` | `Supplementary_Data_1.xlsx` |

Items without a script: Fig. 1 (schematic), main-text Table 1 and Supplementary Tables 4 and 5 (model inputs and
configuration design, listed in `inputs/` and Supplementary Data 1), and Supplementary Table 1 (policy thresholds
compiled from the cited regulations).

## Model version

The runs used this repository at the state merged here: per-trial component leak rates (Rutherford et al.), wellsite
leaks booked on the separator when there is no downhole pump, hydrogen GWP₁₀₀ = 11.6 (Sand et al. 2023) in
`opgee/tables/GWP.csv`, and the electricity-source options in `opgee/processes/onsite_electricity_generation.py`.

## Checks

- `bash run_analysis.sh` from the committed data reproduces every output behind the manuscript and SI: all committed output
  tables match the files used in the paper to floating-point precision, and `R3_R4_numbers.md` is identical (rechecked
  15 Dec 2026 with scikit-learn 1.9.1). With a newer scikit-learn the surrogate refits slightly differently: validation
  statistics move by up to 0.3 percentage points and Extended Data Fig. 3 values by less than 0.01.
- `process_level.py` and `material_balance.py` run on the raw base-case runs rebuild `data/mc/` exactly (largest difference
  3e-11), and `supplementary_data_1.py` then rebuilds Supplementary Data 1 cell for cell.
- The raw imported-power runs were not kept, so `analyze_power_runs.py` has not been rerun end to end since the paper's
  run. Its output, `data/power/per_trial_ci_by_power_source.csv`, reproduces the base-case CI of every development
  exactly (`onsite` = `data/mc/lifetime_trials.csv` CI).

## Supplementary data package

`python 06_si/data_package.py` (after `run_analysis.sh`) writes the files submitted with the paper to
`outputs/data_package/`: Supplementary Data 1 (Monte Carlo inputs and results), Supplementary Data 2 (per-development
results by power source, tail-gas fate and methane co-product), Supplementary Data 3 (summary tables behind the
Supplementary Tables), Source Data for the main, Extended Data and Supplementary figures, the Extended Data figure files
(`extended_data/Extended_Data_Fig1-3.pdf`), and CSV copies of the intermediate data. The package is about 56 MB and is not
committed (`.gitignore`); rebuild it with the two commands above.
