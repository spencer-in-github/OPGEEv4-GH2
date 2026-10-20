"""Energy-source lifetime CI on the wellsite-leak-corrected model (H2 GWP 11.6).

Grid runs: high-pressure configs (H2/CH4 simple water injection, no downhole pump) on commit 4b66a2b
(wellsite leaks booked on Separation); pumped configs on daf4de8, which 4b66a2b leaves unchanged.
Runs used H2 GWP 14.4 and are re-expressed at 11.6 (GHG' = GHG - 2.8 x H2).
Base (onsite tail gas) = full MC rerun per-trial lifetime CI (BASE env, default wellsite_leak_mc/lifetime_trials.csv).
H2-rich trials sampled with burn-all tail gas (option 0) were also run with all tail gas reinjected, under onsite and
grid power; the 'reinject' columns use those runs so every trial compares power sources with the same tail-gas fate.
"""
import pandas as pd, numpy as np, glob, os, sys
from corr_lifetime import interp, Y, CATS, RUN_GWP
from load import CONFIGS
GWP=11.6; EF_RUN=365.0; EF_GRID=365.0; EF_RENEW=29.5
EF_DIESEL=(78491+19559.27325)/0.35/293.07107
HP=['H2_rich_high_P_withGWP','CH4_rich_high_P_withGWP']
BASE=os.environ.get('BASE','/mnt/project-files/Natural Hydrogen/scenarios/wellsite_leak_mc/lifetime_trials.csv')
OLD='/home/claude/es/out500/per_trial_ci_by_electricity_source.csv'
REGIME={c:('H2-rich' if c.startswith('H2') else 'CH4-bearing' if c.startswith('CH4') else 'Acid-bearing') for c in CONFIGS}
LABEL={'acid_dehyd_withGWP':'Acid, dehydration+PSA','acid_agr_withGWP':'Acid, amine AGR'}
def root(cfg): return '/home/claude/work_patch' if cfg in HP else '/home/claude/work_corr'
def run(cfg,sub):
    R=f'{root(cfg)}/{cfg}/{sub}/mcs/results'
    fs=lambda k:[f for f in glob.glob(f'{R}/{k}_*.csv') if os.path.getsize(f)>10]
    if not fs('gases'): return None
    g=pd.concat(pd.read_csv(f,header=[0,1]) for f in fs('gases')); g.columns=[c[0] for c in g.columns]
    g['year']=g.field.str.rsplit('_Y',n=1).str[1].astype(int)
    tot=g[g.gas.isin(['GHG','H2'])].assign(tot=lambda d:d[CATS].sum(1)).pivot_table(index=['trial','year'],columns='gas',values='tot',aggfunc='sum').fillna(0)
    el=g[(g.process=='OnsiteElectricityGeneration')&(g.gas=='CO2')].groupby(['trial','year']).Other.sum().rename('elec')
    o=pd.concat(pd.read_csv(f) for f in fs('energy_output')); o['year']=o.field.str.rsplit('_Y',n=1).str[1].astype(int)
    d=tot.join(el).join(o.set_index(['trial','year']).energy_output).fillna({'elec':0}).reset_index()
    d['GHG']-=(RUN_GWP-GWP)*d['H2']; d['noelec']=d.GHG-d.elec
    rows=[]
    for t,s in d.groupby('trial'):
        s=s.set_index('year')
        if not set(Y)<=set(s.index): continue
        prod=interp(s.energy_output)*1055.056/120.21/1000
        rows.append(dict(trial=t,prod=prod,noelec=interp(s.noelec),elec=interp(s.elec),GHG=interp(s.GHG)))
    r=pd.DataFrame(rows).dropna()
    r['ext_noelec']=r.noelec/r['prod']; r['kWh_per_kg']=r.elec/r['prod']/EF_RUN*1000; r['CI']=r.GHG/r['prod']
    r['config']=cfg; return r[['config','trial','ext_noelec','kWh_per_kg','CI']]
