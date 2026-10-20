# Monte Carlo rerun with wellsite leaks in every configuration

All 6 configurations rerun: the 3,000 manuscript trials (`source = manuscript`) and the 3,000 Latin-hypercube fill trials
(`source = fill`, same inputs as `corrected_mc/new_trials_*.csv`); 5,186 solved, the same set that solved in `corrected_mc`.
Years simulated: 0, 2, 4, 7, 11, 16, 22, 29; lifetime = 30-yr GHG / 30-yr H2 with log-linear interpolation, as in corrected_mc.

## Model
OPGEEv4-GH2 branch `claude/project-thread-jt3siv`:
- 4b66a2b: `Field.separation_loss_rate()`. Rutherford et al. component leaks (wellhead, header, heater, meter, pneumatic
  controllers, chemical pumps, compressors, liquids unloading) were booked only on DownholePump, so the high-pressure
  configurations (1, 3; `downhole_pump_off`) had none. They are now booked on Separation when there is no pump, still from
  each trial's per-well gas rate. Pumped configurations are unchanged (identical CI on every trial).
- cdb23f2: H2 GWP100 = 11.6 (Sand et al. 2023) in `tables/GWP.csv`, so all GHG here is at 11.6 directly (no re-expression).
- Carries the per-trial fugitive fix and other corrected_mc changes (branch `claude/project-thread-1ejyyv`).
In configurations 1 and 3, `Separation / Fugitives` = separator + wellsite leaks; in 2, 4, 5, 6 wellsite leaks are `DownholePump / Fugitives`.

## Files (CI in kg CO2e/kg H2; config numbers: 1 H2 high P, 2 H2 low P, 3 CH4 high P, 4 CH4 low P, 5 acid dehydration + PSA, 6 acid amine AGR)
- `lifetime_trials.csv`: every trial with its inputs, n_years, 30-yr GHG / H2 emitted / fugitive GHG / fugitive H2 / H2 produced (t x days), CI, solved.
- `ci_summary_all_trials.csv`, `ci_summary_manuscript_trials.csv`: N, mean, P5, median, P95, P(CI <= 0.45, 1, 1.5, 2.5, 4) by config, group and all systems.
- `ci_change_vs_corrected_mc.csv`: mean CI before (corrected_mc at GWP 11.6) and after, same trials.
- `breakdown_by_config_category.csv`: mean CI by emission category (Combustion / Fugitives / Venting / Flaring ...), from gases_*.csv.
- `breakdown_by_{config,group}_process_category.csv`: mean CI by process x category (means over solved trials, zeros included; sum to mean CI).
- `lifetime_ci_by_process_category.csv`: the same per trial.
- `energy_share_by_{config,group}_process.csv`, `lifetime_energy_by_process.csv`: lifetime energy use by process (mmbtu) and share of site energy (mean of per-trial shares).
- `trial_year_*.csv.gz`: per trial-year emissions by process x gas x category (t/d), energy use by process and by process x carrier (mmbtu/d),
  CI by node (g/MJ) with energy_output, and OPGEE's onsite-electricity tail-gas output.
- Raw OPGEE outputs: `raw/rerun_<config>/` (manuscript trials) and `handoff/results/new_<config>/` (fill trials). Scripts: `scripts/`.
