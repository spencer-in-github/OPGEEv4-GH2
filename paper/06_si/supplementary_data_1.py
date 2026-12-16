"""Supplementary Data 1: Monte Carlo inputs and results workbook (README sheet describes each sheet).
usage: python supplementary_data_1.py  -> outputs/Supplementary_Data_1.xlsx
Needs data/mc (03_process_runs) including trial_material_balance.csv.gz and outputs/mc_summary (summarize.py)."""
import numpy as np, pandas as pd
from lxml import etree
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, INPUTS, OUT as OUTROOT
B=str(MC); S=str(MC); SUM=str(OUTROOT / 'mc_summary')
OUT=str(OUTROOT / 'Supplementary_Data_1.xlsx')
Y=[0,2,4,7,11,16,22,29]; YY=np.arange(30); MJ=1055.056; GWP_H2=11.6
# manuscript numbering (R1): (1) H2 high P (2) H2 low P (3) CH4 high P (4) CH4 low P (5) acid amine AGR (6) acid dehydration-PSA
CFG={'H2_rich_high_P_withGWP':(1,'H2-rich, high pressure','H2-rich','High (no pump)','Compression + PSA','H2_simple_water_inj'),
     'H2_rich_low_P_withGWP':(2,'H2-rich, low pressure','H2-rich','Low (downhole pump)','Compression + PSA','H2_downhole_water_inj'),
     'CH4_rich_high_P_withGWP':(3,'CH4-bearing, high pressure','CH4-bearing','High (no pump)','Compression + PSA','CH4_simple_water_inj'),
     'CH4_rich_low_P_withGWP':(4,'CH4-bearing, low pressure','CH4-bearing','Low (downhole pump)','Compression + PSA','CH4_downhole_water_inj'),
     'acid_agr_withGWP':(5,'Acid-bearing, amine AGR','Acid-bearing','Low (downhole pump)','Amine AGR + compression + PSA; acid gas reinjected','acid_agr_water_inj'),
     'acid_dehyd_withGWP':(6,'Acid-bearing, dehydration-PSA','Acid-bearing','Low (downhole pump)','Dehydration + compression + PSA; acid gas to tail-gas generator','acid_dehydration_water_inj')}
def lab(c): return f'({CFG[c][0]}) {CFG[c][1]}'
order=sorted(CFG,key=lambda c:CFG[c][0])
K=['config','source','trial']
lt=pd.read_csv(f'{B}/lifetime_trials.csv')
lt['configuration']=lt.config.map(lab); lt['config_no']=lt.config.map(lambda c:CFG[c][0])
sol=lt[lt.solved==True].copy()
sol['CI_regulatory']=(sol.GHG-GWP_H2*sol.H2)/sol.H2_prod
sol['CI_H2_leak_share']=1-sol.CI_regulatory/sol.CI
key=sol[K+['H2_prod']]
def cfgsort(df,col='config'):
    df=df.copy(); df.insert(0,'configuration',df[col].map(lab)); df['_o']=df[col].map(lambda c:CFG[c][0])
    return df.sort_values(['_o']+[c for c in df.columns if c not in ('_o','configuration',col)][:0]).drop(columns=['_o',col])

# ---------- S1 design
des=[]
for c in order:
    n,name,reg,pr,surf,an=CFG[c]; g=lt[lt.config==c]
    des.append(dict(config_no=n,configuration=name,regime=reg,reservoir_pressure=pr,surface_processing=surf,
        power_supply='Onsite generator burning PSA tail gas (i)',tail_gas_surplus='Reinjected' if reg!='H2-rich' else 'Reinjected (option 1) or burned without recovery (option 0), sampled',
        OPGEE_analysis=an,trials_random=int((g.source=='manuscript').sum()),trials_LHS=int((g.source=='fill').sum()),
        solved_random=int(g[g.source=='manuscript'].solved.sum()),solved_LHS=int(g[g.source=='fill'].solved.sum()),solved_total=int(g.solved.sum())))
des=pd.DataFrame(des)

