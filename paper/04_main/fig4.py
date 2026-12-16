import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
basis=sys.argv[1] if len(sys.argv)>1 else 'regulatory'
R=pd.read_csv(OUTDIR / 'power' / 'r4_pqualify.csv'); r=R[R.basis==basis]; rc=R[R.basis=='climate']
cols=[('US 45V top tier','US 45V\ntop tier\n0.45','PER'),('Australia','Australia\n0.6','no'),('India','India\n2.0','no'),('UK','UK\n2.4','no'),('EU','EU\n3.38','yes'),('US/Korea/Canada cut-off','US, Korea,\nCanada\n4.0','PER')]
groups=['Hydrogen-rich','Methane-bearing','Acid, dehydration–PSA','Acid, amine AGR','All']
pw=['onsite','renewable','grid','diesel']; pwl={'onsite':'Onsite tail gas','renewable':'Renewable','grid':'Grid (US avg)','diesel':'Diesel'}
blue=LinearSegmentedColormap.from_list('b',['#f4f8fd','#cde2fb','#86b6ef','#3987e5','#1c5cab','#0d366b'])
grey=LinearSegmentedColormap.from_list('g',['#fafafa','#ebebe9','#d6d6d3','#bdbdb9'])
nrow=len(groups)*len(pw); gap=0.5
fig,ax=plt.subplots(figsize=(7.2,8.8))
y=0; yt=[]; ytl=[]; gy=[]
for g in groups:
  gy.append((y,g))
  for p in pw:
    row=r[(r.group==g)&(r.power==p)].iloc[0]
    for j,(c,_,el) in enumerate(cols):
      v=row[c]; cm=grey if el=='no' else blue
      ax.add_patch(Rectangle((j,y),1,1,facecolor=cm(v/100),edgecolor='white',lw=2))
      if el=='no': ax.add_patch(Rectangle((j,y),1,1,fill=False,hatch='///',edgecolor='#ffffff',lw=0,alpha=0.7,zorder=1))
      txt='<1' if 0<v<0.5 else f'{v:.0f}'
      dark = v>55
      tc='white' if (dark and el!='no') else ('#666' if el=='no' else '#222')
      if basis=='regulatory':
        vc=rc[(rc.group==g)&(rc.power==p)].iloc[0][c]
        tcc='<1' if 0<vc<0.5 else f'{vc:.0f}'
        ax.text(j+.5,y+.42,txt,ha='center',va='center',fontsize=8.5,color=tc,zorder=3)
        ax.text(j+.5,y+.78,tcc,ha='center',va='center',fontsize=5.5,color=tc,alpha=0.85,zorder=3)
      else:
        ax.text(j+.5,y+.5,txt,ha='center',va='center',fontsize=8.5,color=tc,zorder=3)
    yt.append(y+.5); ytl.append(pwl[p]); y+=1
  y+=gap
ax.set_xlim(0,len(cols)); ax.set_ylim(y-gap,0)
ax.set_yticks(yt); ax.set_yticklabels(ytl,fontsize=8.5)
for y0,g in gy:
  ax.text(-1.55,y0+2,g if g!='All' else 'All developments',rotation=90,ha='center',va='center',fontsize=9,fontweight='bold')
ax.xaxis.tick_top(); ax.set_xticks(np.arange(len(cols))+.5)
ax.set_xticklabels([l for _,l,_ in cols],fontsize=8.5)
for j,(_,_,el) in enumerate(cols):
  m={'no':'not eligible','PER':'US: needs PER','yes':'eligible'}[el]
  ax.text(j+.5,y-gap+0.55,m,ha='center',va='top',fontsize=7.5,color='#555',style='italic')
ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
ttl={'regulatory':'regulatory CI (no H$_2$ leakage, no embodied);\nsmall number: climate-complete CI (with H$_2$ leakage, GWP$_{100}$ 11.6)','climate':'climate-complete CI (H$_2$ GWP$_{100}$ 11.6)'}[basis]
ax.set_title(f'Probability of qualifying (%), {ttl}\nthresholds in kgCO$_2$eq/kgH$_2$',fontsize=9.5,pad=58,loc='left',x=-0.3)
plt.subplots_adjust(left=0.27,right=0.98,top=0.835,bottom=0.06)
out=str(FIG / f'fig4_pqualify_{basis}')
plt.savefig(out+'.png',dpi=300); plt.savefig(out+'.pdf')
