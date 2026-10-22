# R5: composition envelopes by power source and CI surrogate

Corrected model (this branch's base `claude/project-thread-jt3siv`: per-trial fugitives, wellsite leaks, H2 GWP100 11.6).

- `build.py`: builds the OPGEE MCS directories.
  - Composition-fill trials with onsite power, years 0,2,4,7,11,16,22,29.
  - Grid-import runs (`electricity_source = grid`) for every wellsite_leak_mc and composition-fill trial, years 0,4,11,29.
  - Templates are the wellsite_leak_mc fill work dirs.
- `run_one.sh`: runs one batch through `wellsite_leak_mc/run_chunk.sh`. It needs `~/opgee.cfg` with `OPGEE.OverwriteExplicitValues = True`.
- `analyze.py`: per-trial lifetime CI under onsite, renewable, grid and diesel power, climate-complete and regulatory.
- `fig5.py`: composition envelope maps (P(qualify), 50% boundaries by power source). `fig5c.py`: surrogate narrowing example and Sobol ranking.
- `features.py`, `fit_surrogate.py`, `sobol.py`, `parity.py`, `predict_ci.py`: surrogate trained on the corrected Monte Carlo trials over the manuscript MCS ranges.

Outputs are in the project folder: `scenarios/composition_envelopes_r5/` and `scenarios/surrogate/`. Paths at the top of the scripts point at the author's working directories.