# ---------- S2 input summary
P={'num_prod_wells':('Number of production wells','count'),'depth':('Reservoir depth','ft'),
   'res_press':('Reservoir pressure (sampled only in low-pressure configurations)','psia'),
   'gas_comp_H2':('H2 in raw gas','mol%'),'gas_comp_C1':('CH4 in raw gas','mol%'),'gas_comp_CO2':('CO2 in raw gas','mol%'),
   'gas_comp_H2S':('H2S in raw gas','mol%'),'gas_comp_N2':('N2 in raw gas (balance to 100%)','mol%'),
   'GOR':('Gas-to-oil ratio, year 1 (declines 10%/yr)','scf/bbl'),'WOR':('Water-to-oil ratio, year 1 (declines 10%/yr)','bbl/bbl'),
   'WGR':('Water-to-gas ratio (constant; LHS trials only, implied for random trials)','bbl/MMscf'),
   'water_y1':('Water production, year 1 (WOR x 0.1 bbl/d nominal oil x 365 d)','bbl/yr'),
   'slip_rate':('PSA hydrogen slip to tail gas','fraction'),
   'PsaPreCompressor.suction_pressure':('PSA pre-compressor suction pressure','psia'),
   'onsite_generation_waste_gas_reinjection':('Tail-gas surplus handling (1 = reinject, 0 = burn without recovery)','binary')}
rows=[]
for c in order:
    g=lt[lt.config==c]
    for p,(d,u) in P.items():
        v=g[p].dropna()
        if v.empty: continue
        const=v.nunique()==1
        dist='Fixed' if const else ('Bernoulli (0/1)' if set(v.unique())<={0,1} else 'Uniform (Methods Table 1)')
        if p=='gas_comp_N2': dist='Balance (100% minus other components)'
        if p in('GOR','WOR','water_y1') and not const: dist='Derived / sampled; see Methods'
        if p=='res_press' and not const: dist='Derived: sampled pressure gradient x depth'
        if p=='onsite_generation_waste_gas_reinjection' and not const: dist='Random set: burned below 65 mol% H2; LHS set: Bernoulli, p = 0.3 burned (SI Note 3)'
        rows.append(dict(config_no=CFG[c][0],configuration=CFG[c][1],parameter=p,description=d,unit=u,distribution=dist,N=len(v),
            min=v.min(),P5=v.quantile(.05),median=v.median(),mean=v.mean(),P95=v.quantile(.95),max=v.max(),
            share_equal_1=(v==1).mean() if dist.startswith('Bernoulli') else np.nan))
inp=pd.DataFrame(rows)

# ---------- S3 fixed settings
fx={}
for c in order:
    t=etree.parse(str(INPUTS / 'mcs' / c / 'merged_model.xml'))
    f=[f for f in t.getroot().iter('Field') if f.get('name','').endswith('_Y0')][0]
    fx[lab(c)]={a.get('name'):a.text for a in f.findall('A') if a.get('name')!='name'}
    fx[lab(c)]['electricity_source']='onsite_waste_gas'
fixed=pd.DataFrame(fx); fixed.index.name='attribute'
fixed.insert(0,'note',['Overridden per trial by sampled value (see S2)' if a in P else 'Fixed' for a in fixed.index])
fixed=fixed.reset_index()

# ---------- S5 CI summary
def stats(x,r):
    q=lambda p:x.CI.quantile(p)
    d=dict(N=len(x),mean=x.CI.mean(),SD=x.CI.std(),P5=q(.05),P25=q(.25),median=q(.5),P75=q(.75),P95=q(.95),max=x.CI.max(),
        mean_regulatory_no_H2_leak=x.CI_regulatory.mean(),mean_combustion=np.nan)
    for t in [0.45,0.6,1,1.5,2,2.4,2.5,3,4]: d[f'P(CI<={t})']=(x.CI<=t).mean()
    return {**r,**d}
cs=[stats(sol[sol.config==c],dict(level='Configuration',set=lab(c))) for c in order]
grp={'H2-rich (1-2)':['H2_rich_high_P_withGWP','H2_rich_low_P_withGWP'],'CH4-bearing (3-4)':['CH4_rich_high_P_withGWP','CH4_rich_low_P_withGWP'],
     'Acid-bearing (5-6)':['acid_agr_withGWP','acid_dehyd_withGWP']}
cs+=[stats(sol[sol.config.isin(v)],dict(level='Composition regime',set=k)) for k,v in grp.items()]
cs.append(stats(sol,dict(level='All',set='All configurations')))
ci=pd.DataFrame(cs).drop(columns='mean_combustion')

