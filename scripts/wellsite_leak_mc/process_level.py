"""Process-level outputs for the wellsite-leak rerun.

usage: process_level.py OUTDIR
Reads every work/<kind>_<config>/mcs/results and writes, keyed by config, source (manuscript/fill) and trial:
  trial_year_emissions_by_process_gas_category.csv.gz  t/d, nonzero rows
  trial_year_energy_use_by_process.csv.gz              mmbtu/d by process, nonzero rows
  trial_year_energy_use_by_process_carrier.csv.gz      mmbtu/d by process and carrier, nonzero rows
  trial_year_onsite_electricity_tail_gas.csv.gz        tail gas burned for onsite power (OPGEE electricity output)
  trial_year_ci_by_node.csv.gz                          g CO2e/MJ H2 (LHV) by node, plus energy_output (mmbtu/d)
  lifetime_trials.csv          per trial: inputs, 30-yr GHG, H2 emitted, fugitive GHG/H2, H2 produced, CI
  lifetime_ci_by_process_category.csv  per trial lifetime CI (kg CO2e/kg H2) by process x category (sums to CI)
  lifetime_energy_by_process.csv       per trial lifetime energy use by process (mmbtu) and share of site total
Runs used H2 GWP100 = 11.6 directly (tables/GWP.csv), so no GWP re-expression.
"""
import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from setup_mcs import CONFIGS, MCSIN

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
W = '/home/claude/rerun/work'
HANDOFF = '/mnt/project-files/Natural Hydrogen/scenarios/wellsite_leak_mc/handoff/results'
Y = [0, 2, 4, 7, 11, 16, 22, 29]; YY = np.arange(30)
CATS = ['Combustion', 'Land-use', 'Venting', 'Flaring', 'Fugitives', 'Embodied', 'Other']
MMBTU_MJ = 1055.056; H2_LHV = 120.21  # MJ/kg


def interp_log(s):
    """30-year sum from the 8 simulated years, log-linear (linear if any value <= 0)."""
    s = s.reindex(Y)
    if s.isna().any(): return np.nan
    if (s <= 0).any(): return np.interp(YY, Y, s.values).sum()
    return np.exp(np.interp(YY, Y, np.log(s.values))).sum()


def interp_lin(df):
    """30-year sums of every column of a year-indexed frame, linear interpolation."""
    df = df.reindex(Y).fillna(0)
    return pd.Series({c: np.interp(YY, Y, df[c].values).sum() for c in df.columns})


def files(r, k):
    return [f for f in glob.glob(f'{r}/{k}_*.csv') if os.path.getsize(f) > 10]


def year(s):
    return s.str.rsplit('_Y', n=1).str[1].astype(int)


gas_l, en_l, ci_l, eo_l, ec_l, el_l = [], [], [], [], [], []
for kind in ['rerun', 'new']:
    for cfg in CONFIGS:
        r = f'{W}/{kind}_{cfg}/mcs/results'
        if kind == 'new': r = f'{HANDOFF}/new_{cfg}'   # fill trials run by the energy-source thread
        if not files(r, 'gases'): continue
        tag = dict(config=cfg, source='manuscript' if kind == 'rerun' else 'fill')
        g = pd.concat(pd.read_csv(f, skiprows=[1]) for f in files(r, 'gases')).assign(**tag)
        gas_l.append(g)
        en_l.append(pd.concat(pd.read_csv(f) for f in files(r, 'energy_use')).assign(**tag))
        ci_l.append(pd.concat(pd.read_csv(f) for f in files(r, 'carbon_intensity')).assign(**tag))
        eo_l.append(pd.concat(pd.read_csv(f) for f in files(r, 'energy_output')).assign(**tag))
        ec_l.append(pd.concat(pd.read_csv(f) for f in files(r, 'energy_by_proc_by_carriers')).assign(**tag))
        el_l.append(pd.concat(pd.read_csv(f) for f in files(r, 'electricity')).assign(**tag))
gas = pd.concat(gas_l); en = pd.concat(en_l); ci = pd.concat(ci_l); eo = pd.concat(eo_l)
ec = pd.concat(ec_l); el = pd.concat(el_l)
for d in (gas, en, ci, eo, ec, el): d['year'] = year(d.field)
K = ['config', 'source', 'trial']

