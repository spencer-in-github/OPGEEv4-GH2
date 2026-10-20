import os
import pandas as pd, numpy as np, sys, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analyze import LABEL, EF_GRID, EF_RENEW, EF_DIESEL
out=sys.argv[1] if len(sys.argv)>1 else '/home/claude/es/out'
T=pd.read_csv(f'{out}/per_trial_ci_by_electricity_source.csv')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.edgecolor':'#52514e','axes.labelcolor':'#0b0b0b','xtick.color':'#52514e','ytick.color':'#52514e'})
SC=['onsite','renewable','grid','diesel']
NAME={'onsite':'Onsite tail-gas to electricity','renewable':f'Average renewable electricity ({EF_RENEW:g} g/kWh)',
      'grid':f'Average US grid electricity ({EF_GRID:.0f} g/kWh)','diesel':f'Diesel generator ({EF_DIESEL:.0f} g/kWh)'}
COL={'onsite':'#2a78d6','grid':'#eb6834','renewable':'#1baf7a','diesel':'#eda100'}
CFG=list(LABEL)
INK='#0b0b0b'; TG='#8a4fbf'; MUTED='#898781'; THR='#e34948'

# ---- Fig A: CI distribution by configuration and electricity source (H2-rich split by tail-gas disposal)
def panel(r):
    if r.regime=='H2-rich': return 'H2-rich, '+('reinject surplus' if r.tailgas_disposal=='reinject surplus' else 'burn all tail gas')
    if r.regime=='CH4-bearing': return 'CH4-bearing'+(', reinject surplus' if CH4B else '')
    return LABEL[r.config]
# Optional CH4 burn-all panel (per_trial_ch4_three_options.csv from burnall_ch4.py): all tail gas is combusted
# whatever powers the site, so imported power adds kWh_per_kg x EF on top of the onsite burn-all CI.
CH4B=os.environ.get('CH4_BURNALL')
T['panel']=T.apply(panel,axis=1)
PAN=['H2-rich, reinject surplus','H2-rich, burn all tail gas','CH4-bearing','Acid, dehydration+PSA','Acid, amine AGR']
if CH4B:
    B=pd.read_csv(CH4B)[['config','trial','burn_all']]
    c=T[T.regime=='CH4-bearing'].merge(B,on=['config','trial'])
    c['onsite']=c.ext_noelec=c.burn_all
    for s,ef in [('renewable',EF_RENEW),('grid',EF_GRID),('diesel',EF_DIESEL)]: c[s]=c.burn_all+c.kWh_per_kg*ef/1000
    c['panel']='CH4-bearing, burn all tail gas'; c['tailgas_disposal']='burn all'; c['breakeven_EF']=0.0
    T=pd.concat([T,c.drop(columns='burn_all')],ignore_index=True)
    PAN=['H2-rich, reinject surplus','H2-rich, burn all tail gas','CH4-bearing, reinject surplus','CH4-bearing, burn all tail gas','Acid, dehydration+PSA','Acid, amine AGR']
fig,ax=plt.subplots(figsize=(7.2 if len(PAN)<6 else 8.0,3.4))
w=0.19 if len(PAN)<6 else 0.18; LIN=os.environ.get('LINEAR')=='1'; YCAP=8.0
for i,s in enumerate(SC):
    for j,c in enumerate(PAN):
        v=T[T.panel==c][s]; x=j+(i-1.5)*(w+0.02)
        lo,hi,m,med=v.quantile(.05),v.quantile(.95),v.mean(),v.median()
        q1,q3=v.quantile(.25),v.quantile(.75)
        ax.plot([x,x],[lo,min(hi,YCAP) if LIN else hi],color=COL[s],lw=1.2,solid_capstyle='round',zorder=2)
        if LIN and hi>YCAP:
            ax.plot(x,YCAP,marker='^',ms=3.5,color=COL[s],zorder=2,clip_on=False)
            lab=f'{hi:.1f}'+(f'\nμ {m:.1f}' if m>YCAP else '')+(f'\nmed {med:.1f}' if med>YCAP else '')
            ax.text(x,YCAP+0.17,lab,ha='center',va='bottom',fontsize=5,color=INK,linespacing=1.1)
        q3d=min(q3,YCAP) if LIN else q3
        ax.add_patch(plt.Rectangle((x-w/2,q1),w,q3d-q1,facecolor=COL[s],edgecolor='white',lw=(0 if os.environ.get('LINEAR')=='1' else 1),zorder=3))
        if not (LIN and med>YCAP): ax.plot([x-w/2,x+w/2],[med,med],color='white',lw=1.2,zorder=4)
        if not (LIN and m>YCAP): ax.plot(x,m,'o',ms=3.2,mfc='white',mec=INK,mew=0.8,zorder=5)
