"""R5: per-trial lifetime CI under each power source on the corrected model (branch jt3siv, H2 GWP100 11.6).

Base (onsite tail-gas power): 8 simulated years (0,2,4,7,11,16,22,29), log-linear interpolation to 30-yr sums
(as wellsite_leak_mc). manuscript + LHS fill trials come from wellsite_leak_mc; composition-fill trials
(source = compfill) were rerun here.
Imported power: one grid run per trial (EF 365 g/kWh) at years 0,4,11,29. Lifetime imported-power quantities =
base lifetime + (imported - base) evaluated on the same 4 years with the same interpolation, so interpolation
error largely cancels. CI is linear in the electricity EF, so renewable and diesel follow from the grid run.
Stage 3c. usage: python analyze_power_runs.py [OUTDIR, default data/power]
Needs the raw runs of 02_run_opgee/build_power_runs.py under RUNS/power and the base results in data/mc.
"""
import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import INPUTS, MC, POWER, RUNS
OUT = sys.argv[1] if len(sys.argv) > 1 else str(POWER); os.makedirs(OUT, exist_ok=True)
W = str(RUNS / 'power')
Y8 = [0, 2, 4, 7, 11, 16, 22, 29]; Y4 = [0, 4, 11, 29]; YY = np.arange(30)
MMBTU_MJ = 1055.056; H2_LHV = 120.21; GWP_H2 = 11.6
EF_RUN = 365.0
EF = {'grid': 365.0, 'renewable': 29.5, 'diesel': (78491 + 19559.27325) / 0.35 / 293.07107}
K = ['config', 'source', 'trial']


def interp_log(s, Y):
    s = s.reindex(Y)
    if s.isna().any(): return np.nan
    if (s <= 0).any(): return np.interp(YY, Y, s.values).sum()
    return np.exp(np.interp(YY, Y, np.log(s.values))).sum()


def files(r, k): return [f for f in glob.glob(f'{r}/{k}_*.csv') if os.path.getsize(f) > 10]


def read_runs(prefix):
    """Per trial-year GHG, H2 emitted, electricity CO2 (t/d) and H2 output (mmbtu/d) from work/<prefix>_<config>."""
    keys = pd.read_csv(f'{W}/run_keys.csv')
    out = []
    for d in sorted(glob.glob(f'{W}/{prefix}_*')):
        cfg = os.path.basename(d)[len(prefix) + 1:]; r = f'{d}/mcs/results'
        if not files(r, 'gases'): continue
        g = pd.concat(pd.read_csv(f, skiprows=[1]) for f in files(r, 'gases'))
        g['tot'] = g[['Combustion', 'Land-use', 'Venting', 'Flaring', 'Fugitives', 'Embodied', 'Other']].astype(float).sum(1)
        ghg = g[g.gas == 'GHG'].groupby(['trial', 'field']).tot.sum().rename('GHG')
        h2 = g[g.gas == 'H2'].groupby(['trial', 'field']).tot.sum().rename('H2')
        el = g[(g.gas == 'CO2') & (g.process == 'OnsiteElectricityGeneration')].groupby(['trial', 'field']).Other.sum().astype(float).rename('elec')
        eo = pd.concat(pd.read_csv(f) for f in files(r, 'energy_output')).set_index(['trial', 'field']).energy_output
        t = pd.concat([ghg, h2, el, eo], axis=1, join='inner').reset_index()
        t['year'] = t.field.str.rsplit('_Y', n=1).str[1].astype(int)
        run = {'fill': 'fill_onsite', 'ext': 'ext_grid'}[prefix]
        k = keys[(keys.config == cfg) & (keys.run == run)].rename(columns={'trial': 'tr'})
        t = t.merge(k, left_on='trial', right_on='trial_num').drop(columns=['trial', 'trial_num', 'run', 'field'])
        out.append(t.rename(columns={'tr': 'trial'}))
    return pd.concat(out)


