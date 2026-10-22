"""Companion to Fig. 5: cells coloured by median regulatory CI with onsite tail-gas power (stepped bins),
with each power source's 0.45 (solid) and 4.0 (dashed) contours. A source's contour at threshold t is where its
kernel-smoothed P(CI <= t) = 0.5, i.e. where its local median CI equals t (same boundaries as Fig. 5).
usage: fig5_ci_map.py PER_TRIAL_CSV OUTPREFIX"""
import sys
import numpy as np, pandas as pd, matplotlib, matplotlib.ticker
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Rectangle, Polygon
from matplotlib.lines import Line2D
d = pd.read_csv(sys.argv[1]).dropna(subset=['onsite_reg', 'grid_reg']); OUT = sys.argv[2]
EDGES = [0, 0.45, 1, 2, 4, 6, 10, 100]
cmap = ListedColormap(['#cde2fb', '#a0c4f3', '#6aa6ea', '#3987e5', '#2766c0', '#1c4f98', '#0d366b'])
norm = BoundaryNorm(EDGES, cmap.N)
PW = [('onsite', 'Onsite tail gas', '#111111'), ('renewable', 'Renewable', '#1a9850'),
      ('grid', 'Grid (US avg)', '#d95f02'), ('diesel', 'Diesel', '#b5179e')]
H2B = np.arange(50, 95.1, 5)
MAPS = [('CH4-bearing', 'regime', 'gas_comp_C1', 'Methane (mol%)', np.arange(2, 20.1, 2), 2.0, 'Methane-bearing'),
        ('acid_dehyd_withGWP', 'config', 'gas_comp_CO2', 'CO$_2$ (mol%)', np.arange(0, 20.1, 2), None, 'Acid, dehydration–PSA'),
        ('acid_agr_withGWP', 'config', 'gas_comp_CO2', 'CO$_2$ (mol%)', np.arange(0, 20.1, 2), None, 'Acid, amine AGR')]
HX, HY = 4.0, 2.0


def smooth(x, y, ok, gx, gy):
    X, Y = np.meshgrid(gx, gy)
    w = np.exp(-0.5 * (((X[..., None] - x) / HX) ** 2 + ((Y[..., None] - y) / HY) ** 2)); ws = w.sum(-1)
    return np.where(ws > 1.0, (w * ok).sum(-1) / np.where(ws > 0, ws, np.nan), np.nan)


fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.3))
rows = []
for j, (key, kc, col, ylab, yb, other, title) in enumerate(MAPS):
    ax = axes[j]; s = d[d[kc] == key]; x, y = s.gas_comp_H2.values, s[col].values
    for a0, a1 in zip(H2B[:-1], H2B[1:]):
        for b0, b1 in zip(yb[:-1], yb[1:]):
            m = (x >= a0) & (x < a1) & (y >= b0) & (y < b1)
            if not m.any(): continue
            med = np.median(s.onsite_reg.values[m])
            ax.add_patch(Rectangle((a0, b0), a1 - a0, b1 - b0, facecolor=cmap(norm(med)), edgecolor='white', lw=0.5))
            rows.append(dict(map=title, h2_lo=a0, imp_lo=b0, n=int(m.sum()),
                             **{f'median_{p}': np.median(s[f'{p}_reg'].values[m]) for p, _, _ in PW}))
    gx = np.linspace(50, 95, 181); gy = np.linspace(yb[0], yb[-1], 121)
    for p, lab, c in PW:
        for t, ls in [(0.45, '-'), (4.0, '--')]:
            P = smooth(x, y, (s[f'{p}_reg'].values <= t).astype(float), gx, gy)
            if np.nanmin(P) < .5 < np.nanmax(P):
                ax.contour(gx, gy, P, levels=[.5], colors=[c], linewidths=1.5, linestyles=ls, zorder=4)
    top = 100 - (other if other is not None else 1.1)
    ax.add_patch(Polygon([(top - yb[-1], yb[-1]), (95, yb[-1]), (95, top - 95)], closed=True, facecolor='#eee',
                         edgecolor='#aaa', hatch='///', lw=0, zorder=2))
    if key == 'CH4-bearing':
        ax.plot(84, 13, marker='*', ms=9, mfc='#ffd166', mec='#222', mew=0.8, zorder=6)
        ax.annotate('Bulqizë', (84, 13), (72, 16.5), fontsize=6.5, zorder=6, arrowprops=dict(arrowstyle='-', lw=0.6),
                    bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.85))
    ax.set_xlim(50, 95); ax.set_ylim(yb[0], yb[-1]); ax.set_xlabel('Hydrogen (mol%)', fontsize=8)
    ax.set_ylabel(ylab, fontsize=8, labelpad=1); ax.tick_params(labelsize=6.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter('%g'))
    ax.set_title(title, fontsize=8.5, fontweight='bold')
    ax.text(0.01, 1.01, 'abc'[j], transform=ax.transAxes, fontsize=10, fontweight='bold', va='bottom')
cax = fig.add_axes([0.08, 0.17, 0.36, 0.025])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation='horizontal', ticks=EDGES[1:-1])
cb.ax.set_xticklabels(['0.45', '1', '2', '4', '6', '10'], fontsize=6.5)
cb.set_label('Median regulatory CI, onsite tail-gas power (kgCO$_2$eq/kgH$_2$)', fontsize=7)
h = [Line2D([], [], color=c, lw=1.5) for _, _, c in PW] + [Line2D([], [], color='#555', lw=1.3, ls=ls) for ls in ['-', '--']]
fig.legend(h, [l for _, l, _ in PW] + ['CI = 0.45', 'CI = 4.0'], fontsize=6.5, ncol=3, loc='lower right',
           bbox_to_anchor=(0.99, 0.08), frameon=False, title='Median CI contour by power source', title_fontsize=7)
fig.text(0.01, 0.005, 'Regulatory CI (no H$_2$ leakage). A missing line means that source is on one side of the value everywhere '
         '\n(e.g. renewable stays below 0.45 in b; diesel stays above 0.45 everywhere). Hatched: above 100 mol%.', fontsize=5.6, color='#555')
plt.subplots_adjust(left=0.07, right=0.99, top=0.9, bottom=0.38, wspace=0.28)
plt.savefig(OUT + '.png', dpi=300); plt.savefig(OUT + '.pdf')
pd.DataFrame(rows).to_csv(OUT + '_cells.csv', index=False)
