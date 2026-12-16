"""Supplementary Fig. 2: eGRID2023 subregions by delivered emission factor, coloured by USGS prospectivity, with median break-even EFs.
Run regional_grid.py and subregion_prospectivity.py first."""
import pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import EXTERNAL as DATA, OUT as OUTROOT, FIG, POWER, MC
OUT = OUTROOT / 'si'; OUT.mkdir(parents=True, exist_ok=True)
d=pd.read_csv(OUTROOT / 'power' / 'per_trial_r3r4.csv')  # full set, 5,186 trials
t=pd.read_csv(DATA / 'egrid2023_subregion_ef.csv')
pros={'SPNO':'Kansas (Nemaha)','MROW':'Rift core: NE, IA, MN; Williston ND','SPSO':'S. Oklahoma','ERCT':'N. Texas','RFCM':'Michigan','MROE':'Michigan UP / WI','SRMW':'S. Illinois (Reelfoot)','SRTV':'W. Kentucky','AZNM':'Four Corners AZ/NM','NWPP':'Four Corners UT','RMPA':'Four Corners CO','CAMX':'Central CA coast','SRVC':'Coastal NC','RFCE':'MD, DE, S. NJ'}
mid={'SPNO','MROW','SPSO','RFCM','MROE','SRMW','SRTV'}
fig,b=plt.subplots(1,1,figsize=(9,6.2)); a=plt.figure().add_subplot()  # former panel a (CI vs EF) is drawn on an unused axis and discarded
x=np.linspace(0,800,200)
s=d[d.regime=='CH4-bearing']
BE={'CH4':s.breakeven_EF.median(),'H2':d[(d.regime=='H2-rich')&(d.fate=='reinject')].breakeven_EF.median(),'dehyd':d[d.config=='acid_dehyd_withGWP'].breakeven_EF.median(),'agr':d[d.config=='acid_agr_withGWP'].breakeven_EF.median()}
print(len(s),BE)
def ci(f): return [ (s.ext_noelec+s.kWh_per_kg*((f*29.5+(1-f)*e)/1000)).mean() for e in x]
a.plot(x,ci(0),color='#1f4e9c',lw=2,label='Import all power from grid')
a.plot(x,ci(0.5),color='#1f4e9c',lw=2,ls='--',label='50% renewable (29.5 gCO₂eq/kWh) / 50% grid')
a.plot(x,ci(0.75),color='#1f4e9c',lw=2,ls=':',label='75% renewable (29.5 gCO₂eq/kWh) / 25% grid')
a.axhline(s.onsite.mean(),color='#b5452b',lw=2,label=f'Onsite tail-gas power, reinject rest ({s.onsite.mean():.2f} kgCO₂eq/kgH₂)')
a.axhline(s.renewable.mean(),color='#2e8b57',lw=2,label=f'100% renewable ({s.renewable.mean():.2f} kgCO₂eq/kgH₂)')
a.axvline(BE['CH4'],color='0.5',lw=1); a.text(BE['CH4']+3,2.85,f"Methane-bearing break-even\n{BE['CH4']:.0f} gCO₂eq/kWh",fontsize=8,color='0.3',va='top')
a.set_ylabel('Mean CI, methane-bearing\n(kgCO₂eq/kgH₂)'); a.set_ylim(0,3.1); a.legend(fontsize=8,frameon=False,loc='upper left')
a.set_title('a  Methane-bearing developments: CI against imported-electricity emission factor (all tail gas reinjected)',loc='left',fontsize=10)
a.tick_params(labelbottom=True); a.set_xlabel('Imported electricity emission factor (gCO₂eq/kWh)')
a.grid(alpha=.25)
t=t[t['sub']!='US'].sort_values('EF').reset_index(drop=True)
# USGS prospectivity per subregion (Gelman et al. 2025 combined score), from grid_full_set/subregion_prospectivity.py
z=pd.read_csv(OUT / 'subregion_prospectivity.csv').set_index('sub')
t=t[t['sub'].isin(z.index)].reset_index(drop=True)
CL=[(0,0.4,'#c7e9c0','< 0.40'),(0.4,0.5,'#74c476','0.40–0.50'),(0.5,0.6,'#31a354','0.50–0.60'),(0.6,1,'#00441b','≥ 0.60')]
def cls(m): return next(c for c in CL if c[0]<=m<c[1])
def sz(sh): return 25+3.2*sh   # marker area grows with share of subregion area in the national top quintile
for i,r in t.iterrows():
  p=r['sub'] in pros; q=z.loc[r['sub']]
  b.plot([0,r.EF],[i,i],color='0.9',lw=1,zorder=0)
  b.scatter(r.EF,i,s=sz(q.shq5),color=cls(q['mean'])[2],zorder=3,edgecolor='0.25',lw=0.6)
  b.annotate(r['sub']+('  '+pros[r['sub']] if p else ''),(r.EF,i),xytext=(np.sqrt(sz(q.shq5))/2+4,0),textcoords='offset points',va='center',fontsize=8,color='0.1' if p else '0.5',fontweight='bold' if p else 'normal')
