"""Lifetime CI per trial under each electricity source, paired with the manuscript Monte Carlo trials.

Full 30-year lifetime CI = manuscript full-lifetime CI + (scenario - manuscript) difference evaluated
on 7 sampled production years, weighted by each year block's H2 output.
Renewable / diesel / any grid EF follow exactly from the grid run because, with an external source,
the physics are identical and only the per-kWh emission factor differs.
"""
import pandas as pd, numpy as np, glob, sys, os
from load import CONFIGS, H2_LHV
from yearsub import read, year_of, lifetime_sub

SAMPLE_YEARS=[0,2,5,9,14,20,27]
EF_RUN=410.0     # grid EF the external-supply runs were executed at
EF_GRID=365.0; EF_RENEW=29.5
MMBTU_KWH=293.07107
EF_DIESEL=(78491+19559.27325)/0.35/MMBTU_KWH   # g CO2e per kWh delivered
MS='/home/claude/mcsin'; WK='/home/claude/work'
REGIME={'H2_rich_high_P_withGWP':'H2-rich','H2_rich_low_P_withGWP':'H2-rich',
        'CH4_rich_high_P_withGWP':'CH4-bearing','CH4_rich_low_P_withGWP':'CH4-bearing',
        'acid_dehyd_withGWP':'Acid-bearing','acid_agr_withGWP':'Acid-bearing'}
LABEL={'H2_rich_high_P_withGWP':'H2-rich, high P','H2_rich_low_P_withGWP':'H2-rich, low P',
       'CH4_rich_high_P_withGWP':'CH4-bearing, high P','CH4_rich_low_P_withGWP':'CH4-bearing, low P',
       'acid_dehyd_withGWP':'Acid, dehydration+PSA','acid_agr_withGWP':'Acid, amine AGR'}

def total_ci(resdir):
    ci=read(resdir,'carbon_intensity'); ci=ci[ci.node=='TOTAL'].copy(); ci['year']=ci.field.map(year_of)
    return ci
def elec_ci(resdir):
    """g/MJ of purchased-electricity emissions at the grid EF, per trial-year."""
    g=pd.concat([pd.read_csv(f,header=[0,1]) for f in glob.glob(f'{resdir}/gases_*.csv')])
    g.columns=[c[0] for c in g.columns]
    g=g[(g.process=='OnsiteElectricityGeneration')&(g.gas=='CO2')][['field','trial','Other']]
    eo=read(resdir,'energy_output')[['field','trial','energy_output']]
    m=g.merge(eo,on=['field','trial'])
    # tonne/day over mmbtu/day -> g/MJ
    m['CI']=m.Other*1e6/(m.energy_output*1055.056)
    m['year']=m.field.map(year_of)
    return m[['trial','year','CI']]

GEN_EFF=0.40   # onsite tail-gas generator efficiency in OnsiteElectricityGeneration
def tailgas_ef(resdir):
    """g CO2/kWh of onsite electricity from burning tail gas, per trial (burned-energy weighted over years)."""
    e=pd.concat([pd.read_csv(f) for f in glob.glob(f'{resdir}/electricity_*.csv')])
    r=pd.to_numeric(e.waste_emission_rate_g_MJ,errors='coerce'); w=pd.to_numeric(e.burned_waste_gas_energy_mmbtu_d,errors='coerce')
    d=pd.DataFrame({'trial':e.trial,'x':r*w,'w':w}).dropna()
    g=d.groupby('trial').sum()
    return (g.x/g.w*3.6/GEN_EFF).rename('tailgas_EF')

