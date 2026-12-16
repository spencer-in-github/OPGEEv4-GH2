"""Extended Data Fig. 2: NGH2 climate-complete CI (onsite tail-gas power) vs other production routes.
Benchmarks: Henriksen et al. 2024, Int. J. Hydrogen Energy 49, 1221-1234 (NETL), Table S-1:
cradle-to-gate, IPCC AR6 GWP100, 1 kg H2 >99.9 vol%, 925 psig; median (P5-P95).
usage: ed_fig2_routes.py [PER_TRIAL_CSV OUTPREFIX]  (defaults: data/power/per_trial_ci_by_power_source.csv base developments, outputs/figures/ed_fig2_routes)"""
import sys, os, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
ARG = sys.argv[1:] or [str(POWER / 'per_trial_ci_by_power_source.csv'), str(FIG / 'ed_fig2_routes')]
d = pd.read_csv(ARG[0]); OUT = ARG[1]
if 'source' in d: d = d[d.source != 'compfill']  # base Monte Carlo developments only (N = 5,186)
CFG = [('H2_rich_high_P_withGWP', '(1) H$_2$-rich, high P'), ('H2_rich_low_P_withGWP', '(2) H$_2$-rich, low P'),
       ('CH4_rich_high_P_withGWP', '(3) CH$_4$-bearing, high P'), ('CH4_rich_low_P_withGWP', '(4) CH$_4$-bearing, low P'),
       ('acid_agr_withGWP', '(5) Acid, amine AGR'), ('acid_dehyd_withGWP', '(6) Acid, dehydration–PSA')]
BENCH = [('PEM electrolysis, wind', 1.83, 1.64, 2.09), ('PEM electrolysis, solar', 2.76, 2.60, 3.00),
         ('SMR with CCS', 4.37, 2.90, 8.30), ('ATR with CCS', 5.50, 4.11, 9.21), ('SMR, unabated', 10.4, 8.98, 14.1)]
data = [('All developments', d.onsite.dropna().values)] + [(l, d[d.config == c].onsite.dropna().values) for c, l in CFG]
fig, ax = plt.subplots(figsize=(7.2, 4.6))
NB = len(BENCH)
y = np.arange(len(data))[::-1] + NB + 1
for i, (name, med, lo, hi) in enumerate(BENCH):
    yi = NB - 1 - i
    ax.add_patch(plt.Rectangle((lo, yi - 0.22), hi - lo, 0.44, fc='#d9d9d9', ec='#7f7f7f', lw=0.8))
    ax.plot([med, med], [yi - 0.22, yi + 0.22], color='#404040', lw=1.4)
    ax.text(40, yi, f'{med:.2f} ({lo:.2f}–{hi:.2f})', va='center', ha='right', fontsize=6.3, color='#404040')
ax.axhline(NB, color='#bbbbbb', lw=0.6, ls=':')
ax.text(0.105, NB - 0.45, 'Other routes (NETL; Henriksen et al. 2024)', fontsize=6.3, color='#555', va='top')
ax.text(0.105, y[0] + 0.45, 'Natural geologic hydrogen (this study)', fontsize=6.3, color='#555', va='bottom')
for yi, (lab, v) in zip(y, data):
    q5, q25, q50, q75, q95 = np.percentile(v, [5, 25, 50, 75, 95])
    ax.plot([q5, q95], [yi, yi], color='#0d366b', lw=1)
    ax.add_patch(plt.Rectangle((q25, yi - 0.28), q75 - q25, 0.56, fc='#86b6ef', ec='#1c5cab', lw=0.8))
    ax.plot([q50, q50], [yi - 0.28, yi + 0.28], color='#0d366b', lw=1.4)
    ax.plot(v.mean(), yi, 'o', ms=3, color='#0d366b')
    ax.text(40, yi, f'{q50:.2f} ({q5:.2f}–{q95:.2f})', va='center', ha='right', fontsize=6.3)
ax.set_yticks(list(y) + list(range(NB))); ax.set_yticklabels([l for l, _ in data] + [b[0] for b in BENCH][::-1], fontsize=7)
ax.set_xscale('log'); ax.set_xlim(0.1, 45); ax.set_ylim(-0.7, y[0] + 1.1)
ax.set_xticks([0.1, 0.3, 1, 3, 10, 30]); ax.set_xticklabels(['0.1', '0.3', '1', '3', '10', '30'], fontsize=7)
ax.set_xlabel('Cradle-to-gate carbon intensity (kgCO$_2$eq/kgH$_2$, log scale)', fontsize=7.5)
ax.text(40, y[0] + 0.45, 'median (P5–P95)', ha='right', va='bottom', fontsize=6.3, color='#555')
for s in ['top', 'right']: ax.spines[s].set_visible(False)
plt.tight_layout(); plt.savefig(OUT + '.png', dpi=300); plt.savefig(OUT + '.pdf')
rows = [dict(group=l, n=len(v), mean=v.mean(), median=np.median(v), p5=np.percentile(v, 5), p95=np.percentile(v, 95)) for l, v in data]
pd.DataFrame(rows).to_csv(OUT + '_source.csv', index=False); print(pd.DataFrame(rows).round(2).to_string())
