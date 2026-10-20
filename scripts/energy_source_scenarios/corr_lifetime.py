import pandas as pd, numpy as np, glob, os, sys
RUN_GWP=14.4; GWP=float(os.environ.get('H2GWP',RUN_GWP))   # runs used H2 GWP 14.4; GHG is re-expressed at GWP
Y=[0,2,4,7,11,16,22,29]; YY=np.arange(30); CATS=['Combustion','Land-use','Venting','Flaring','Fugitives','Embodied','Other']
def interp(s):
    s=s.reindex(Y)
    if s.isna().any() or (s<=0).any(): return np.nan if s.isna().any() else np.interp(YY,Y,s.values).sum()
    return np.exp(np.interp(YY,Y,np.log(s.values))).sum()
def load(w):
    R=f'{w}/mcs/results'; fs=lambda k:[f for f in glob.glob(f'{R}/{k}_*.csv') if os.path.getsize(f)>10]
    if not fs('gases'): return None
    g=pd.concat(pd.read_csv(f,skiprows=[1]) for f in fs('gases')); g=g[g.gas.isin(['GHG','H2'])]
    g['tot']=g[CATS].sum(1); g['year']=g.field.str.rsplit('_Y',n=1).str[1].astype(int)
    p=g.pivot_table(index=['trial','year'],columns='gas',values='tot',aggfunc='sum').fillna(0)
    fug=g[g.gas.isin(['GHG','H2'])].pivot_table(index=['trial','year'],columns='gas',values='Fugitives',aggfunc='sum').add_prefix('fug_').fillna(0)
    p['GHG']-=(RUN_GWP-GWP)*p['H2']; fug['fug_GHG']-=(RUN_GWP-GWP)*fug['fug_H2']
    o=pd.concat(pd.read_csv(f) for f in fs('energy_output')); o['year']=o.field.str.rsplit('_Y',n=1).str[1].astype(int)
    d=p.join(fug).join(o.set_index(['trial','year']).energy_output).reset_index()
    rows=[]
    for t,s in d.groupby('trial'):
        s=s.set_index('year')
        if not set(Y)<=set(s.index): rows.append(dict(trial=t,n_years=len(s))); continue
        r=dict(trial=t,n_years=len(s)); prod=interp(s.energy_output)*1055.056/120.21/1000   # t H2 (x days)
        for k in ['GHG','H2','fug_GHG','fug_H2']: r[k]=interp(s[k]) if k in s else 0.0
        r['H2_prod']=prod; r['CI']=r['GHG']/prod; rows.append(r)
    return pd.DataFrame(rows)