for y,l in [(0.45,'0.45'),(4.0,'4.0')]:
    ax.axhline(y,color=THR,lw=0.8,ls=(0,(3,2)),zorder=1.5)
    ax.text(-0.72,y*1.04,f'{l}',color=THR,va='bottom',ha='left',fontsize=6.5)
for b in np.arange(0.5,len(PAN)-1,1): ax.axvline(b,color='#c9c8c3',lw=0.7,zorder=1)
ax.set_xlim(-0.75,len(PAN)-0.5)
ax.set_xticks(range(len(PAN))); ax.set_xticklabels([c.replace(', ','\n')+f'\n(N={(T.panel==c).sum()})' for c in PAN],fontsize=7)
for j,c in enumerate(PAN):
    tq=T[T.panel==c].tailgas_EF.quantile([.05,.5,.95]).values
    ax.text(j,0.985,f'Tail-gas EF\n{tq[1]:.0f} ({tq[0]:.0f}–{tq[2]:.0f}) g/kWh',transform=ax.get_xaxis_transform(),ha='center',va='top',fontsize=6,color=TG)
ax.set_ylabel('Carbon intensity (kg CO$_2$e/kg H$_2$)')
if LIN:
    ax.set_ylim(0,10.6); ax.set_yticks(range(0,9,1))
    ax.axhline(YCAP,color=MUTED,lw=0.6,zorder=1)
else: ax.set_yscale('log'); ax.set_ylim(top=60); ax.set_yticks([0.1,0.2,0.5,1,2,5,10,20]); ax.set_yticklabels(['0.1','0.2','0.5','1','2','5','10','20'])
ax.grid(axis='y',color='#e6e5e0',lw=0.6); ax.set_axisbelow(True)
h=[plt.Rectangle((0,0),1,1,fc=COL[s]) for s in SC]
ax.legend(h,[NAME[s] for s in SC],ncol=2,frameon=False,loc='upper left',fontsize=7,bbox_to_anchor=(0,1.18))
fig.text(0.99,0.01,'Box: 25th–75th percentile; line: 5th–95th; white bar: median; dot: mean. Dashed: 45V tiers.'+('\n▲ number: 95th percentile above axis.' if LIN else '')+' Tail-gas EF: CO$_2$ per kWh from burning tail gas onsite (median, 5th–95th).',ha='right',fontsize=6,color=MUTED)
fig.tight_layout(rect=(0,0.045 if LIN else 0.02,1,1)); sfx='_linear' if LIN else ''; fig.savefig(f'{out}/fig_energy_source_ci_by_config{sfx}.png',dpi=300); fig.savefig(f'{out}/fig_energy_source_ci_by_config{sfx}.pdf'); plt.close(fig)

# ---- Fig B: CI vs electricity emission factor (mean and 5-95% band), by configuration
EF=np.linspace(0,1000,101)
fig,axs=plt.subplots(2,3,figsize=(7.2,4.6))
if len(PAN)<6: axs.flat[-1].axis('off')
for ax,c in zip(axs.T.flat if len(PAN)==6 else axs.flat,PAN):
    g=T[T.panel==c]
    tq=g.tailgas_EF.quantile([.05,.5,.95]).values
    xmax=max(1050,tq[2]*1.08); EF=np.linspace(0,xmax,121)
    ax.axvspan(tq[0],tq[2],color=TG,alpha=0.13,lw=0,zorder=0)
    ax.axvline(tq[1],color=TG,lw=1.2,ls=(0,(4,2)),zorder=1)
    ax.text(tq[1],0.97,f' tail gas\n {tq[1]:.0f} ({tq[0]:.0f}–{tq[2]:.0f})',transform=ax.get_xaxis_transform(),color=TG,fontsize=6,va='top',ha='left')
    ax.set_xlim(-30,xmax)
    M=g.ext_noelec.values[:,None]+g.kWh_per_kg.values[:,None]*EF[None,:]/1000
    ax.fill_between(EF,np.percentile(M,5,0),np.percentile(M,95,0),color='#898781',alpha=0.18,lw=0)
    ax.plot(EF,M.mean(0),color=INK,lw=1.6)
    on=g.onsite; ax.axhspan(on.quantile(.05),on.quantile(.95),color=COL['onsite'],alpha=0.12,lw=0)
    ax.axhline(on.mean(),color=COL['onsite'],lw=1.4)
    for s,ef in [('renewable',EF_RENEW),('grid',EF_GRID),('diesel',EF_DIESEL)]:
        ax.plot(ef,g[s].mean(),'o',ms=5,color=COL[s],mec='white',mew=1,zorder=5)
    for y in (0.45,4.0): ax.axhline(y,color=THR,lw=0.7,ls=(0,(3,2)))
    ax.set_title(f"{c.replace('-bearing,',',')} (N={len(g)})",fontsize=8,loc='left',color=INK)
    ax.set_ylim(0,max(8,np.percentile(M,95,0).max()*1.05) if 'agr' not in c else None)
    ax.grid(color='#e6e5e0',lw=0.5)
