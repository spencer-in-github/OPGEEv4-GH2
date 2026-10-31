"""Stage 2a: build the OPGEE Monte Carlo run directories for the 6,000 base-case trials (onsite tail-gas power)
and write the job list. Trials: the 3,000 manuscript MCS draws (inputs/mcs/<config>/trial_data_Y0.csv) and the
3,000 Latin-hypercube draws (inputs/mcs/<config>/new_trials.csv, from 01_sample/sample_lhs_trials.py).
Each job runs 20 trials at simulated years 0, 2, 4, 7, 11, 16, 22 and 29.

usage: python build_all.py      -> RUNS/work/{rerun,new}_<config>/ and RUNS/jobs.txt
"""
import pandas as pd
from setup_mcs import build, CONFIGS, MCSIN, RUNS
B = 20; jobs = []
for kind in ['rerun', 'new']:
    for c, a in CONFIGS.items():
        if kind == 'rerun': t = pd.read_csv(MCSIN / c / 'trial_data_Y0.csv').drop(columns='trial_num')
        else: t = pd.read_csv(MCSIN / c / 'new_trials.csv')
        w = RUNS / 'work' / f'{kind}_{c}'; build(c, t, str(w))
        for i, s in enumerate(range(0, len(t), B)): jobs.append(f'{w} {a} {s}-{min(s+B,len(t))-1} {i} 0,2,4,7,11,16,22,29')
(RUNS / 'jobs.txt').write_text('\n'.join(jobs) + '\n'); print(len(jobs), 'jobs written to', RUNS / 'jobs.txt')
