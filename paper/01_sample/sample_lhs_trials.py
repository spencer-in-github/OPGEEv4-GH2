"""500 new random trials per manuscript panel, drawn from the manuscript MCS distributions
(Latin hypercube over the continuous inputs for even coverage of the composition space)."""
import numpy as np, pandas as pd
from scipy.stats import qmc
DECLINE_SUM = 365*0.1*sum(0.9**k for k in range(30))
LOWP = {'H2_rich_low_P_withGWP':(0.3,0.45),'CH4_rich_low_P_withGWP':(0.3,0.46),'acid_dehyd_withGWP':(0.3,0.46),'acid_agr_withGWP':(0.3,0.46)}
CFGS=['H2_rich_high_P_withGWP','H2_rich_low_P_withGWP','CH4_rich_high_P_withGWP','CH4_rich_low_P_withGWP','acid_dehyd_withGWP','acid_agr_withGWP']
def sample(cfg,n,seed):
    rng=np.random.default_rng(seed); out=[]
    while sum(len(o) for o in out)<n:
        u=qmc.LatinHypercube(d=10,seed=rng).random(n); U=lambda i,a,b: a+(b-a)*u[:,i]
        d=pd.DataFrame(dict(num_prod_wells=np.floor(U(0,1,51)).clip(1,50),depth=U(1,328.08,13126.36),slip_rate=U(2,.07,.3),**{'PsaPreCompressor.suction_pressure':U(3,64.7,500)}))
        d['GOR']=d.num_prod_wells*U(4,0.5,5)*1e9/DECLINE_SUM; d['WGR']=U(5,0,399)
        if cfg in LOWP: d['res_press']=U(6,*LOWP[cfg])*d.depth
        if cfg.startswith('H2'):
            d['gas_comp_H2']=U(7,50,98); d['gas_comp_C1']=0.1; d['gas_comp_CO2']=2.0; d['gas_comp_H2S']=0.0
            d['onsite_generation_waste_gas_reinjection']=(rng.random(n)<0.7).astype(int)
        elif cfg.startswith('CH4'):
            d['gas_comp_H2']=U(7,50,90); d['gas_comp_C1']=U(8,2,20); d['gas_comp_CO2']=2.0; d['gas_comp_H2S']=0.0
        else:
            d['gas_comp_H2']=U(7,50,90); d['gas_comp_CO2']=U(8,1,20); d['gas_comp_H2S']=U(9,0.1,2); d['gas_comp_C1']=0.1
        d['gas_comp_N2']=100-d[['gas_comp_H2','gas_comp_C1','gas_comp_CO2','gas_comp_H2S']].sum(1)
        d=d[d.gas_comp_N2>=0]; d['WOR']=d.WGR*d.GOR/1e6; out.append(d)
    return pd.concat(out).head(n).reset_index(drop=True)
if __name__=='__main__':
    for i,c in enumerate(CFGS):
        d=sample(c,500,20261012+i); d.to_csv(f'new_trials_{c}.csv',index=False); print(c,len(d),d.gas_comp_H2.min().round(1),d.gas_comp_H2.max().round(1))
