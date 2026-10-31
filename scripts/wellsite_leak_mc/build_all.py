import pandas as pd
from setup_mcs import build, CONFIGS, MCSIN
from sample_new import CFGS
B=20; jobs=[]
for kind in ['rerun','new']:
    for c in CFGS:
        a=CONFIGS[c]
        if kind=='rerun': t=pd.read_csv(f'{MCSIN}/{c}/mcs/{a}_Y0/trial_data.csv').drop(columns='trial_num')
        else: t=pd.read_csv(f'new_trials_{c}.csv')
        w=f'/home/claude/rerun/work/{kind}_{c}'; build(c,t,w)
        for i,s in enumerate(range(0,len(t),B)): jobs.append(f'{w} {a} {s}-{min(s+B,len(t))-1} {i} 0,2,4,7,11,16,22,29')
open('jobs.txt','w').write('\n'.join(jobs)+'\n'); print(len(jobs))
