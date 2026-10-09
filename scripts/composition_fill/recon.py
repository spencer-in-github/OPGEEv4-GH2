import pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
M='/home/claude/mcsin'; P='/mnt/project-files/Natural Hydrogen/scenarios/manuscript_mc'
C={'H2_rich_high_P_withGWP':'H2_simple_water_inj','H2_rich_low_P_withGWP':'H2_downhole_water_inj','CH4_rich_high_P_withGWP':'CH4_simple_water_inj','CH4_rich_low_P_withGWP':'CH4_downhole_water_inj','acid_dehyd_withGWP':'acid_dehydration_water_inj','acid_agr_withGWP':'acid_agr_water_inj'}
REG={'H2':'H2_rich','CH4':'CH4_rich','acid':'acid'}
def inputs():
    out=[]
    for c,a in C.items():
        d=pd.read_csv(f'{M}/{c}/mcs/{a}_Y0/trial_data.csv').rename(columns={'trial_num':'trial'}); d['config']=c
        out.append(d)
    d=pd.concat(out,ignore_index=True)
    d['regime']=d.config.map(lambda c: 'H2-rich' if c.startswith('H2') else 'CH4-bearing' if c.startswith('CH4') else 'acid-bearing')
    d['impurity']=np.where(d.regime=='CH4-bearing',d.gas_comp_C1,np.where(d.regime=='acid-bearing',d.gas_comp_CO2+d.gas_comp_H2S,d.gas_comp_CO2))
    d['water_y1']=d.WOR*0.1*365
    return d
def load():
    d=inputs(); ci=pd.read_csv(f'{P}/manuscript_lifetime_ci_by_trial.csv')
    return d.merge(ci,on=['config','trial'])
cols=['#fde725','#5ec962','#21918c','#3b528b','#440154']; cmap=ListedColormap(cols); bounds=[0,0.45,1.5,2.5,4.0,1e9]; norm=BoundaryNorm(bounds,5)
def grid(ax,x,y,v,xe,ye,title,ylabel,agg='mean'):
    H=np.full((len(ye)-1,len(xe)-1),np.nan); N=np.zeros_like(H)
    ix=np.digitize(x,xe)-1; iy=np.digitize(y,ye)-1
    df=pd.DataFrame(dict(ix=ix,iy=iy,v=v)); df=df[(df.ix>=0)&(df.ix<len(xe)-1)&(df.iy>=0)&(df.iy<len(ye)-1)]
    g=df.groupby(['iy','ix']).v.agg([agg,'size'])
    for (i,j),r in g.iterrows(): H[i,j]=r[agg]; N[i,j]=r['size']
    ax.pcolormesh(xe,ye,np.ma.masked_invalid(H),cmap=cmap,norm=norm)
    ax.set_title(title,loc='left'); ax.set_xlabel('Hydrogen mole fraction (%)'); ax.set_ylabel(ylabel)
    return H,N
X18=np.arange(50,95.01,2.5); X16=np.arange(50,90.01,2.5); Y=np.arange(2,20.01,1); YW=np.arange(0,9.0e6,0.25e6)
def fig3(d,fn,filt=None):
    fig,axs=plt.subplots(2,2,figsize=(13,11))
    res={}
    res['a']=grid(axs[0,0],d.gas_comp_H2,d.impurity,d.CI,X18,Y,'(a) All simulations','Dominant impurity mole fraction (%)')
    h=d[d.regime=='H2-rich']; res['b']=grid(axs[1,0],h.gas_comp_H2,h.water_y1,h.CI,X18,YW,'(b) Hydrogen-rich systems','Water production (BBL/year)')
    m=d[d.regime=='CH4-bearing']; res['c']=grid(axs[0,1],m.gas_comp_H2,m.impurity,m.CI,X16,Y,'(c) Methane-bearing systems','Methane mole fraction (%)')
    s=d[d.regime=='acid-bearing']; res['d']=grid(axs[1,1],s.gas_comp_H2,s.impurity,s.CI,X16,Y,'(d) Acid-bearing systems','CO2 + H2S mole fraction (%)')
    fig.tight_layout(); fig.savefig(fn,dpi=80); plt.close(fig); return res
if __name__=='__main__':
    d=load(); d=d.rename(columns={'lifetime_CI_kgCO2e_per_kgH2':'CI'})
    r=fig3(d,'recon_all.png'); r2=fig3(d[d.n_years==30],'recon_30.png')
    for k in r: print(k,'filled',int((r[k][1]>0).sum()), 'of', r[k][1].size, '| n30 filled', int((r2[k][1]>0).sum()))
