"""Per-process outputs for the composition-fill trials (same layout as manuscript_ci_by_node_trial_year)."""
import glob, os, sys
import numpy as np, pandas as pd
H2_LHV = 120.21
OUT = sys.argv[1]
ok = lambda pat: [x for x in glob.glob(pat) if os.path.getsize(x) > 2]
ci_l, eo_l, gas_l, en_l = [], [], [], []
for w in ['/home/claude/work/fill', '/home/claude/work/fill2']:
    tm = pd.read_csv(f'{w}/trial_map.csv')
    for cfg in tm.config.unique():
        r = f'{w}/{cfg}/mcs/results'; m = tm[tm.config == cfg][['trial', 'fill_id']]
        def rd(kind, **kw):
            f = ok(f'{r}/{kind}_*.csv')
            return pd.concat(pd.read_csv(x, **kw) for x in f).merge(m, on='trial').drop(columns='trial').assign(config=cfg) if f else None
        ci_l.append(rd('carbon_intensity')); eo_l.append(rd('energy_output')); en_l.append(rd('energy_use'))
        g = rd('gases', skiprows=[1]); gas_l.append(g)
ci = pd.concat(ci_l); eo = pd.concat(eo_l); gas = pd.concat(gas_l); en = pd.concat(en_l)
yr = lambda s: s.str.rsplit('_Y', n=1).str[1].astype(int)
ci['year'] = yr(ci.field); eo['year'] = yr(eo.field)
w = ci.pivot_table(index=['config', 'fill_id', 'field', 'year'], columns='node', values='CI').reset_index()
w = w.merge(eo[['fill_id', 'field', 'energy_output']], on=['fill_id', 'field'])
w.to_csv(f'{OUT}/fill_ci_by_node_trial_year.csv.gz', index=False)
# lifetime per node (kg CO2e/kg H2), production weighted, trials with all 30 years
n = w.groupby('fill_id').year.transform('count'); w30 = w[n == 30]
nodes = [c for c in ci.node.unique()]
lt = w30.groupby(['config', 'fill_id']).apply(lambda d: pd.Series({k: np.nansum(d[k].fillna(0) * d.energy_output) / d.energy_output.sum() * H2_LHV / 1000 for k in nodes})).reset_index()
lt = lt[['config', 'fill_id', 'TOTAL'] + sorted(k for k in nodes if k != 'TOTAL' and lt[k].abs().sum() > 0)]
lt.to_csv(f'{OUT}/fill_lifetime_ci_by_node.csv', index=False)
# emissions by process, gas and category (t/d), nonzero only
gas['year'] = yr(gas.field)
cats = ['Combustion', 'Land-use', 'Venting', 'Flaring', 'Fugitives', 'Embodied', 'Other']
gl = gas.melt(id_vars=['config', 'fill_id', 'field', 'year', 'process', 'gas'], value_vars=cats, var_name='category', value_name='t_per_d')
gl = gl[gl.t_per_d.astype(float) != 0]
gl.to_csv(f'{OUT}/fill_emissions_by_process_gas_category_trial_year.csv.gz', index=False)
en['year'] = yr(en.field); en = en[en.value != 0]
en.rename(columns={'value': 'energy_use', 'unit': 'units'}).to_csv(f'{OUT}/fill_energy_use_by_process_trial_year.csv.gz', index=False)
chk = pd.read_csv('out_final/composition_fill_trials.csv').set_index('fill_id').lifetime_CI_kgCO2e_per_kgH2
print('lifetime TOTAL vs summary max abs diff:', (lt.set_index('fill_id').TOTAL - chk.reindex(lt.fill_id).values).abs().max())
print(len(w), 'trial-years;', len(lt), 'lifetime trials;', len(gl), 'gas rows;', len(en), 'energy rows')
