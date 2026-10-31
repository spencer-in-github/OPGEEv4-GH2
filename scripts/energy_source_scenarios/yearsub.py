import pandas as pd, glob, numpy as np
from load import CONFIGS, H2_LHV
def read(resdir, kind):
    return pd.concat([pd.read_csv(f) for f in glob.glob(f'{resdir}/{kind}_*.csv')])
def year_of(field): return int(field.rsplit('_Y',1)[1])
def block_weights(sample_years, n=30):
    # each year is represented by the nearest sampled year
    sy=np.array(sample_years); return {y:int(sy[np.argmin(abs(sy-y))]) for y in range(n)}
def lifetime_sub(ci, eo_full, sample_years):
    """ci: TOTAL CI rows at sampled years; eo_full: baseline energy output all years (trial, year, E)."""
    bw=block_weights(sample_years)
    e=eo_full.copy(); e['rep']=e.year.map(bw)
    w=e.groupby(['trial','rep']).energy_output.sum().rename('w').reset_index()
    m=ci.merge(w,left_on=['trial','year'],right_on=['trial','rep'])
    g=m.assign(x=m.CI*m.w).groupby('trial').agg(x=('x','sum'),w=('w','sum'),n=('year','count'))
    g['CI_kgkg']=g.x/g.w*H2_LHV/1000
    return g[g.n==len(sample_years)]
if __name__=='__main__':
    for sy in [[0,5,10,15,20,25,29],[0,3,7,11,15,19,23,27],[0,2,5,9,14,20,27]]:
        print(sy)
        for c in CONFIGS:
            r=f'/home/claude/mcsin/{c}/mcs/results'
            ci=read(r,'carbon_intensity'); ci=ci[ci.node=='TOTAL'].copy(); ci['year']=ci.field.map(year_of)
            eo=read(r,'energy_output'); eo['year']=eo.field.map(year_of)
            full=ci.merge(eo[['trial','year','energy_output']],on=['trial','year'])
            gf=full.assign(x=full.CI*full.energy_output).groupby('trial').agg(x=('x','sum'),w=('energy_output','sum'),n=('year','count'))
            gf=gf[gf.n==30]; gf['CI']=gf.x/gf.w*H2_LHV/1000
            gs=lifetime_sub(ci[ci.year.isin(sy)], eo, sy)
            j=gf.join(gs,rsuffix='_s',how='inner')
            err=(j.CI_kgkg-j.CI)
            print(f'  {c:28s} n={len(j)} mean full {j.CI.mean():.3f} sub {j.CI_kgkg.mean():.3f}  abs err mean {err.abs().mean():.4f} max {err.abs().max():.3f} rel max {(err/j.CI).abs().max():.3%}')