def scen(T):
    for s,ef in [('grid',EF_GRID),('renewable',EF_RENEW),('diesel',EF_DIESEL)]: T[s]=T.ext_noelec+T.kWh_per_kg*ef/1000
    T['breakeven_EF']=(T.onsite-T.ext_noelec)/T.kWh_per_kg*1000; return T
def summarize(T,path):
    S=['onsite','renewable','grid','diesel']; rows=[]
    H2=T[T.regime=='H2-rich']
    split=[(f"H2-rich ({o})",g) for o,g in H2.groupby('tailgas_disposal',sort=False)]
    for key,g in list(T.groupby('config',sort=False))+split+list(T.groupby('regime',sort=False))+[('All',T)]:
        for s in S:
            v=g[s]
            rows.append(dict(group=LABEL.get(key,key),scenario=s,n=len(v),mean=v.mean(),p5=v.quantile(.05),p50=v.median(),p95=v.quantile(.95),
                             P_le_045=(v<=0.45).mean(),P_le_4=(v<=4.0).mean(),kWh_per_kg_mean=g.kWh_per_kg.mean(),breakeven_EF_median=g.breakeven_EF.median()))
    R=pd.DataFrame(rows); R.to_csv(path,index=False); return R
if __name__=='__main__':
    out=sys.argv[1]; os.makedirs(out,exist_ok=True)
    b=pd.read_csv(BASE)
    if 'source' in b: b=b[b.source=='manuscript']
    b=b[b.solved==True].rename(columns={'CI':'onsite'})[['config','trial','onsite','onsite_generation_waste_gas_reinjection']]
    G=pd.concat([run(c,'grid') for c in CONFIGS]).drop(columns='CI')
    T=G.merge(b,on=['config','trial'],how='inner')
    T['regime']=T.config.map(REGIME)
    T['tailgas_disposal']=T.onsite_generation_waste_gas_reinjection.fillna(1).map({1:'reinject surplus',0:'burn all'})
    T=T.merge(pd.read_csv(OLD)[['config','trial','tailgas_EF']],on=['config','trial'],how='left')
    T=scen(T); T.to_csv(f'{out}/per_trial_ci_sampled_tailgas_fate.csv',index=False)
    R1=summarize(T,f'{out}/summary_sampled_tailgas_fate.csv')
    # all-reinject variant: replace burn-all H2 trials by their reinjection runs (onsite and grid)
    rows=[]
    for c in ['H2_rich_high_P_withGWP','H2_rich_low_P_withGWP']:
        g=run(c,'grid_reinj'); o=run(c,'onsite_reinj')
        m=g.drop(columns='CI').merge(o[['trial','CI']].rename(columns={'CI':'onsite'}),on='trial'); m['config']=c; rows.append(m)
    RJ=pd.concat(rows)
    keep=T[T.tailgas_disposal!='burn all']
    burn=T[T.tailgas_disposal=='burn all'][['config','trial','regime','tailgas_EF']].merge(RJ,on=['config','trial'])
    burn['tailgas_disposal']='reinject (rerun)'
    A=scen(pd.concat([keep,burn],ignore_index=True)); A.to_csv(f'{out}/per_trial_ci_all_reinject.csv',index=False)
    R2=summarize(A,f'{out}/summary_all_reinject.csv')
    pd.set_option('display.width',250)
    for name,R in [('SAMPLED FATE',R1),('ALL REINJECT',R2)]:
        print(name); print(R.pivot_table(index='group',columns='scenario',values='mean',sort=False)[['onsite','renewable','grid','diesel']].round(2).to_string())
        print(R[R.scenario.isin(['onsite','renewable'])].pivot_table(index='group',columns='scenario',values='P_le_045',sort=False).round(2).to_string())
        print(R.groupby('group',sort=False)[['n','breakeven_EF_median']].first().round(0).to_string())
