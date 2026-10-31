"""Companion to Fig. 5: cells coloured by median regulatory CI with onsite tail-gas power (stepped bins),
with each power source's 0.45 (dotted) and 4.0 (solid) contours. A source's contour at threshold t is where its
kernel-smoothed P(CI <= t) = 0.5, i.e. where its local median CI equals t (same boundaries as Fig. 5).
usage: fig5_ci_map.py PER_TRIAL_CSV OUTPREFIX"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
import numpy as np, pandas as pd, matplotlib, matplotlib.ticker
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maps_common import MAPS, smooth, hatch_above_100, fields, FATE, BANDS, fate_band, crossings_1d, fate_axes, fate_fields
if not os.environ.get('ALT_PSA'): MAPS = [FATE] + MAPS[1:]
ARG = sys.argv[1:] or [str(POWER / 'per_trial_ci_by_power_source.csv'), str(FIG / 'fig5_composition_ci_map')]
d = pd.read_csv(ARG[0]).dropna(subset=['onsite_reg', 'grid_reg']); OUT = ARG[1]
EDGES = [0, 0.45, 1, 2, 4, 6, 10, 100]
cmap = ListedColormap(['#1a7f37', '#78c679', '#c2e699', '#fee391', '#fe9929', '#b35806', '#6b3304'])  # dark green -> brown
norm = BoundaryNorm(EDGES, cmap.N)
PW = [('onsite', 'Onsite tail gas', '#000000'), ('renewable', 'Renewable', '#1f5fbf'),
      ('grid', 'Grid (US avg)', '#7b2cbf'), ('diesel', 'Diesel', '#6e6e6e')]
fig, axes = plt.subplots(1, 4, figsize=(7.2, 3.0))
rows, filled = [], []
for j, m in enumerate(MAPS):
    if m.get('kind') == 'fate':
        ax = axes[j]; s = m['sel'](d); x = s.gas_comp_H2.values; band = fate_band(s); xb = m['xb']; gx = np.linspace(xb[0], xb[-1], 401)
        for b, bl in BANDS:
            inb = band == b
            for a0, a1 in zip(xb[:-1], xb[1:]):
                k = inb & (x >= a0) & (x < a1)
                if not k.any(): continue
                ax.add_patch(Rectangle((a0, b), a1 - a0, 1, facecolor=cmap(norm(np.median(s.onsite_reg.values[k]))), edgecolor='white', lw=0.4))
                rows.append(dict(map='Hydrogen-rich, ' + bl.replace('\n', ' '), h2_lo=a0, y_lo=b, n=int(k.sum()),
                                 **{f'median_{p}': np.median(s[f'{p}_reg'].values[k]) for p, _, _ in PW}))
            for p, lab, c in PW:
                for t, ls in [(0.45, (0, (0.1, 2.0))), (4.0, '-')]:
                    xs, _ = crossings_1d(x[inb], (s[f'{p}_reg'].values[inb] <= t).astype(float), gx, m['hx'])
                    for xc in xs: ax.plot([xc, xc], [b + 0.04, b + 0.96], color=c, lw=1.9 if t < 1 else 1.4, ls=ls, dash_capstyle='round', zorder=5)
        fate_axes(ax); fate_fields(ax); ax.set_xlim(xb[0], xb[-1]); ax.set_xlabel('H$_2$ (mol%)', fontsize=7.5)
        ax.set_ylabel(m['ylab'], fontsize=7, labelpad=1); ax.tick_params(labelsize=6)
        ax.set_title(f"a  {m['short']}", fontsize=7.2, fontweight='bold', loc='left', pad=3)
        continue
    ax = axes[j]; s = m['sel'](d); x, y = s.gas_comp_H2.values, s[m['ycol']].values; xb, yb = m['xb'], m['yb']
    med = np.full((len(xb) - 1, len(yb) - 1), np.nan)
    for ia, (a0, a1) in enumerate(zip(xb[:-1], xb[1:])):
        for ib, (b0, b1) in enumerate(zip(yb[:-1], yb[1:])):
            k = (x >= a0) & (x < a1) & (y >= b0) & (y < b1)
            if not k.any(): continue
            med[ia, ib] = np.median(s.onsite_reg.values[k])
            rows.append(dict(map=m['title'], h2_lo=a0, y_lo=b0, n=int(k.sum()),
                             **{f'median_{p}': np.median(s[f'{p}_reg'].values[k]) for p, _, _ in PW}))
    # empty in-range cells (composition below 100 mol%) take the median of their filled neighbours
    inrange = np.add.outer(xb[:-1], yb[:-1]) < 100
    while True:
        gap = np.isnan(med) & inrange; fill = med.copy()
        for ia, ib in zip(*np.where(gap)):
            nb = med[max(ia - 1, 0):ia + 2, max(ib - 1, 0):ib + 2]
            if (~np.isnan(nb)).any():
                fill[ia, ib] = np.nanmedian(nb); filled.append((m['title'], xb[ia], yb[ib]))
        if np.array_equal(fill, med, equal_nan=True): break
        med = fill
    for ia, (a0, a1) in enumerate(zip(xb[:-1], xb[1:])):
        for ib, (b0, b1) in enumerate(zip(yb[:-1], yb[1:])):
            if np.isnan(med[ia, ib]): continue
            ax.add_patch(Rectangle((a0, b0), a1 - a0, b1 - b0, facecolor=cmap(norm(med[ia, ib])), edgecolor='white', lw=0.4))
    gx = np.linspace(xb[0], xb[-1], 201); gy = np.linspace(yb[0], yb[-1], 121)
    for p, lab, c in PW:
        for t, ls in [(0.45, (0, (0.1, 2.0))), (4.0, '-')]:
            P = smooth(x, y, (s[f'{p}_reg'].values <= t).astype(float), gx, gy, m['hx'], m['hy'])
            if np.nanmin(P) < .5 < np.nanmax(P):
                cs = ax.contour(gx, gy, P, levels=[.5], colors=[c], linewidths=1.9 if t < 1 else 1.3, linestyles=[ls], zorder=4); cs.set_capstyle('round')
    hatch_above_100(ax, m); fields(ax, m)
    ax.set_xlim(xb[0], xb[-1]); ax.set_ylim(yb[0], yb[-1]); ax.set_xlabel('H$_2$ (mol%)', fontsize=7.5)
    ax.set_ylabel(m['ylab'], fontsize=7, labelpad=1); ax.tick_params(labelsize=6)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter(m['fmt']))
    ax.set_title(f"{'abcd'[j]}  {m['short']}", fontsize=7.2, fontweight='bold', loc='left', pad=3)
cax = fig.add_axes([0.08, 0.215, 0.36, 0.025])
cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation='horizontal', ticks=EDGES[1:-1])
cb.ax.set_xticklabels(['0.45', '1', '2', '4', '6', '10'], fontsize=6.5)
cb.set_label('Median regulatory CI, onsite tail-gas power (kgCO$_2$eq/kgH$_2$)', fontsize=7)
h = [Line2D([], [], color=c, lw=1.5) for _, _, c in PW] + [Line2D([], [], color='#555', lw=lw, ls=ls, dash_capstyle='round') for ls, lw in [((0, (0.1, 2.0)), 1.9), ('-', 1.3)]]
fig.legend(h, [l for _, l, _ in PW] + ['CI = 0.45', 'CI = 4.0'], fontsize=6.5, ncol=3, loc='lower right',
           bbox_to_anchor=(0.99, 0.1), frameon=False, title='Median CI contour by power source', title_fontsize=7)
if os.environ.get('FOOTNOTE'):  # footnote moved to the manuscript caption
  fig.text(0.01, 0.005, 'Regulatory CI (no H$_2$ leakage). A missing line means that source stays on one side of the value everywhere. Hatched: above 100 mol%. Empty cells filled from neighbours.\n'
         + ('Hydrogen-rich: trials that reinject surplus tail gas (burning it never meets 0.45); y-axis is PSA feed pressure, the next continuous driver after H$_2$.'
          if os.environ.get('ALT_PSA') else 'Hydrogen-rich: bands by fate of surplus PSA tail gas; vertical ticks mark where each source\'s median CI crosses 0.45 or 4.0.'),
         fontsize=5.4, color='#555')
plt.subplots_adjust(left=0.085, right=0.99, top=0.9, bottom=0.44, wspace=0.42)
plt.savefig(OUT + '.png', dpi=300); plt.savefig(OUT + '.pdf')
pd.DataFrame(rows).to_csv(OUT + '_cells.csv', index=False)
print('filled from neighbours:', filled)