b.axvline(BE['H2'],color='0.5',lw=1,ls='--'); b.text(BE['H2']+3,len(t)+1.6,f"Hydrogen-rich break-even {BE['H2']:.0f} gCO₂eq/kWh",fontsize=8,color='0.3',va='center')
b.axvline(BE['CH4'],color='0.5',lw=1); b.text(BE['CH4']+3,len(t)+0.8,f"Methane-bearing break-even {BE['CH4']:.0f} gCO₂eq/kWh",fontsize=8,color='0.3',va='center')
b.axvline(365,color='0.75',lw=1,ls=':'); b.text(368,len(t)+0.0,'US average 365 gCO₂eq/kWh',fontsize=8,color='0.5',va='center')
b.axvline(BE['agr'],color='#7a4fa0',lw=1,ls='-.'); b.text(BE['agr']+5,len(t)+2.4,f"Acid, amine AGR break-even {BE['agr']:.0f} gCO₂eq/kWh",fontsize=8,color='#7a4fa0',va='center')
b.axvline(BE['dehyd'],color='#7a4fa0',lw=1,ls='-.'); b.text(BE['dehyd']-5,len(t)+2.4,f"Acid, dehydration–PSA break-even {BE['dehyd']:.0f} gCO₂eq/kWh",fontsize=8,color='#7a4fa0',va='center',ha='right')
b.set_yticks([]); b.set_ylim(-1.0,len(t)+2.8); b.set_xlim(0,800)
b.set_xlabel('eGRID2023 subregion emission factor, delivered (gCO₂eq/kWh)')
b.set_title('eGRID subregions shaded by USGS hydrogen prospectivity; bold = serves a named high-prospectivity area',loc='left',fontsize=10)
from matplotlib.lines import Line2D
h1=[Line2D([],[],marker='o',ls='',ms=8,mfc=c,mec='0.25',mew=0.6,label=l) for _,_,c,l in CL]
h2=[b.scatter([],[],s=sz(v),color='white',edgecolor='0.25',lw=0.6,label=f'{v}%') for v in (10,40,80)]
l1=b.legend(handles=h1,title='Mean USGS prospectivity score\n(dimensionless, 0–1)',fontsize=8,title_fontsize=8,frameon=False,loc='lower right',bbox_to_anchor=(1.0,0.0),alignment='left')
b.add_artist(l1)
b.legend(handles=h2,title='Share of subregion area in\nnational top 20% of scores (%)',fontsize=8,title_fontsize=8,frameon=False,loc='lower right',bbox_to_anchor=(1.0,0.25),labelspacing=1.1,alignment='left')
for ax in (b,):
  for sp in ('top','right'): ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(FIG / 'figS2_grid_prospectivity.png',dpi=200); fig.savefig(FIG / 'figS2_grid_prospectivity.pdf')
