"""Screening tool: regulatory / climate-complete lifetime CI of a natural-hydrogen prospect from the R5 surrogate.
Give what is known; unknown inputs are drawn from the manuscript MCS ranges.
  from predict_ci import screen
  screen({'h2_pct': 84, 'ch4_pct': 13, 'co2_pct': 2}, power='renewable')
CLI: python predict_ci.py --h2 84 --ch4 13 --co2 2 --power renewable"""
import os, sys, argparse
import numpy as np, pandas as pd, joblib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import FEATURES, combine
HERE = os.path.dirname(os.path.abspath(__file__))


def screen(known, power='onsite', ef=None, gwp=11.6, basis='regulatory', n=20000, seed=0,
           model=os.path.join(HERE, '..', 'outputs', 'surrogate', 'ci_surrogate_gbm.joblib'), thresholds=(0.45, 0.6, 2.0, 2.4, 3.38, 4.0)):
    M = joblib.load(model); rng = np.random.default_rng(seed); U = lambda a, b: rng.uniform(a, b, n)
    k = dict(known)
    f = pd.DataFrame(index=range(n))
    f['h2_pct'] = k.get('h2_pct', U(50, 90)); f['ch4_pct'] = k.get('ch4_pct', 0.1); f['co2_pct'] = k.get('co2_pct', 2.0)
    f['h2s_pct'] = k.get('h2s_pct', 0.0)
    f['n2_pct'] = (100 - f[['h2_pct', 'ch4_pct', 'co2_pct', 'h2s_pct']].sum(1)).clip(lower=0)
    f['depth_ft'] = k.get('depth_ft', U(328.08, 13126.36)); f['wells'] = k.get('wells', np.floor(U(1, 51)).clip(1, 50))
    f['eur_bcf_per_well'] = k.get('eur_bcf_per_well', U(0.5, 5)); f['wgr'] = k.get('wgr', U(0, 399))
    f['psa_slip'] = k.get('psa_slip', U(.07, .3)); f['psa_suction_psia'] = k.get('psa_suction_psia', U(64.7, 500))
    acid = k.get('acid_treatment', 'none' if f.co2_pct.max() <= 2 and f.h2s_pct.max() == 0 else rng.choice(['dehydration_psa', 'amine_agr'], n))
    acid = pd.Series(np.broadcast_to(acid, n))
    f['acid_treatment'] = (acid != 'none').astype(int); f['amine_agr'] = (acid == 'amine_agr').astype(int)
    pump = k.get('downhole_pump', (rng.random(n) < .5).astype(int)); f['downhole_pump'] = np.where(f.acid_treatment == 1, 1, pump)
    f['pressure_gradient'] = np.where(f.downhole_pump == 1, k.get('pressure_gradient', U(.3, .46)), np.nan)
    f['reinject_surplus'] = k.get('reinject_surplus', 1)
    lo = {c: v['min'] for c, v in M['ranges'].items()}; hi = {c: v['max'] for c, v in M['ranges'].items()}
    out = [c for c in FEATURES if c in known and not (lo[c] - 1e-9 <= known[c] <= hi[c] + 1e-9)]
    if out: print('warning: outside training range:', out)
    p = pd.DataFrame({c: 10 ** m.predict(f[M['features']]) for c, m in M['models'].items()})
    ci = combine(p, power, ef=ef, gwp=gwp, basis=basis).values
    r = dict(median=np.median(ci), p5=np.percentile(ci, 5), p95=np.percentile(ci, 95))
    r.update({f'P(CI<={t})': (ci <= t).mean() for t in thresholds})
    return r


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    for k in ['h2', 'ch4', 'co2', 'h2s']: a.add_argument(f'--{k}', type=float)
    for k in ['depth', 'wells', 'eur', 'wgr', 'psa_slip', 'psa_suction', 'pressure_gradient', 'electricity_ef']: a.add_argument(f'--{k.replace("_", "-")}', type=float)
    a.add_argument('--acid-treatment', choices=['none', 'dehydration_psa', 'amine_agr']); a.add_argument('--downhole-pump', type=int)
    a.add_argument('--power', default='onsite', choices=['onsite', 'renewable', 'grid', 'diesel'])
    a.add_argument('--gwp-h2', type=float, default=11.6); a.add_argument('--basis', default='regulatory', choices=['regulatory', 'climate'])
    x = a.parse_args()
    m = {'h2': 'h2_pct', 'ch4': 'ch4_pct', 'co2': 'co2_pct', 'h2s': 'h2s_pct', 'depth': 'depth_ft', 'wells': 'wells', 'eur': 'eur_bcf_per_well',
         'wgr': 'wgr', 'psa_slip': 'psa_slip', 'psa_suction': 'psa_suction_psia', 'pressure_gradient': 'pressure_gradient',
         'acid_treatment': 'acid_treatment', 'downhole_pump': 'downhole_pump'}
    known = {v: getattr(x, k) for k, v in m.items() if getattr(x, k) is not None}
    r = screen(known, x.power, x.electricity_ef, x.gwp_h2, x.basis)
    for k, v in r.items(): print(f'{k:>14s}  {v:.3f}')
