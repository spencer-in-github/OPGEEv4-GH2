import pandas as pd
from setup_mcs import build, CONFIGS
W = '/home/claude/work/fill2'
d = pd.read_csv('fill_trials_pass2.csv')
jobs, idmap = [], []
for cfg in ['acid_agr_withGWP', 'acid_dehyd_withGWP', 'H2_rich_high_P_withGWP', 'H2_rich_low_P_withGWP']:
    t = d[d.config == cfg].reset_index(drop=True)
    build(cfg, t, f'{W}/{cfg}')
    idmap.append(pd.DataFrame(dict(config=cfg, trial=range(len(t)), fill_id=t.fill_id)))
    step = 2 if cfg.startswith('acid') else 5
    for b, s in enumerate(range(0, len(t), step)):
        jobs.append(f'{W}/{cfg} {CONFIGS[cfg]} {s}-{min(s + step - 1, len(t) - 1)} {b}')
pd.concat(idmap).to_csv(f'{W}/trial_map.csv', index=False)
open(f'{W}/jobs.txt', 'w').write('\n'.join(jobs) + '\n'); print(len(jobs))