# ---------- S6 energy by process (30-yr)
le=pd.read_csv(f'{B}/lifetime_energy_by_process.csv').merge(key,on=K)
le['MJ_per_kgH2']=le.energy_mmbtu*MJ/(le.H2_prod*1000)
le['avg_mmbtu_per_d']=le.energy_mmbtu/30
full=le.pivot_table(index=K,columns='process',values=['MJ_per_kgH2','share','avg_mmbtu_per_d'],fill_value=0).stack(level=1,future_stack=True).reset_index()
en=full.groupby(['config','process']).agg(mean_30yr_avg_energy_mmbtu_per_d=('avg_mmbtu_per_d','mean'),
    mean_MJ_per_kgH2=('MJ_per_kgH2','mean'),median_MJ_per_kgH2=('MJ_per_kgH2','median'),mean_share_of_site_energy=('share','mean')).reset_index()
en=en[en.mean_MJ_per_kgH2>0]
en['_o']=en.config.map(lambda c:CFG[c][0]); en=en.sort_values(['_o','mean_MJ_per_kgH2'],ascending=[True,False]).drop(columns='_o')
en.insert(0,'configuration',en.config.map(lab)); en=en.drop(columns='config')
# by carrier
ec=pd.read_csv(f'{B}/trial_year_energy_use_by_process_carrier.csv.gz')
w=ec.pivot_table(index=K+['process','carrier'],columns='year',values='value',aggfunc='sum').reindex(columns=Y).fillna(0)
f=w.index.to_frame(index=False); f['tot']=[np.interp(YY,Y,r).sum() for r in w.values]
f=f.merge(key,on=K); f['MJ_per_kgH2']=f.tot*MJ/(f.H2_prod*1000)
f=f.pivot_table(index=K,columns=['process','carrier'],values='MJ_per_kgH2',fill_value=0).stack(level=[0,1],future_stack=True).rename('v').reset_index()
car=f.groupby(['config','process','carrier']).v.mean().rename('mean_MJ_per_kgH2').reset_index().query('mean_MJ_per_kgH2>0')
car['_o']=car.config.map(lambda c:CFG[c][0]); car=car.sort_values(['_o','process','carrier']).drop(columns='_o')
car.insert(0,'configuration',car.config.map(lab)); car=car.drop(columns='config')

# ---------- S7 material balance
mb=pd.read_csv(f'{S}/trial_material_balance.csv.gz')
mb['kg_per_kgH2']=mb.t_x_days_30yr/mb.H2_prod; mb['avg_t_per_d']=mb.t_x_days_30yr/30
idx=['config','stream','phase','component']
# zero-fill missing trial rows within config
ntr=key.groupby('config').size()
agg=mb.groupby(idx).agg(s_kg=('kg_per_kgH2','sum'),s_t=('avg_t_per_d','sum')).reset_index()
agg['mean_30yr_avg_t_per_d']=agg.s_t/agg.config.map(ntr); agg['mean_kg_per_kgH2_product']=agg.s_kg/agg.config.map(ntr)
agg=agg.drop(columns=['s_kg','s_t']); agg=agg[agg.mean_30yr_avg_t_per_d.abs()>1e-9]
agg[['source_process','destination_process']]=agg.stream.str.split(' => ',expand=True).reindex(columns=[0,1])
agg['_o']=agg.config.map(lambda c:CFG[c][0]); agg=agg.sort_values(['_o','stream','phase','component']).drop(columns='_o')
agg.insert(0,'configuration',agg.config.map(lab)); matbal=agg.drop(columns='config')[['configuration','stream','source_process','destination_process','phase','component','mean_30yr_avg_t_per_d','mean_kg_per_kgH2_product']]
tot=agg.groupby(['configuration','stream']).agg(total_t_per_d=('mean_30yr_avg_t_per_d','sum'),total_kg_per_kgH2=('mean_kg_per_kgH2_product','sum')).reset_index()