def config_table(cfg):
    msr=f'{MS}/{cfg}/mcs/results'
    ms=total_ci(msr); eo=read(msr,'energy_output'); eo['year']=eo.field.map(year_of)
    full=ms.merge(eo[['trial','year','energy_output']],on=['trial','year'])
    gf=full.assign(x=full.CI*full.energy_output).groupby('trial').agg(x=('x','sum'),w=('energy_output','sum'),n=('year','count'))
    gf=gf[gf.n==30]; ms_full=(gf.x/gf.w*H2_LHV/1000).rename('ms_full')
    sub=lambda ci: lifetime_sub(ci[ci.year.isin(SAMPLE_YEARS)],eo,SAMPLE_YEARS).CI_kgkg
    ms_sub=sub(ms).rename('ms_sub')
    gr=f'{WK}/{cfg}/grid/mcs/results'
    grid_sub=sub(total_ci(gr)).rename('grid_sub')
    el_sub=sub(elec_ci(gr)).rename('elec_grid_sub')       # kg CO2e/kg H2 from grid electricity at 410 g/kWh
    br=f'{WK}/{cfg}/onsite_waste_gas/mcs/results'
    base_sub=sub(total_ci(br)).rename('base_sub') if glob.glob(f'{br}/carbon_intensity_*.csv') else ms_sub.rename('base_sub')
    t=pd.concat([ms_full,ms_sub,base_sub,grid_sub,el_sub],axis=1,join='inner')
    t=t.join(tailgas_ef(msr))
    t['onsite']=t.ms_full+(t.base_sub-t.ms_sub)
    t['grid_run']=t.onsite+(t.grid_sub-t.base_sub)
    t['kWh_per_kg']=t.elec_grid_sub/EF_RUN*1000
    t['ext_noelec']=t.grid_run-t.elec_grid_sub      # CI with zero-carbon electricity
    t['grid']=t.ext_noelec+t.kWh_per_kg*EF_GRID/1000
    t['renewable']=t.ext_noelec+t.kWh_per_kg*EF_RENEW/1000
    t['diesel']=t.ext_noelec+t.kWh_per_kg*EF_DIESEL/1000
    t['breakeven_EF']=(t.onsite-t.ext_noelec)/t.kWh_per_kg*1000
    t['config']=cfg; t['regime']=REGIME[cfg]
    td=pd.read_csv(f'{MS}/{cfg}/mcs/{CONFIGS[cfg]}_Y0/trial_data.csv')
    col='onsite_generation_waste_gas_reinjection'
    opt=td.set_index('trial_num')[col] if col in td.columns else pd.Series(1,index=td.trial_num)
    t['tailgas_disposal']=t.index.map(opt).map({1:'reinject surplus',0:'burn all'})
    return t.reset_index()

if __name__=='__main__':
    out=sys.argv[1] if len(sys.argv)>1 else '/home/claude/es/out'
    os.makedirs(out,exist_ok=True)
    T=pd.concat([config_table(c) for c in CONFIGS])
    if os.environ.get('MAX_TRIAL'): T=T[T.trial<int(os.environ['MAX_TRIAL'])]
    T.to_csv(f'{out}/per_trial_ci_by_electricity_source.csv',index=False)
    S=['onsite','renewable','grid','diesel']
    rows=[]
    H2=T[T.regime=='H2-rich']
    split=[(f"H2-rich ({o})",g) for o,g in H2.groupby('tailgas_disposal',sort=False)]
    for key,g in list(T.groupby('config',sort=False))+split+list(T.groupby('regime',sort=False))+[('All',T)]:
        for s in S:
            v=g[s]
            rows.append(dict(group=LABEL.get(key,key),scenario=s,n=len(v),mean=v.mean(),p5=v.quantile(.05),p50=v.median(),p95=v.quantile(.95),
                             P_le_045=(v<=0.45).mean(),P_le_4=(v<=4.0).mean(),kWh_per_kg_mean=g.kWh_per_kg.mean(),breakeven_EF_median=g.breakeven_EF.median()))
    R=pd.DataFrame(rows); R.to_csv(f'{out}/summary_by_electricity_source.csv',index=False)
    pd.set_option('display.width',250); print(R.round(3).to_string())
