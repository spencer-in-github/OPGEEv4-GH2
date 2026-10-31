"""Second pass: two more trials in every feasible Figure 3 cell still empty after pass 1
(pass-1 failures were OPGEE non-convergence, which the manuscript MCS also drops)."""
import numpy as np, pandas as pd
import sample_fill as sf
from recon import X18, X16, Y, YW
sf.rng = np.random.default_rng(20261010)
d = pd.read_csv('out_final/fig3_trials_combined.csv').rename(columns={'lifetime_CI_kgCO2e_per_kgH2': 'CI'})
rows = []
s = d[d.regime == 'acid-bearing']
H, _, _ = np.histogram2d(s.impurity, s.gas_comp_H2, [Y, X16])
for i in range(len(Y) - 1):
    for j in range(len(X16) - 1):
        if H[i, j] or X16[j] + Y[i] + 0.1 >= 100: continue
        for cfg in ['acid_dehyd_withGWP', 'acid_agr_withGWP']:
            c = sf.comp_in_cell('acid', X16[j], X16[j + 1], Y[i], Y[i + 1])
            rows.append(dict(config=cfg, panel='d', cell_x=X16[j], cell_y=Y[i], **c, **sf.other_params(cfg, 1).iloc[0].to_dict()))
h = d[d.regime == 'H2-rich']
H, _, _ = np.histogram2d(h.water_y1, h.gas_comp_H2, [YW, X18])
for i in range(len(YW) - 1):
    for j in range(len(X18) - 1):
        if H[i, j]: continue
        for cfg in ['H2_rich_high_P_withGWP', 'H2_rich_low_P_withGWP']:
            for _ in range(200000):
                o = sf.other_params(cfg, 1).iloc[0].to_dict()
                wgr = sf.rng.uniform(YW[i], YW[i + 1]) / (o['GOR'] * 0.1 * 365) * 1e6
                if wgr <= 399: o['WGR'] = wgr; break
            h2 = sf.rng.uniform(X18[j], X18[j + 1])
            rows.append(dict(config=cfg, panel='b', cell_x=X18[j], cell_y=YW[i], gas_comp_H2=h2, gas_comp_C1=0.1,
                             gas_comp_CO2=2.0, gas_comp_H2S=0.0, gas_comp_N2=100 - h2 - 2.1, **o))
p2 = sf.finish(pd.DataFrame(rows))
p1 = pd.read_csv('fill_trials.csv')
p2['fill_id'] = range(p1.fill_id.max() + 1, p1.fill_id.max() + 1 + len(p2)); p2['pass'] = 2; p1['pass'] = 1
pd.concat([p1, p2]).to_csv('fill_trials.csv', index=False)
p2.to_csv('fill_trials_pass2.csv', index=False)
print(p2.groupby(['panel', 'config']).size(), len(p2))
