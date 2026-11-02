"""Stage 3d. Material balance: 30-year stream flows (t x days) per solved trial, stream, phase and component, from the
raw OPGEE stream outputs (RUNS/work/<kind>_<config>/mcs/results/streams_*.csv).
usage: python material_balance.py  -> data/mc/trial_material_balance.csv.gz (input to 06_si/supplementary_data_1.py)"""
import glob, os, sys
import numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, RUNS, CONFIGS

Y = [0, 2, 4, 7, 11, 16, 22, 29]; YY = np.arange(30)


def one(f):
    s = pd.read_csv(f, usecols=['field', 'stream', 'phase', 'component', 'value', 'units', 'trial'])
    s = s[s.units == 'metric_ton / day']; s['year'] = s.field.str.rsplit('_Y', n=1).str[1].astype(int)
    s['value'] = s.value.astype(float)
    return s.groupby(['trial', 'year', 'stream', 'phase', 'component']).value.sum().reset_index()


if __name__ == '__main__':
    jobs = []
    for c in CONFIGS:
        for src, kind in [('manuscript', 'rerun'), ('fill', 'new')]:
            for f in glob.glob(f'{RUNS}/work/{kind}_{c}/mcs/results/streams_*.csv'):
                if os.path.getsize(f) > 10: jobs.append((c, src, f))
    with Pool(8) as p: res = p.map(one, [j[2] for j in jobs])
    df = pd.concat([r.assign(config=j[0], source=j[1]) for j, r in zip(jobs, res)])
    lt = pd.read_csv(MC / 'lifetime_trials.csv'); lt = lt[lt.solved == True][['config', 'source', 'trial', 'H2_prod']]
    df = df.merge(lt, on=['config', 'source', 'trial'])
    w = df.pivot_table(index=['config', 'source', 'trial', 'stream', 'phase', 'component', 'H2_prod'], columns='year',
                       values='value', aggfunc='sum').reindex(columns=Y).fillna(0)
    tot = np.array([np.interp(YY, Y, r).sum() for r in w.values])
    out = w.index.to_frame(index=False); out['t_x_days_30yr'] = tot
    out.to_csv(MC / 'trial_material_balance.csv.gz', index=False)
    print(len(out))