# ---- trial-year tables
gl = gas.melt(id_vars=K + ['year', 'process', 'gas'], value_vars=CATS, var_name='category', value_name='t_per_d')
gl['t_per_d'] = gl.t_per_d.astype(float); gl = gl[gl.t_per_d != 0]
gl.to_csv(f'{OUT}/trial_year_emissions_by_process_gas_category.csv.gz', index=False)
en = en[en.value.astype(float) != 0]
en.drop(columns=['field']).to_csv(f'{OUT}/trial_year_energy_use_by_process.csv.gz', index=False)
ec = ec[ec.value.astype(float) != 0]
ec.drop(columns=['field']).rename(columns={'energy': 'carrier'}).to_csv(f'{OUT}/trial_year_energy_use_by_process_carrier.csv.gz', index=False)
el.drop(columns=['field']).to_csv(f'{OUT}/trial_year_onsite_electricity_tail_gas.csv.gz', index=False)
cw = ci.pivot_table(index=K + ['year'], columns='node', values='CI').reset_index()
cw = cw.merge(eo[K + ['year', 'energy_output']], on=K + ['year'])
cw.to_csv(f'{OUT}/trial_year_ci_by_node.csv.gz', index=False)
print(len(gl), 'emission rows;', len(en), 'energy rows;', len(cw), 'trial-years', flush=True)

# ---- lifetime per trial
ghg = gl[gl.gas == 'GHG']; h2 = gl[gl.gas == 'H2']
eo_i = eo.set_index(K + ['year']).energy_output
tot = ghg.groupby(K + ['year']).t_per_d.sum(); h2t = h2.groupby(K + ['year']).t_per_d.sum()
fug = ghg[ghg.category == 'Fugitives'].groupby(K + ['year']).t_per_d.sum()
fugh2 = h2[h2.category == 'Fugitives'].groupby(K + ['year']).t_per_d.sum()
pc = ghg.groupby(K + ['year', 'process', 'category']).t_per_d.sum().unstack(['process', 'category'])
enp = en.assign(value=en.value.astype(float)).groupby(K + ['year', 'process']).value.sum().unstack('process')

rows, pcl, enl = [], [], []
idx = eo_i.index.droplevel('year').unique()
for key in idx:
    sel = lambda s: s.xs(key, level=K) if key in s.index.droplevel('year') else pd.Series(dtype=float)
    e = sel(eo_i); r = dict(zip(K, key), n_years=len(e))
    if not set(Y) <= set(e.index): rows.append(r); continue
    prod = interp_log(e) * MMBTU_MJ / H2_LHV / 1000          # t H2 x days
    G = interp_log(sel(tot).reindex(Y).fillna(0))
    r.update(GHG=G, H2=interp_log(sel(h2t).reindex(Y).fillna(0)), fug_GHG=interp_log(sel(fug).reindex(Y).fillna(0)),
             fug_H2=interp_log(sel(fugh2).reindex(Y).fillna(0)), H2_prod=prod, CI=G / prod)
    rows.append(r)
    # process x category split, scaled so it sums to the lifetime CI
    p = interp_lin(pc.xs(key, level=K).dropna(axis=1, how='all'))
    p.index = pd.MultiIndex.from_tuples(p.index, names=['process', 'category'])
    p = p / p.sum() * r['CI']
    pcl.append(p.rename('CI').reset_index().assign(**dict(zip(K, key))))
    q = interp_lin(enp.xs(key, level=K).dropna(axis=1, how='all'))
    enl.append(pd.DataFrame(dict(process=q.index, energy_mmbtu=q.values, share=q.values / q.sum())).assign(**dict(zip(K, key))))

lt = pd.DataFrame(rows)
inp = pd.read_csv('/mnt/project-files/Natural Hydrogen/scenarios/corrected_mc/fig3_trials_corrected.csv')
inp = inp.drop(columns=[c for c in ['n_years', 'GHG', 'H2', 'fug_GHG', 'fug_H2', 'H2_prod', 'CI', 'solved'] if c in inp])
lt = inp.merge(lt, on=K, how='left'); lt['solved'] = lt.CI.notna()
lt.to_csv(f'{OUT}/lifetime_trials.csv', index=False)
pd.concat(pcl)[K + ['process', 'category', 'CI']].query('CI != 0').to_csv(f'{OUT}/lifetime_ci_by_process_category.csv', index=False)
pd.concat(enl)[K + ['process', 'energy_mmbtu', 'share']].to_csv(f'{OUT}/lifetime_energy_by_process.csv', index=False)
print(lt.groupby('config').solved.agg(['sum', 'size']))