# ---------- S8 emissions by process x category (GHG, CI units)
pc=pd.read_csv(f'{SUM}/breakdown_by_config_process_category.csv')
pc['_o']=pc.config.map(lambda c:CFG[c][0]); pc=pc.sort_values(['_o','mean_CI'],ascending=[True,False]).drop(columns='_o')
pc.insert(0,'configuration',pc.config.map(lab)); pc=pc.drop(columns='config').rename(columns={'mean_CI':'mean_kgCO2eq_per_kgH2'})
cat=pd.read_csv(f'{SUM}/breakdown_by_config_category.csv'); cat.insert(0,'configuration',cat.config.map(lab))
cat['_o']=cat.config.map(lambda c:CFG[c][0]); cat=cat.sort_values('_o').drop(columns=['_o','config'])
# by gas (mass)
em=pd.read_csv(f'{B}/trial_year_emissions_by_process_gas_category.csv.gz')
w=em.pivot_table(index=K+['process','gas','category'],columns='year',values='t_per_d',aggfunc='sum').reindex(columns=Y).fillna(0)
f=w.index.to_frame(index=False); f['tot']=[np.interp(YY,Y,r).sum() for r in w.values]
f=f.merge(key,on=K); f['kg_per_kgH2']=f.tot/f.H2_prod
gs=f.groupby(['config','process','gas','category']).kg_per_kgH2.sum().reset_index()
gs['mean_kg_gas_per_kgH2']=gs.kg_per_kgH2/gs.config.map(ntr); gs=gs.drop(columns='kg_per_kgH2')
gs['_o']=gs.config.map(lambda c:CFG[c][0]); gs=gs.sort_values(['_o','process','gas','category']).drop(columns='_o')
gs.insert(0,'configuration',gs.config.map(lab)); gs=gs.drop(columns='config')
gs['gas']=gs.gas.replace({'GHG':'GHG (kgCO2eq, H2 at GWP100 11.6)'})

# ---------- S9 trial inputs + results
tr_cols=['config_no','configuration','source','trial','solved','n_years']+[p for p in P]+['regime','impurity']
tri=lt[[c for c in tr_cols if c in lt]].sort_values(['config_no','source','trial'])
res=sol[['config_no','configuration','source','trial','GHG','H2','fug_GHG','fug_H2','H2_prod','CI','CI_regulatory','CI_H2_leak_share']].copy()
res=res.rename(columns={'GHG':'GHG_30yr_t_x_d','H2':'H2_emitted_30yr_t_x_d','fug_GHG':'fugitive_GHG_30yr_t_x_d','fug_H2':'fugitive_H2_30yr_t_x_d',
    'H2_prod':'H2_product_30yr_t_x_d','CI':'CI_climate_complete_kgCO2eq_per_kgH2','CI_regulatory':'CI_regulatory_no_H2_leak_kgCO2eq_per_kgH2'})
e_site=le.groupby(K).agg(site_energy_MJ_per_kgH2=('MJ_per_kgH2','sum')).reset_index()
res=res.merge(sol[K][['source','trial']].assign(config=sol.config).merge(e_site,on=K)[['source','trial','config','site_energy_MJ_per_kgH2']].assign(config_no=lambda d:d.config.map(lambda c:CFG[c][0])).drop(columns='config'),on=['config_no','source','trial'],how='left')
lpc=pd.read_csv(f'{B}/lifetime_ci_by_process_category.csv')
wide=lpc.pivot_table(index=K,columns=['process','category'],values='CI',fill_value=0); wide.columns=[f'{p} | {c}' for p,c in wide.columns]
wide=wide.reset_index(); wide.insert(0,'config_no',wide.config.map(lambda c:CFG[c][0])); wide=wide.drop(columns='config').sort_values(['config_no','source','trial'])

