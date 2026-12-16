"""Stage 2b: build the imported-power runs. Two sets per configuration:
  fill_<config>: the composition-fill trials (inputs/composition_fill_trials.csv) with onsite tail-gas power at the
                 8 base years, adding coverage of composition space for the maps and the surrogate;
  ext_<config>:  every solved base trial plus the composition-fill trials with all electricity imported from the grid,
                 at years 0, 4, 11 and 29. Renewable and diesel cases follow from this run because CI is linear in the
                 emission factor (03_process_runs/analyze_power_runs.py).
Templates are the fill run directories written by build_all.py (run that first).

usage: python build_power_runs.py   -> RUNS/power/{fill,ext}_<config>/, RUNS/power/run_keys.csv, RUNS/power/jobs.txt
"""
import os, shutil, json
import pandas as pd
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import INPUTS, MC, RUNS, CONFIGS
TPL = str(RUNS / 'work')
W = str(RUNS / 'power')
Y_BASE = [0, 2, 4, 7, 11, 16, 22, 29]; Y_EXT = [0, 4, 11, 29]
B = 20

def build(cfg, t0, workdir, source):
    a = CONFIGS[cfg]; tpl = f'{TPL}/new_{cfg}/mcs'; out = f'{workdir}/mcs'
    if os.path.exists(workdir): shutil.rmtree(workdir)
    os.makedirs(out)
    meta = json.load(open(f'{tpl}/metadata.json')); meta['trials'] = len(t0)
    json.dump(meta, open(f'{out}/metadata.json', 'w'), indent=2)
    cols = list(pd.read_csv(f'{tpl}/{a}_Y0/trial_data.csv', nrows=1).columns)
    t0 = t0.reset_index(drop=True).copy(); t0['trial_num'] = range(len(t0))
    for y in range(30):
        os.makedirs(f'{out}/{a}_Y{y}')
        t = t0.copy(); t['GOR'] = t0.GOR * 0.9 ** y; t['WOR'] = t0.WOR * 0.9 ** y
        t[cols].to_csv(f'{out}/{a}_Y{y}/trial_data.csv', index=False)
    x = open(f'{tpl}/merged_model.xml').read()
    on = '<A name="electricity_source">onsite_waste_gas</A>'
    assert x.count(on) == 30
    if source == 'grid': x = x.replace(on, '<A name="electricity_source">grid</A>')
    open(f'{out}/merged_model.xml', 'w').write(x)
    return t0

jobs = []; keys = []
lt = pd.read_csv(MC / 'lifetime_trials.csv')
cf = pd.read_csv(INPUTS / 'composition_fill_trials.csv')
for cfg, a in CONFIGS.items():
    f = cf[cf.config == cfg].copy(); f['source'] = 'compfill'; f['trial'] = f.fill_id
    f = f.drop(columns=['n_years', 'lifetime_CI_kgCO2e_per_kgH2'])
    w = f'{W}/fill_{cfg}'; t = build(cfg, f, w, 'onsite')
    keys.append(t[['trial_num', 'source', 'trial']].assign(config=cfg, run='fill_onsite'))
    for s in range(0, len(t), B): jobs.append((0, f'{w} {a} {s}-{min(s+B,len(t))-1} {s//B} ' + ','.join(map(str, Y_BASE))))
    e = pd.concat([lt[(lt.config == cfg) & lt.solved], f], ignore_index=True)
    w = f'{W}/ext_{cfg}'; t = build(cfg, e, w, 'grid')
    keys.append(t[['trial_num', 'source', 'trial']].assign(config=cfg, run='ext_grid'))
    for s in range(0, len(t), B): jobs.append((1, f'{w} {a} {s}-{min(s+B,len(t))-1} {s//B} ' + ','.join(map(str, Y_EXT))))
pd.concat(keys).to_csv(f'{W}/run_keys.csv', index=False)
jobs.sort(key=lambda j: j[0])
open(f'{W}/jobs.txt', 'w').write('\n'.join(j[1] for j in jobs) + '\n')
print(len(jobs), sum(j[0] == 0 for j in jobs))
