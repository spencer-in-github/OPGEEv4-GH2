"""Sobol indices of log10 CI on the R5 surrogate, per gas regime, over the manuscript MCS ranges.
Design choices (pressure/pump, acid treatment, tail-gas fate) and the power source are discrete inputs drawn
uniformly (tail-gas fate 70/30 as in the MCS). Composition inputs are independent; points with N2 < 0
(about 5-10% per regime) are evaluated with N2 = 0.
usage: python sobol.py [MODEL OUTDIR [N]] (defaults: outputs/surrogate/ci_surrogate_gbm.joblib, outputs/surrogate, 2^15)"""
import sys, os, json
import numpy as np, pandas as pd, joblib
from SALib.sample import sobol as ss
from SALib.analyze import sobol as sa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import FEATURES, combine, EF
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import POWER, OUT as OUTDIR, FIG
SUR = OUTDIR / 'surrogate'

ARG = sys.argv[1:] or [str(SUR / 'ci_surrogate_gbm.joblib'), str(SUR)]
M = joblib.load(ARG[0]); O = ARG[1]; N = int(ARG[2]) if len(ARG) > 2 else 2 ** 15
os.makedirs(O, exist_ok=True)
POWER = ['onsite', 'renewable', 'grid', 'diesel']
COMMON = [('wells', 1, 51), ('depth_ft', 328.08, 13126.36), ('eur_bcf_per_well', 0.5, 5), ('wgr', 0, 399),
          ('psa_slip', .07, .3), ('psa_suction_psia', 64.7, 500), ('pressure_gradient', .3, .46)]
REG = {'H2-rich': [('h2_pct', 50, 98), ('design', 0, 1), ('reinject_surplus', 0, 1)],
       'CH4-bearing': [('h2_pct', 50, 90), ('ch4_pct', 2, 20), ('design', 0, 1)],
       'Acid-bearing': [('h2_pct', 50, 90), ('co2_pct', 1, 20), ('h2s_pct', .1, 2), ('design', 0, 1)]}
LABEL = {'design': 'design (pressure / acid treatment)', 'power': 'power source', 'gwp_h2': 'H2 GWP100'}


def frame(regime, u, names):
    v = dict(zip(names, u.T)); n = len(u)
    f = pd.DataFrame({k: np.zeros(n) for k in FEATURES})
    f['h2_pct'] = v['h2_pct']; f['ch4_pct'] = v.get('ch4_pct', 0.1); f['co2_pct'] = v.get('co2_pct', 2.0)
    f['h2s_pct'] = v.get('h2s_pct', 0.0)
    f['n2_pct'] = (100 - f[['h2_pct', 'ch4_pct', 'co2_pct', 'h2s_pct']].sum(1)).clip(lower=0)
    for k in ['depth_ft', 'eur_bcf_per_well', 'wgr', 'psa_slip', 'psa_suction_psia']: f[k] = v[k]
    f['wells'] = np.floor(v['wells']).clip(1, 50)
    d = v['design'] >= .5
    if regime == 'Acid-bearing':
        f['downhole_pump'] = 1; f['acid_treatment'] = 1; f['amine_agr'] = d.astype(int)
    else:
        f['downhole_pump'] = d.astype(int)
    hi = f.downhole_pump == 0
    f['pressure_gradient'] = np.where(hi, np.nan, v['pressure_gradient'])
    f['reinject_surplus'] = (v['reinject_surplus'] < .7).astype(int) if 'reinject_surplus' in v else 1
    return f[M['features']]


def run(regime, basis, with_power):
    names = [n for n, _, _ in REG[regime] + COMMON]
    bounds = [[a, b] for _, a, b in REG[regime] + COMMON]
    if with_power: names.append('power'); bounds.append([0, 4])
    if basis == 'climate': names.append('gwp_h2'); bounds.append([6.0, 18.0])
    prob = dict(num_vars=len(names), names=names, bounds=bounds)
    U = ss.sample(prob, N, calc_second_order=False, seed=1)
    f = frame(regime, U, names)
    p = pd.DataFrame({k: 10 ** m.predict(f) for k, m in M['models'].items()})
    gwp = U[:, names.index('gwp_h2')] if basis == 'climate' else 11.6
    pw = np.floor(U[:, names.index('power')]).clip(0, 3).astype(int) if with_power else np.zeros(len(U), int)
    ci = np.zeros(len(U))
    for i, s in enumerate(POWER):
        m = pw == i
        if m.any(): ci[m] = combine(p[m], s, gwp=(gwp[m] if np.ndim(gwp) else gwp), basis=basis)
    Si = sa.analyze(prob, np.log10(ci), calc_second_order=False, seed=2)
    return pd.DataFrame(dict(regime=regime, basis=basis, power_input=with_power, input=names, S1=Si['S1'],
                             S1_conf=Si['S1_conf'], ST=Si['ST'], ST_conf=Si['ST_conf']))


R = pd.concat([run(r, b, w) for r in REG for b in ['regulatory', 'climate'] for w in [True, False]])
R['label'] = R.input.map(LABEL).fillna(R.input)
R.to_csv(f'{O}/sobol_indices.csv', index=False)
pd.set_option('display.width', 250)
print(R[(R.basis == 'regulatory')].pivot_table(index='input', columns=['regime', 'power_input'], values='ST').round(3))
