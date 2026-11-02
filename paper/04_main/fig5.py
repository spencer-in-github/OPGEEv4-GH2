"""Fig. 5: composition envelopes of P(qualify), regulatory CI, by power source.
Cells: P(regulatory CI <= threshold) with onsite tail-gas power, binned trials (count in each cell).
Lines: 50% P(qualify) boundary for each power source, from Gaussian-kernel-smoothed P over trials.
Hydrogen-rich column: trials that reinject surplus tail gas, y = PSA feed pressure (the next continuous driver after H2).
usage: fig5.py PER_TRIAL_CSV OUTPREFIX"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
import numpy as np, pandas as pd, matplotlib, matplotlib.ticker
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maps_common import MAPS, smooth, hatch_above_100, fields, FATE, BANDS, fate_band, crossings_1d, fate_axes, fate_fields
if not os.environ.get('ALT_PSA'): MAPS = [FATE] + MAPS[1:]
ARG = sys.argv[1:] or [str(POWER / 'per_trial_ci_by_power_source.csv'), str(FIG / 'fig5_composition_envelopes')]
d = pd.read_csv(ARG[0]).dropna(subset=['onsite_reg', 'grid_reg']); OUT = ARG[1]
blue = LinearSegmentedColormap.from_list('b', ['#f4f8fd', '#cde2fb', '#86b6ef', '#3987e5', '#1c5cab', '#0d366b'])
PW = [('onsite', 'Onsite tail gas', '#111111'), ('renewable', 'Renewable', '#1a9850'),
      ('grid', 'Grid (US avg)', '#d95f02'), ('diesel', 'Diesel', '#b5179e')]
TH = [(0.45, 'US 45V top tier, 0.45'), (4.0, 'US/Korea/Canada cut-off, 4.0')]
rows, bnd = [], []
fig, axes = plt.subplots(2, 4, figsize=(7.2, 5.0))
for j, m in enumerate(MAPS):
    if m.get('kind') == 'fate':
        s = m['sel'](d); x = s.gas_comp_H2.values; band = fate_band(s); xb = m['xb']; gx = np.linspace(xb[0], xb[-1], 401)
        for i, (t, tl) in enumerate(TH):
            ax = axes[i, j]
            for b, bl in BANDS:
                inb = band == b; q = (s.onsite_reg.values <= t)
                for a0, a1 in zip(xb[:-1], xb[1:]):
                    k = inb & (x >= a0) & (x < a1); n = k.sum()
                    if n == 0: continue
                    p = q[k].mean()
                    ax.add_patch(Rectangle((a0, b), a1 - a0, 1, facecolor=blue(p), edgecolor='white', lw=0.5))
                    ax.text((a0 + a1) / 2, b + 0.5, str(n), ha='center', va='center', fontsize=3.6, color='white' if p > .55 else '#333')
                    rows.append(dict(map='Hydrogen-rich, ' + bl.replace('\n', ' '), threshold=t, h2_lo=a0, y_lo=b, n=n,
                                     **{f'P_{pw}': (s[f'{pw}_reg'].values[k] <= t).mean() for pw, _, _ in PW}))
                allq, noneq = [], []
                for pw, lab, c in PW:
                    xs, P = crossings_1d(x[inb], (s[f'{pw}_reg'].values[inb] <= t).astype(float), gx, m['hx'])
                    short = lab.split(' (')[0].replace(' tail gas', '').lower()
                    bnd.append(dict(map='Hydrogen-rich, ' + bl.replace('\n', ' '), threshold=t, power=pw, h2=None,
                                    boundary_y=None, crossing_h2=';'.join(f'{v:.1f}' for v in xs),
                                    side='' if xs else ('>50% everywhere' if np.nanmin(P) >= .5 else '<50% everywhere')))
                    if not xs:
                        (allq if np.nanmin(P) >= .5 else noneq).append(short); continue
                    for xc in xs: ax.plot([xc, xc], [b + 0.04, b + 0.96], color=c, lw=1.6, zorder=5)
                note = '; '.join(([f"> 50%: {', '.join(allq)}"] if allq else []) + ([f"< 50%: {', '.join(noneq)}"] if noneq else []))
                if note:
                    ax.text(50.8, b + 0.94, note, fontsize=4.4, va='top', ha='left', zorder=7,
                            bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='#bbb', lw=0.4, alpha=0.92))
            fate_axes(ax); fate_fields(ax); ax.set_xlim(xb[0], xb[-1])
            ax.set_xlabel('H$_2$ (mol%)' if i == 1 else '', fontsize=7.5)
            if i == 0: ax.set_xticklabels([])
            ax.set_ylabel(f'{tl}\n\n' + m['ylab'], fontsize=7, labelpad=1); ax.tick_params(labelsize=6)
            L = 'abcdefgh'[i * 4 + j]
            ax.set_title(f"{L}  {m['short']}" if i == 0 else L, fontsize=7.2, fontweight='bold', loc='left', pad=3)
        continue
    s = m['sel'](d); x, y = s.gas_comp_H2.values, s[m['ycol']].values
    xb, yb = m['xb'], m['yb']
    gx = np.linspace(xb[0], xb[-1], 201); gy = np.linspace(yb[0], yb[-1], 121)
    for i, (t, tl) in enumerate(TH):
        ax = axes[i, j]; q = (s.onsite_reg <= t).values
        for a0, a1 in zip(xb[:-1], xb[1:]):
            for b0, b1 in zip(yb[:-1], yb[1:]):
                k = (x >= a0) & (x < a1) & (y >= b0) & (y < b1); n = k.sum()
                if n == 0: continue
                p = q[k].mean()
                ax.add_patch(Rectangle((a0, b0), a1 - a0, b1 - b0, facecolor=blue(p), edgecolor='white', lw=0.5))
                ax.text((a0 + a1) / 2, (b0 + b1) / 2, str(n), ha='center', va='center', fontsize=3.6,
                        color='white' if p > .55 else '#333')
                rows.append(dict(map=m['title'], threshold=t, h2_lo=a0, y_lo=b0, n=n,
                                 **{f'P_{pw}': (s[f'{pw}_reg'].values[k] <= t).mean() for pw, _, _ in PW}))
        allq, noneq = [], []
        for pw, lab, c in PW:
            P = smooth(x, y, (s[f'{pw}_reg'].values <= t).astype(float), gx, gy, m['hx'], m['hy'])
            short = lab.split(' (')[0].replace(' tail gas', '').lower()
            if np.nanmin(P) >= .5: allq.append(short); continue
            if np.nanmax(P) <= .5: noneq.append(short); continue
            for hx in range(50, int(xb[-1]) + 1, 5):
                kk = np.argmin(abs(gx - hx)); cc = P[:, kk]; ok = ~np.isnan(cc)
                cr = np.where(ok[:-1] & ok[1:] & ((cc[:-1] - .5) * (cc[1:] - .5) < 0))[0]
                bnd.append(dict(map=m['title'], threshold=t, power=pw, h2=hx, boundary_y=';'.join(f'{gy[c_]:.1f}' for c_ in cr)))
            ax.contour(gx, gy, P, levels=[.5], colors=[c], linewidths=1.4, zorder=4)
        hatch_above_100(ax, m); fields(ax, m)
        note = '\n'.join(([f"> 50% everywhere: {', '.join(allq)}"] if allq else []) +
                         ([f"< 50% everywhere: {', '.join(noneq)}"] if noneq else []))
        if note:
            ax.text(0.02, 0.98, note, transform=ax.transAxes, fontsize=4.6, va='top', ha='left', zorder=7,
                    bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='#bbb', lw=0.5, alpha=0.92))
        ax.set_xlim(xb[0], xb[-1]); ax.set_ylim(yb[0], yb[-1])
        ax.set_xlabel('H$_2$ (mol%)' if i == 1 else '', fontsize=7.5)
        if i == 0: ax.set_xticklabels([])
        ax.set_ylabel((f'{tl}\n\n' if j == 0 else '') + m['ylab'], fontsize=7, labelpad=1)
        ax.tick_params(labelsize=6); ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter(m['fmt']))
        L = 'abcdefgh'[i * 4 + j]
        ax.set_title(f"{L}  {m['short']}" if i == 0 else L, fontsize=7.2, fontweight='bold', loc='left', pad=3)
cax = fig.add_axes([0.1, 0.12, 0.3, 0.018])
cb = fig.colorbar(plt.cm.ScalarMappable(cmap=blue, norm=plt.Normalize(0, 100)), cax=cax, orientation='horizontal')
cb.set_label('P(qualify), onsite tail-gas power (%)', fontsize=7.5); cb.ax.tick_params(labelsize=6.5)
fig.legend([Line2D([], [], color=c, lw=1.5) for _, _, c in PW], [l for _, l, _ in PW], title='50% boundary, power source',
           title_fontsize=7.5, fontsize=7, loc='lower right', bbox_to_anchor=(0.98, 0.05), ncol=2, frameon=False)
fig.text(0.01, 0.005, 'Regulatory CI (no H$_2$ leakage). Numbers: trials per cell. Hatched: above 100 mol%. '
         + ('Hydrogen-rich: trials that reinject surplus tail gas; burning it instead never meets 0.45 under any power source.' if os.environ.get('ALT_PSA') else
            'Hydrogen-rich: bands by fate of surplus PSA tail gas; vertical lines mark where a source crosses 50%.') +
         '\nOff map: Zambales (39–55% CH$_4$), S. Australia bores (< 1% CO$_2$), Iceland geothermal (14% H$_2$, 63% CO$_2$).',
         fontsize=5.4, color='#555')
plt.subplots_adjust(left=0.085, right=0.99, top=0.94, bottom=0.25, hspace=0.12, wspace=0.42)
plt.savefig(OUT + '.png', dpi=300); plt.savefig(OUT + '.pdf')
pd.DataFrame(rows).to_csv(OUT + '_cells.csv', index=False)
pd.DataFrame(bnd).to_csv(OUT + '_boundaries.csv', index=False)
