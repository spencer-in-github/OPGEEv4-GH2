"""R3/R4 on the final model: per-trial power-source CI for the 5,186 wellsite_leak_mc trials, plus tail-gas power EF
and the CH4-bearing "burn all tail gas" variant.

Input: per_trial_ci_by_power_source.csv from analyze.py (source manuscript + fill; compfill excluded).
Tail-gas power EF (g CO2/kWh): OPGEE waste_emission_rate_g_MJ (CO2 per MJ tail gas burned) x 3.6 / 0.40 generator
efficiency, averaged over simulated years weighted by tail-gas energy burned.
CH4 burn all (post hoc from the base runs, as in the earlier derivation): reinjection compressor and well emissions
removed; the surplus tail gas (1 - fraction burned for power) combusted completely (CH4 and CO2 -> CO2, no slip);
H2 emitted = base minus reinjection H2 fugitives. Imported power on top of burn all adds kWh_per_kg x EF.
usage: python r3r4_data.py [PER_TRIAL_CSV OUT_CSV]  (defaults: data/power/per_trial_ci_by_power_source.csv -> outputs/power/per_trial_r3r4.csv)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
import numpy as np, pandas as pd
D = str(MC)
ARG = sys.argv[1:] or [str(POWER / 'per_trial_ci_by_power_source.csv'), str(OUTDIR / 'power' / 'per_trial_r3r4.csv')]
os.makedirs(os.path.dirname(ARG[1]), exist_ok=True)
K = ['config', 'source', 'trial']; Y = [0, 2, 4, 7, 11, 16, 22, 29]; YY = np.arange(30)
GWP_H2 = 11.6; MW = {'H2': 2.016, 'CH4': 16.043, 'N2': 28.014, 'CO2': 44.01}
REINJ = ['GasReinjectionCompressor', 'GasReinjectionWell']
EF = {'grid': 365.0, 'renewable': 29.5, 'diesel': (78491 + 19559.27325) / 0.35 / 293.07107}


def interp(s):
    s = s.reindex(Y).fillna(0)
    if (s <= 0).any(): return np.interp(YY, Y, s.values).sum()
    return np.exp(np.interp(YY, Y, np.log(s.values))).sum()


T = pd.read_csv(ARG[0]); T['source'] = T.source.astype(str)
T = T[T.source.isin(['manuscript', 'fill'])].copy()
T['fate'] = np.where(T.regime == 'H2-rich', T.onsite_generation_waste_gas_reinjection.map({1: 'reinject', 0: 'burn'}), 'reinject')

# tail-gas power EF
el = pd.read_csv(f'{D}/trial_year_onsite_electricity_tail_gas.csv.gz'); el['source'] = el.source.astype(str)
el['w'] = el.burned_waste_gas_energy_mmbtu_d.clip(lower=0)
g = el.assign(x=el.waste_emission_rate_g_MJ * el.w).groupby(K)[['x', 'w']].sum()
T = T.merge((g.x / g.w * 3.6 / 0.40).rename('tailgas_EF').reset_index(), on=K, how='left')

# CH4-bearing burn all
gas = pd.read_csv(f'{D}/trial_year_emissions_by_process_gas_category.csv.gz'); gas['source'] = gas.source.astype(str)
ch4 = T[T.regime == 'CH4-bearing'][K]
gas = gas.merge(ch4, on=K)
eo = pd.read_csv(f'{D}/trial_year_ci_by_node.csv.gz', usecols=K + ['year', 'energy_output']); eo['source'] = eo.source.astype(str)
ty = eo.merge(ch4, on=K).set_index(K + ['year'])
ty['H2_kg'] = ty.energy_output * 1055.056 / 120.21
ghg = gas[gas.gas == 'GHG']; h2 = gas[gas.gas == 'H2']
ty['GHG_keep'] = ghg[~ghg.process.isin(REINJ)].groupby(K + ['year']).t_per_d.sum() * 1e3
ty['H2em_keep'] = h2[~h2.process.isin(REINJ)].groupby(K + ['year']).t_per_d.sum() * 1e3
e = el.merge(ch4, on=K).set_index(K + ['year'])
ty['p_burn'] = e.percentage_waste_gas_burned
ty['tail_kg'] = e.burned_waste_gas_mass_t_d / e.percentage_waste_gas_burned * 1e3
ty = ty.reset_index()
c = T.set_index(K)
mol = pd.DataFrame({'H2': c.gas_comp_H2 * c.slip_rate, 'CH4': c.gas_comp_C1, 'N2': c.gas_comp_N2.clip(lower=0), 'CO2': c.gas_comp_CO2}) / 100
mass = sum(mol[k] * MW[k] for k in mol)
co2_per_kg_tail = ((mol.CH4 + mol.CO2) * MW['CO2'] / mass).rename('co2_per_kg').reset_index()   # kg CO2 / kg tail gas
ty = ty.merge(co2_per_kg_tail, on=K)
ty['GHG_burnall'] = ty.GHG_keep + ty.tail_kg * (1 - ty.p_burn) * ty.co2_per_kg
lt = ty.groupby(K).apply(lambda d: pd.Series({k: interp(d.set_index('year')[k]) for k in ['H2_kg', 'GHG_burnall', 'H2em_keep']})).reset_index()
lt['burnall_onsite'] = lt.GHG_burnall / lt.H2_kg
lt['burnall_h2em'] = lt.H2em_keep / lt.H2_kg
T = T.merge(lt[K + ['burnall_onsite', 'burnall_h2em']], on=K, how='left')
for s, ef in EF.items(): T[f'burnall_{s}'] = T.burnall_onsite + T.kWh_per_kg * ef / 1000
for s in ['onsite'] + list(EF): T[f'burnall_{s}_reg'] = T[f'burnall_{s}'] - GWP_H2 * T.burnall_h2em
T.to_csv(ARG[1], index=False)
print(len(T), T.groupby(['regime', 'fate']).size().to_dict())
print('tailgas_EF missing', T.tailgas_EF.isna().sum(), ' burnall missing (CH4)', T[T.regime == 'CH4-bearing'].burnall_onsite.isna().sum())
