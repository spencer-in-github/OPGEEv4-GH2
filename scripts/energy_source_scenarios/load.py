import pandas as pd, glob, os, re
H2_LHV=120.21
CONFIGS={'H2_rich_high_P_withGWP':'H2_simple_water_inj','H2_rich_low_P_withGWP':'H2_downhole_water_inj',
'CH4_rich_high_P_withGWP':'CH4_simple_water_inj','CH4_rich_low_P_withGWP':'CH4_downhole_water_inj',
'acid_dehyd_withGWP':'acid_dehydration_water_inj','acid_agr_withGWP':'acid_agr_water_inj'}
def lifetime(resdir):
    ci=pd.concat([pd.read_csv(f) for f in glob.glob(f'{resdir}/carbon_intensity_*.csv')])
    eo=pd.concat([pd.read_csv(f) for f in glob.glob(f'{resdir}/energy_output_*.csv')])
    ci=ci[ci.node=='TOTAL']
    m=ci.merge(eo[['field','trial','energy_output']],on=['field','trial'])
    m['w']=m.CI*m.energy_output
    g=m.groupby('trial').agg(w=('w','sum'),e=('energy_output','sum'),n=('field','count'))
    g['CI_kgkg']=g.w/g.e*H2_LHV/1000
    return g
if __name__=='__main__':
    for c in CONFIGS:
        g=lifetime(f'/home/claude/mcsin/{c}/mcs/results')
        g=g[g.n==30]
        print(c,len(g),round(g.CI_kgkg.mean(),2),g.CI_kgkg.quantile([.05,.95]).round(2).tolist())
