"""Build OPGEE MCS work dirs for R5: composition-fill trials (onsite) and external-grid runs for all trials.
Templates: wellsite_leak_mc fill work dirs (merged_model.xml from branch jt3siv setup, onsite_waste_gas)."""
import os, shutil, json
import pandas as pd
CONFIGS = {'H2_rich_high_P_withGWP': 'H2_simple_water_inj', 'H2_rich_low_P_withGWP': 'H2_downhole_water_inj',
           'CH4_rich_high_P_withGWP': 'CH4_simple_water_inj', 'CH4_rich_low_P_withGWP': 'CH4_downhole_water_inj',
           'acid_dehyd_withGWP': 'acid_dehydration_water_inj', 'acid_agr_withGWP': 'acid_agr_water_inj'}
TPL = '/home/claude/rerun/work'
W = '/home/claude/r5/work'
PF = '/mnt/project-files/Natural Hydrogen/scenarios'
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
lt = pd.read_csv(f'{PF}/wellsite_leak_mc/lifetime_trials.csv')
cf = pd.read_csv(f'{PF}/composition_fill/composition_fill_trials.csv')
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
pd.concat(keys).to_csv('/home/claude/r5/run_keys.csv', index=False)
jobs.sort(key=lambda j: j[0])
open('/home/claude/r5/jobs.txt', 'w').write('\n'.join(j[1] for j in jobs) + '\n')
print(len(jobs), sum(j[0] == 0 for j in jobs))