readme=[["Supplementary Data: Monte Carlo simulations of natural hydrogen developments",""],
["Model","OPGEEv4-GH2 (this repository; model version described in paper/README.md): per-trial component leak rates, wellsite leaks booked on the separator without a downhole pump, H2 GWP100 = 11.6."],
["Boundary","Cradle-to-gate (exploration, drilling, production, surface processing, purification). Embodied emissions are not included in these runs; Supplementary Note 8 estimates them separately."],
["Power supply","All runs here use onsite generation from PSA tail gas (power source 1). Results with grid, renewable and diesel power are in Supplementary Data 2."],
["Lifetime","30-year field life. Years 0, 2, 4, 7, 11, 16, 22, 29 simulated; other years interpolated. CI = 30-yr GHG / 30-yr H2 product (log-linear interpolation, as in the manuscript). Process, gas, energy and stream breakdowns use linear interpolation, so their sums can differ slightly from CI; S8 process x category values are scaled to sum to CI."],
["Units","CI in kgCO2eq/kgH2 (H2 LHV 120.21 MJ/kg). Energy in MJ per kg H2 product, or mmbtu/d averaged over 30 years. Mass flows in t/d averaged over 30 years, or kg per kg H2 product. 't x d' = sum of daily rates over the 30 years."],
["Averaging","Configuration values are means over solved trials (unsolved trials excluded; a process absent in a trial counts as zero)."],
["Trials","Per configuration: 500 random-sampled (source = manuscript) + 500 Latin-hypercube (source = fill) trials; 5,186 of 6,000 solved."],
["Numbering","Configurations numbered as in the manuscript: (1) H2-rich high P, (2) H2-rich low P, (3) CH4-bearing high P, (4) CH4-bearing low P, (5) acid-bearing amine AGR, (6) acid-bearing dehydration-PSA."],
["Climate-complete vs regulatory CI","Climate-complete includes H2 leakage at GWP100 11.6 (Sand et al. 2023). Regulatory CI excludes H2 leakage: (GHG - 11.6 x H2 emitted) / H2 product."],
["Notes","S2 gives statistics of the sampled values; the sampling distributions are defined in main-text Table 1 and Supplementary Table 5, and composition closure in Supplementary Note 3. Two random-sampling hydrogen-rich trials have slightly negative N2 (-0.054 and -0.027 mol%; Supplementary Note 3)."],
["",""],["Sheet","Contents"],
["S1_Design","Configurations, processing, sampling design and solved counts"],
["S2_Input_summary","Statistics of every sampled input by configuration"],
["S3_Fixed_settings","Fixed OPGEE field settings per configuration (year-1 template)"],
["S4_CI_summary","CI statistics and probabilities of meeting thresholds, by configuration, regime and overall"],
["S5_Energy_by_process","30-yr average energy use by process"],
["S5b_Energy_by_carrier","30-yr average energy use by process and carrier"],
["S6_Material_balance","30-yr average stream flows by component"],
["S6b_Stream_totals","30-yr average total mass per stream"],
["S7_Emissions_category","Mean CI by emission category"],
["S8_Emissions_process","Mean CI by process x emission category (sums to CI)"],
["S9_Emissions_by_gas","Mean emitted mass of each gas by process and category"],
["S10_Trial_inputs","Every trial's sampled inputs and solved flag"],
["S11_Trial_results","Every solved trial's 30-yr totals and CI"],
["S12_Trial_process_CI","Every solved trial's CI by process x category"]]
sheets=[('README',pd.DataFrame(readme,columns=['Item','Description'])),('S1_Design',des),('S2_Input_summary',inp),('S3_Fixed_settings',fixed),
 ('S4_CI_summary',ci),('S5_Energy_by_process',en),('S5b_Energy_by_carrier',car),('S6_Material_balance',matbal),('S6b_Stream_totals',tot),
 ('S7_Emissions_category',cat),('S8_Emissions_process',pc),('S9_Emissions_by_gas',gs),('S10_Trial_inputs',tri),('S11_Trial_results',res),('S12_Trial_process_CI',wide)]
from openpyxl.styles import Font, PatternFill, Alignment
with pd.ExcelWriter(OUT,engine='openpyxl') as xw:
    for n,d in sheets:
        d.to_excel(xw,sheet_name=n,index=False)
        ws=xw.sheets[n]; ws.freeze_panes='A2'
        for cell in ws[1]: cell.font=Font(bold=True); cell.fill=PatternFill('solid',fgColor='DDE7F0'); cell.alignment=Alignment(wrap_text=True,vertical='top')
        for i,col in enumerate(d.columns,1):
            L=max([len(str(col))]+[len(str(v)) for v in d[col].head(200)])
            ws.column_dimensions[ws.cell(1,i).column_letter].width=min(max(10,L+2),60 if n!='README' else 120)
        if n!='README':
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    if isinstance(cell.value,float): cell.number_format='0.000' if abs(cell.value)<1000 else '#,##0'
    xw.sheets['README']['A1'].font=Font(bold=True,size=13)
for n,d in sheets: print(n,d.shape)