def lifetime(ty, Y, tag):
    rows = []
    for key, g in ty.groupby(K):
        g = g.set_index('year')
        if not set(Y) <= set(g.index): continue
        prod = interp_log(g.energy_output, Y) * MMBTU_MJ / H2_LHV / 1000
        rows.append(dict(zip(K, key), **{f'CI_{tag}': interp_log(g.GHG, Y) / prod, f'h2_{tag}': interp_log(g.H2, Y) / prod,
                                         f'el_{tag}': interp_log(g.elec, Y) / prod if 'elec' in g else np.nan}))
    return pd.DataFrame(rows)


# ---- base trial-years: wellsite_leak_mc (manuscript + fill) and compfill reruns
wl = str(MC)
em = pd.read_csv(f'{wl}/trial_year_emissions_by_process_gas_category.csv.gz')
ghg = em[em.gas == 'GHG'].groupby(K + ['year']).t_per_d.sum().rename('GHG')
h2 = em[em.gas == 'H2'].groupby(K + ['year']).t_per_d.sum().rename('H2')
eo = pd.read_csv(f'{wl}/trial_year_ci_by_node.csv.gz', usecols=K + ['year', 'energy_output']).set_index(K + ['year']).energy_output
b = pd.concat([ghg, h2, eo], axis=1).dropna(subset=['energy_output']).fillna({'GHG': 0, 'H2': 0}).reset_index()
b['source'] = b.source.astype(str)
cf = read_runs('fill'); b = pd.concat([b, cf.drop(columns='elec')], ignore_index=True)
b8 = lifetime(b, Y8, 'b8'); b4 = lifetime(b, Y4, 'b4')
x = read_runs('ext'); e4 = lifetime(x, Y4, 'e4')

T = b8.merge(b4, on=K).merge(e4, on=K, how='left')
T['onsite'] = T.CI_b8
T['h2_onsite'] = T.h2_b8
T['kWh_per_kg'] = T.el_e4 / EF_RUN * 1000
T['h2_imported'] = T.h2_b8 + (T.h2_e4 - T.h2_b4)
T['ext_noelec'] = T.CI_b8 + (T.CI_e4 - T.el_e4 - T.CI_b4)
for s, ef in EF.items(): T[s] = T.ext_noelec + T.kWh_per_kg * ef / 1000
T['onsite_reg'] = T.onsite - GWP_H2 * T.h2_onsite
for s in EF: T[f'{s}_reg'] = T[s] - GWP_H2 * T.h2_imported
T['breakeven_EF'] = (T.onsite - T.ext_noelec) / T.kWh_per_kg * 1000

# ---- inputs
lt = pd.read_csv(f'{wl}/lifetime_trials.csv'); lt['source'] = lt.source.astype(str)
inp_cols = ['num_prod_wells', 'depth', 'gas_comp_H2', 'gas_comp_C1', 'gas_comp_CO2', 'gas_comp_H2S', 'gas_comp_N2', 'WGR',
            'GOR', 'WOR', 'slip_rate', 'PsaPreCompressor.suction_pressure', 'res_press', 'onsite_generation_waste_gas_reinjection']
c2 = pd.read_csv(INPUTS / 'composition_fill_trials.csv'); c2['source'] = 'compfill'; c2['trial'] = c2.fill_id
inp = pd.concat([lt[K + inp_cols], c2[K + inp_cols]], ignore_index=True)
T = inp.merge(T, on=K, how='right')
REG = {'H2_rich_high_P_withGWP': 'H2-rich', 'H2_rich_low_P_withGWP': 'H2-rich', 'CH4_rich_high_P_withGWP': 'CH4-bearing',
       'CH4_rich_low_P_withGWP': 'CH4-bearing', 'acid_dehyd_withGWP': 'Acid-bearing', 'acid_agr_withGWP': 'Acid-bearing'}
T['regime'] = T.config.map(REG)
T.to_csv(f'{OUT}/per_trial_ci_by_power_source.csv', index=False)
pd.read_csv(f'{W}/run_keys.csv').to_csv(f'{OUT}/run_keys.csv', index=False)
# check: wellsite_leak_mc CI reproduced for base trials
chk = T.merge(lt[K + ['CI']], on=K)
print('base check max |diff|', (chk.onsite - chk.CI).abs().max())
print(T.groupby(['config', 'source']).size().unstack())
print('imported runs missing:', T.kWh_per_kg.isna().sum())
