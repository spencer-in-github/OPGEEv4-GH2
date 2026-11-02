"""Fig. 5c: surrogate narrowing for a Bulqizë-like prospect, and Sobol ranking per regime.
Unknown inputs are drawn from the manuscript MCS ranges (design and power source uniform); known inputs are
fixed step by step. Depth, wells/EUR and surface design values are illustrative, not Bulqizë data.
usage: python fig5c.py [MODEL SOBOL_CSV OUTPREFIX] (defaults from outputs/surrogate; figure to outputs/figures/fig5c_surrogate)"""
import sys, os
import numpy as np, pandas as pd, joblib, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import FEATURES, combine
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import POWER, OUT as OUTDIR, FIG
SUR = OUTDIR / 'surrogate'
ARG = sys.argv[1:] or [str(SUR / 'ci_surrogate_gbm.joblib'), str(SUR / 'sobol_indices.csv'), str(FIG / 'fig5c_surrogate')]
M = joblib.load(ARG[0]); SOB = pd.read_csv(ARG[1]); OUT = ARG[2]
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

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.1), gridspec_kw=dict(width_ratios=[1.25, 1]))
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
a1.set_title('e  Narrowing one prospect (84% H$_2$, 13% CH$_4$)', fontsize=8.5, loc='left', fontweight='bold')
s = SOB[(SOB.basis == 'regulatory') & SOB.power_input]
order = s.groupby('label').ST.max().sort_values(ascending=False).index[:9][::-1]
regs = ['H2-rich', 'CH4-bearing', 'Acid-bearing']; col = {'H2-rich': '#1c5cab', 'CH4-bearing': '#1a9850', 'Acid-bearing': '#d95f02'}
for k, g in enumerate(regs):
    x = s[s.regime == g].set_index('label').reindex(order)
    a2.barh(np.arange(len(order)) + (k - 1) * 0.27, x.ST.fillna(0), height=0.27, color=col[g], label={'H2-rich': 'H$_2$-rich', 'CH4-bearing': 'CH$_4$-bearing'}.get(g, g),
            xerr=x.ST_conf.fillna(0), error_kw=dict(lw=0.5, capsize=0))
NICE = {'co2_pct': 'CO$_2$ fraction', 'ch4_pct': 'CH$_4$ fraction', 'h2_pct': 'H$_2$ fraction', 'h2s_pct': 'H$_2$S fraction',
        'reinject_surplus': 'tail-gas fate (H$_2$-rich)', 'eur_bcf_per_well': 'EUR per well', 'psa_suction_psia': 'PSA feed pressure',
        'psa_slip': 'PSA H$_2$ slip', 'design (pressure / acid treatment)': 'design (pressure, acid treatment)', 'depth_ft': 'depth',
        'wells': 'well count', 'wgr': 'water-gas ratio', 'pressure_gradient': 'pressure gradient'}
a2.set_yticks(np.arange(len(order))); a2.set_yticklabels([NICE.get(o, o) for o in order], fontsize=6.3)
a2.set_xlabel('Total Sobol index, log$_{10}$ regulatory CI', fontsize=7); a2.tick_params(labelsize=6.5)
a2.legend(fontsize=6, frameon=False, loc='lower right'); a2.set_xlim(0, 1)
a2.set_title('f  What drives CI (per regime)', fontsize=8.5, loc='left', fontweight='bold')
plt.tight_layout(); plt.savefig(OUT + '.png', dpi=300); plt.savefig(OUT + '.pdf')
print(R.round(2).to_string())
