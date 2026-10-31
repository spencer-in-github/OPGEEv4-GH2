"""Figure: CI of methane-bearing developments that sell CH4, by power source and allocation method.
usage: fig_s6_ch4_allocation.py [BOUNDARY: regulatory|climate]; reads outputs/ch4_coproduct_per_trial.csv"""
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import EXTERNAL as DATA, OUT as OUTROOT, FIG, POWER, MC
OUT = OUTROOT / 'ch4_coproduct'; OUT.mkdir(parents=True, exist_ok=True)
B = sys.argv[1] if len(sys.argv) > 1 else 'regulatory'
SUF = '_noH2' if B == 'regulatory' else ''
lt = pd.read_csv(OUT / 'ch4_coproduct_per_trial.csv')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#52514e', 'axes.labelcolor': '#0b0b0b', 'xtick.color': '#52514e', 'ytick.color': '#52514e'})
INK = '#0b0b0b'; MUTED = '#898781'; THR = '#e34948'; GRID = '#e6e5e0'
POWER = [('renewable', 'Renewable electricity\n(29.5 gCO$_2$eq/kWh)', '#1baf7a'),
         ('grid', 'US grid electricity\n(365 gCO$_2$eq/kWh)', '#eb6834'),
         ('diesel', 'Diesel generator\n(956 gCO$_2$eq/kWh)', '#eda100')]
METH = [('reinj', 'Reinject'), ('unalloc', 'None'), ('economic_central', 'Econ.'), ('energy', 'Energy'), ('mass', 'Mass')]
TH = [0.45, 2.4, 4.0]; YCAP = 20.0; w = 0.62


def col(p, m):
    return f'reinj_all_{p}{SUF}' if m == 'reinj' else f'sales_{p}_central_{m}{SUF}'


fig, axs = plt.subplots(1, 3, figsize=(7.2, 3.5), sharey=True)
for ax, (p, name, c) in zip(axs, POWER):
    for j, (m, lab) in enumerate(METH):
        v = lt[col(p, m)]
        lo, q1, med, q3, hi, mu = v.quantile(.05), v.quantile(.25), v.median(), v.quantile(.75), v.quantile(.95), v.mean()
        ref = m == 'reinj'
        ax.plot([j, j], [lo, min(hi, YCAP)], color=c, lw=1.2, solid_capstyle='round', zorder=2)
        if hi > YCAP:
            ax.plot(j, YCAP, marker='^', ms=3.5, color=c, zorder=2, clip_on=False)
            ax.text(j + 0.08, YCAP, f'{hi:.1f}', ha='left', va='center', fontsize=5.5, color=INK)
        ax.add_patch(plt.Rectangle((j - w / 2, q1), w, min(q3, YCAP) - q1, facecolor='white' if ref else c,
                                   edgecolor=c, lw=1.2 if ref else 0, zorder=3))
        ax.plot([j - w / 2, j + w / 2], [med, med], color=c if ref else 'white', lw=1.2, zorder=4)
        ax.plot(j, mu, 'o', ms=3.2, mfc='white', mec=INK, mew=0.8, zorder=5)
        # share qualifying under each threshold, below the axis
        for k, t in enumerate(TH):
            ax.text(j, -0.13 - k * 0.06, f'{(v <= t).mean() * 100:.0f}', transform=ax.get_xaxis_transform(),
                    ha='center', va='top', fontsize=6, color=INK)
    ax.axvline(0.5, color='#c9c8c3', lw=0.7, ls=(0, (2, 2)), zorder=1)
    for t in TH: ax.axhline(t, color=THR, lw=0.8, ls=(0, (3, 2)), zorder=1.5)
    ax.set_xlim(-0.6, len(METH) - 0.4); ax.set_xticks(range(len(METH)))
    ax.set_xticklabels([l for _, l in METH], fontsize=6.3)
    ax.set_title(name, fontsize=7.5, loc='left', color=INK)
    ax.set_yscale('log'); ax.set_ylim(0.1, 15)
    ax.set_yticks([0.1, 0.2, 0.5, 1, 2, 5, 10]); ax.set_yticklabels(['0.1', '0.2', '0.5', '1', '2', '5', '10'])
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
for t in TH:
    axs[-1].text(len(METH) - 0.35, t, f'{t:g}', color=THR, va='center', ha='left', fontsize=6.5, clip_on=False)
for k, t in enumerate(TH):
    axs[0].text(-0.62, -0.13 - k * 0.06, f'% ≤ {t:g} kgCO$_2$eq/kgH$_2$', transform=axs[0].get_xaxis_transform(), ha='right', va='top',
                fontsize=6, color=MUTED)
axs[0].set_ylabel(('Regulatory' if B == 'regulatory' else 'Climate-complete') + ' CI (kgCO$_2$eq/kgH$_2$)')
fig.text(0.01, 0.01, f'Methane-bearing developments (N={len(lt)}), imported power. Open box: tail gas reinjected (main analysis). Filled: CH$_4$ recovered after PSA\n'
         'and sold, with no allocation (all emissions to H$_2$) or economic, energy or mass allocation. Box: 25th–75th percentile; line: 5th–95th;\n'
         'bar: median; dot: mean. Rows below: % of developments at or below each threshold.\nDashed thresholds: 0.45 (US top tier), 2.4 (UK), 4.0 (US, Korea, Canada) kgCO$_2$eq/kgH$_2$.',
         ha='left', va='bottom', fontsize=5.8, color=MUTED, linespacing=1.3)
fig.subplots_adjust(left=0.17, right=0.95, top=0.86, bottom=0.34, wspace=0.3)
sfx = '' if B == 'regulatory' else '_climate'
for ax in axs: ax.tick_params(labelleft=True)
fig.savefig(FIG / f'figS6_ch4_coproduct_allocation{sfx}.png', dpi=300); fig.savefig(FIG / f'figS6_ch4_coproduct_allocation{sfx}.pdf')
