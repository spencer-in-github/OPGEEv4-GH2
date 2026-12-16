"""Extended Data Fig. 3: surrogate narrowing for a Bulqizë-like prospect, and Sobol ranking per regime.
Unknown inputs are drawn from the manuscript MCS ranges (design and power source uniform); known inputs are
fixed step by step. Depth, wells/EUR and surface design values are illustrative, not Bulqizë data.
usage: ed_fig3_narrowing.py [MODEL OUTPREFIX]  (defaults: outputs/surrogate/ci_surrogate_gbm.joblib, outputs/figures/ed_fig3_narrowing)"""
import sys, os
import numpy as np, pandas as pd, joblib, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import FEATURES, combine
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
ARG = sys.argv[1:] or [str(OUTDIR / 'surrogate' / 'ci_surrogate_gbm.joblib'), str(FIG / 'ed_fig3_narrowing')]
M = joblib.load(ARG[0]); OUT = ARG[1]
N = 20000; rng = np.random.default_rng(5)
POWER = ['onsite', 'renewable', 'grid', 'diesel']


def draw(fix):
    U = lambda a, b: rng.uniform(a, b, N)
    f = pd.DataFrame({k: np.zeros(N) for k in FEATURES})
    f['h2_pct'] = 84.0; f['ch4_pct'] = 13.0; f['co2_pct'] = 2.0; f['h2s_pct'] = 0.0; f['n2_pct'] = 1.0
    f['depth_ft'] = fix.get('depth_ft', U(328.08, 13126.36))
    f['wells'] = fix.get('wells', np.floor(U(1, 51)).clip(1, 50))
    f['eur_bcf_per_well'] = fix.get('eur', U(0.5, 5))
    f['wgr'] = fix.get('wgr', U(0, 399)); f['psa_slip'] = fix.get('slip', U(.07, .3))
    f['psa_suction_psia'] = fix.get('suction', U(64.7, 500))
    pump = fix.get('pump', (rng.random(N) < .5).astype(int))
    f['downhole_pump'] = pump
    f['pressure_gradient'] = np.where(pump == 1, fix.get('gradient', U(.3, .46)), np.nan)
    f['amine_agr'] = 0; f['acid_treatment'] = 0; f['reinject_surplus'] = 1
    p = pd.DataFrame({k: 10 ** m.predict(f[M['features']]) for k, m in M['models'].items()})
    pw = fix.get('power', None)
    if pw is not None: return combine(p, pw).values
    idx = rng.integers(0, 4, N); ci = np.zeros(N)
    for i, s in enumerate(POWER): m = idx == i; ci[m] = combine(p[m], s).values
    return ci


STEPS = [('Composition\nonly', {}),
         ('+ depth\n4,000 ft', dict(depth_ft=4000.0)),
         ('+ 10 wells,\n4 BCF/well', dict(depth_ft=4000.0, wells=10.0, eur=4.0)),
         ('+ design,\nonsite power', dict(depth_ft=4000.0, wells=10.0, eur=4.0, wgr=50.0, slip=0.1, suction=300.0, pump=1, gradient=0.43, power='onsite')),
         ('+ design,\nrenewable', dict(depth_ft=4000.0, wells=10.0, eur=4.0, wgr=50.0, slip=0.1, suction=300.0, pump=1, gradient=0.43, power='renewable'))]
res = []; dist = []
for lab, fx in STEPS:
    ci = draw(fx); dist.append(ci)
    res.append(dict(step=lab.replace('\n', ' '), median=np.median(ci), p5=np.percentile(ci, 5), p95=np.percentile(ci, 95),
                    P_le_045=100 * (ci <= .45).mean(), P_le_4=100 * (ci <= 4).mean()))
R = pd.DataFrame(res); R.to_csv(OUT + '_narrowing.csv', index=False)

fig, a1 = plt.subplots(1, 1, figsize=(4.6, 3.1))
pos = np.arange(len(STEPS))
vi = [i for i, c in enumerate(dist) if np.ptp(c) > 1e-6]
vp = a1.violinplot([np.log10(np.clip(dist[i], 1e-3, None)) for i in vi], vi, showextrema=False, widths=0.8)
for b in vp['bodies']: b.set_facecolor('#86b6ef'); b.set_edgecolor('#1c5cab'); b.set_alpha(0.8)
for i, r in R.iterrows():
    a1.plot([i, i], np.log10([r.p5, r.p95]), color='#0d366b', lw=1); a1.plot(i, np.log10(r['median']), 'o', color='#0d366b', ms=3)
    a1.text(i, np.log10(30), f"{r.P_le_045:.0f}%\n{r.P_le_4:.0f}%", ha='center', va='center', fontsize=6.3)
a1.text(-0.75, np.log10(30), 'P(≤0.45)\nP(≤4.0)', ha='right', va='center', fontsize=6.3, color='#555')
for t, l in [(0.45, '0.45'), (4.0, '4.0')]:
    a1.axhline(np.log10(t), color='#999', lw=0.7, ls='--'); a1.text(len(STEPS) - 0.45, np.log10(t), l, fontsize=6, va='bottom', ha='right', color='#666')
a1.set_xticks(pos); a1.set_xticklabels([l for l, _ in STEPS], fontsize=6.2)
a1.set_yticks(np.log10([0.1, 0.3, 1, 3, 10])); a1.set_yticklabels(['0.1', '0.3', '1', '3', '10'], fontsize=6.5)
a1.set_ylim(np.log10(0.08), np.log10(60)); a1.set_xlim(-0.6, len(STEPS) - 0.4)
a1.set_ylabel('Regulatory CI (kgCO$_2$eq/kgH$_2$)', fontsize=7.5)
a1.set_title('Narrowing one prospect (84% H$_2$, 13% CH$_4$)', fontsize=8.5, loc='left', fontweight='bold')
plt.tight_layout(); plt.savefig(OUT + '.png', dpi=300); plt.savefig(OUT + '.pdf')
print(R.round(2).to_string())