XL=list(axs[1]) if len(PAN)==6 else list(axs[1][:2])+[axs[0][2]]
for ax in XL: ax.tick_params(labelbottom=True)
for ax in XL: ax.set_xlabel('Electricity EF (g CO$_2$e/kWh)')
for ax in axs[:,0]: ax.set_ylabel('CI (kg CO$_2$e/kg H$_2$)')
h=[plt.Line2D([],[],color=INK,lw=1.6),plt.Rectangle((0,0),1,1,fc='#898781',alpha=.3),plt.Line2D([],[],color=COL['onsite'],lw=1.4)]+\
  [plt.Line2D([],[],marker='o',ls='',color=COL[s],mec='white') for s in ['renewable','grid','diesel']]+\
  [plt.Line2D([],[],color=TG,lw=1.2,ls=(0,(4,2)))]
fig.legend(h,['External electricity, mean','External, 5th–95th pct','Onsite tail-gas to electricity, mean ±5–95% band','Average renewable electricity','Average US grid electricity','Diesel generator','Tail-gas power EF, median (shaded 5th–95th)'],
           ncol=3,frameon=False,fontsize=6.5,loc='upper center',bbox_to_anchor=(0.5,1.0))
fig.text(0.99,0.01,'Tail-gas power EF = CO$_2$ from burning PSA tail gas per kWh generated (40% efficiency), excluding burned H$_2$/imported NG.',ha='right',fontsize=5.5,color=MUTED)
fig.tight_layout(rect=(0,0.02,1,0.9)); fig.savefig(f'{out}/fig_ci_vs_electricity_ef.png',dpi=300); fig.savefig(f'{out}/fig_ci_vs_electricity_ef.pdf'); plt.close(fig)

# ---- Fig C: probability of meeting thresholds
R=pd.read_csv(f'{out}/summary_by_electricity_source.csv')
groups=['H2-rich','CH4-bearing','Acid-bearing']
fig,axs=plt.subplots(1,2,figsize=(7.2,2.6),sharey=True)
for ax,(col,ttl) in zip(axs,[('P_le_045','P(CI ≤ 0.45)'),('P_le_4','P(CI ≤ 4.0)')]):
    for i,s in enumerate(SC):
        vals=[R[(R.group==g)&(R.scenario==s)][col].iloc[0] for g in groups]
        x=np.arange(3)+(i-1.5)*0.2
        ax.bar(x,vals,width=0.18,color=COL[s],edgecolor='white',lw=1)
        for xx,v in zip(x,vals): ax.text(xx,v+0.02,f'{v:.0%}',ha='center',fontsize=4.8,color='#52514e')
    ax.set_xticks(range(3)); ax.set_xticklabels([f'{g}\n(N={int(R[(R.group==g)].n.iloc[0])})' for g in groups]); ax.set_title(ttl,loc='left',fontsize=8)
    ax.set_ylim(0,1.12); ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1)); ax.grid(axis='y',color='#e6e5e0',lw=0.5)
fig.legend([plt.Rectangle((0,0),1,1,fc=COL[s]) for s in SC],[NAME[s] for s in SC],ncol=2,frameon=False,fontsize=6.5,loc='upper center')
fig.tight_layout(rect=(0,0,1,0.84)); fig.savefig(f'{out}/fig_threshold_probability.png',dpi=300); fig.savefig(f'{out}/fig_threshold_probability.pdf'); plt.close(fig)
print('figures written')
