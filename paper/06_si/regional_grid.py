"""Regional grid break-even on the full realization set (SI Note 4.2, Supplementary Table 6, SI Figs. 1-2).
Input: data/per_trial_r3r4.csv (5,186 solved Monte Carlo realizations, same set as Supplementary Table 2).
Groups: CH4-bearing (all reinject, n=1991), H2-rich reinject (n=1044), acid dehydration-PSA (n=748), acid amine AGR (n=802).
CI_import(EF) = ext_noelec + kWh_per_kg * EF / 1000; hybrids blend 29.5 g/kWh renewable with the subregion EF.
"""
import pandas as pd, numpy as np
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import EXTERNAL as DATA, OUT as OUTROOT, FIG, POWER, MC
OUT = OUTROOT / 'si'; OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(OUTROOT / 'power' / 'per_trial_r3r4.csv')
sub = pd.read_csv(DATA / 'egrid2023_subregion_ef.csv')  # delivered EF, gCO2e/kWh (eGRID2023 total output / 0.958)
G = {'CH4': d[d.regime == 'CH4-bearing'],
     'H2': d[(d.regime == 'H2-rich') & (d.fate == 'reinject')],
     'dehyd': d[d.config == 'acid_dehyd_withGWP'],
     'agr': d[d.config == 'acid_agr_withGWP']}
REN = 29.5
def ci(s, ef, f=0.0): return s.ext_noelec + s.kWh_per_kg * (f * REN + (1 - f) * ef) / 1000

ref = []
for k, s in G.items():
    be = s.breakeven_EF
    mean_be = (s.onsite.mean() - s.ext_noelec.mean()) / s.kWh_per_kg.mean() * 1000
    ref.append(dict(group=k, n=len(s), onsite=s.onsite.mean(), renewable=s.renewable.mean(),
                    be_p50=be.median(), be_p25=be.quantile(.25), be_p75=be.quantile(.75), be_mean_based=mean_be))
ref = pd.DataFrame(ref); ref.to_csv(OUT / 'reference_values.csv', index=False); print(ref.round(3).to_string())

rows = []
for _, r in sub.iterrows():
    row = {'sub': r['sub'], 'EF': r.EF}
    for k, s in G.items():
        g = ci(s, r.EF)
        row[f'{k}_grid'] = g.mean()
        row[f'{k}_Pwin'] = 100 * (g < s.onsite).mean()
        row[f'{k}_P045'] = 100 * (g <= 0.45).mean()
        row[f'{k}_h50'] = ci(s, r.EF, .5).mean()
        row[f'{k}_h75'] = ci(s, r.EF, .75).mean()
        # renewable share at which mean CI with imported power equals mean onsite CI
        need = (s.onsite.mean() - s.ext_noelec.mean()) / s.kWh_per_kg.mean() * 1000
        row[f'{k}_share_match'] = 100 * max(0.0, (r.EF - need) / (r.EF - REN)) if r.EF > REN else 0.0
    rows.append(row)
t = pd.DataFrame(rows); t.to_csv(OUT / 'subregion_ci_rescaled_full.csv', index=False)
print(t.round(2).to_string())
