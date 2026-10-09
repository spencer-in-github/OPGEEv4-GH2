import pandas as pd, glob, sys
from setup_mcs import CONFIGS
ms=pd.read_csv('/mnt/project-files/Natural Hydrogen/scenarios/manuscript_mc/manuscript_ci_by_node_trial_year.csv.gz')
base=sys.argv[1]; trmap={0:1,1:2}
for c in CONFIGS:
    f=glob.glob(f'{base}/{c}/mcs/results/carbon_intensity_*.csv')
    if not f: print(c,'no results'); continue
    ci=pd.concat(pd.read_csv(x) for x in f); ci=ci[ci.node=='TOTAL']
    ci['year']=ci.field.str.rsplit('_Y',n=1).str[1].astype(int); ci['mtrial']=ci.trial.map(trmap)
    m=ci.merge(ms[ms.config==c][['year','trial','TOTAL']],left_on=['year','mtrial'],right_on=['year','trial'])
    m['rel']=(m.CI/m.TOTAL-1)
    print(c, len(ci),'rows; max |rel diff|', round(m.rel.abs().max(),5), m[['year','mtrial','CI','TOTAL']].round(4).values.tolist()[:3])
