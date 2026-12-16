#!/bin/bash
# Regenerate every table, number and figure in the paper and SI from the committed data (no OPGEE runs needed).
# Takes about 5 minutes; the Sobol analysis is most of it. Run from any directory.
set -e
cd "$(dirname "$0")"
run() { echo "== $1"; python "$@"; }
run 03_process_runs/summarize.py
run 04_main/fig2ab_distribution.py
run 04_main/fig2c_process_breakdown.py
run 04_main/fig2_combined.py
run 04_main/ed_fig2_routes.py
run 04_main/r3r4_data.py
run 04_main/r3r4_numbers.py
run 04_main/fig3_styled.py
run 04_main/fig4.py regulatory
run 04_main/fig4.py climate
run 04_main/fig5_ci_map.py
run 04_main/fig5.py
run 05_surrogate/fit_surrogate.py
run 05_surrogate/sobol.py
run 05_surrogate/parity.py
run 05_surrogate/fig5c.py
run 05_surrogate/ed_fig3_narrowing.py
run 06_si/regional_grid.py
run 06_si/subregion_prospectivity.py
run 06_si/fig_s1_prospectivity_map.py
run 06_si/fig_s2_grid_prospectivity.py
run 06_si/fig_s3_s4_surrogate.py
run 07_ch4_coproduct/ch4_coproduct_allocate.py
run 07_ch4_coproduct/fig_s5_ch4_pfd.py
run 07_ch4_coproduct/fig_s6_ch4_allocation.py regulatory
run 07_ch4_coproduct/fig_s6_ch4_allocation.py climate
run 08_h2_leakage/note7_h2_leakage.py
run 08_h2_leakage/fig_s7_h2_leakage.py
run 09_embodied/embodied_emissions.py
run 09_embodied/fig_embodied.py
if [ -f data/mc/trial_material_balance.csv.gz ]; then run 06_si/supplementary_data_1.py; fi
run 06_si/data_package.py
echo "All outputs in $(pwd)/outputs"
