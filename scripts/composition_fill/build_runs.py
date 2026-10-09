import pandas as pd
from setup_mcs import build, CONFIGS, MCSIN
W = '/home/claude/work/fill'
d = pd.read_csv('fill_trials.csv')
order = ['CH4_rich_high_P_withGWP', 'CH4_rich_low_P_withGWP', 'acid_dehyd_withGWP', 'acid_agr_withGWP',
         'H2_rich_high_P_withGWP', 'H2_rich_low_P_withGWP']
jobs, idmap = [], []
for cfg in order:
    t = d[d.config == cfg].reset_index(drop=True)
    build(cfg, t, f'{W}/{cfg}')
    idmap.append(pd.DataFrame(dict(config=cfg, trial=range(len(t)), fill_id=t.fill_id)))
    for b, s in enumerate(range(0, len(t), 5)):
        jobs.append(f'{W}/{cfg} {CONFIGS[cfg]} {s}-{min(s + 4, len(t) - 1)} {b}')
# lifetime check of the late-year AGR mismatch: three manuscript AGR trials, all 30 years
m = pd.read_csv(f'{MCSIN}/acid_agr_withGWP/mcs/acid_agr_water_inj_Y0/trial_data.csv').iloc[[1, 2, 3]]
build('acid_agr_withGWP', m, f'{W}/check_agr')
jobs.insert(0, f'{W}/check_agr acid_agr_water_inj 0-2 0')
pd.concat(idmap).to_csv(f'{W}/trial_map.csv', index=False)
open(f'{W}/jobs.txt', 'w').write('\n'.join(jobs) + '\n')
print(len(jobs), 'jobs')
