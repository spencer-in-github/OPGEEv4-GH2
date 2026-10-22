"""Fig. 5: composition envelopes of P(qualify), regulatory CI, by power source.
Cells: P(regulatory CI <= threshold) with onsite tail-gas power, binned trials (count in each cell).
Lines: 50% P(qualify) boundary for each power source, from Gaussian-kernel-smoothed P over trials.
usage: fig5.py PER_TRIAL_CSV OUTPREFIX [acid_split]"""
import sys
import numpy as np, pandas as pd, matplotlib, matplotlib.ticker
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, Polygon
from matplotlib.lines import Line2D
d = pd.read_csv(sys.argv[1]); OUT = sys.argv[2]; SPLIT = len(sys.argv) > 3
d = d.dropna(subset=['onsite_reg', 'grid_reg'])
blue = LinearSegmentedColormap.from_list('b', ['#f4f8fd', '#cde2fb', '#86b6ef', '#3987e5', '#1c5cab', '#0d366b'])
PW = [('onsite', 'Onsite tail gas', '#111111', '-'), ('renewable', 'Renewable', '#1a9850', '-'),
      ('grid', 'Grid (US avg)', '#d95f02', '-'), ('diesel', 'Diesel', '#7b3294', '-')]
TH = [(0.45, 'US 45V top tier, 0.45'), (4.0, 'US/Korea/Canada cut-off, 4.0')]
H2B = np.arange(50, 95.1, 5)
MAPS = [('CH4-bearing', 'gas_comp_C1', 'Methane (mol%)', np.arange(2, 20.1, 2), 2.0, 'Methane-bearing'),
        ('acid_dehyd_withGWP', 'gas_comp_CO2', 'CO$_2$ (mol%)', np.arange(0, 20.1, 2), None, 'Acid, dehydration–PSA'),
            ('acid_agr_withGWP', 'gas_comp_CO2', 'CO$_2$ (mol%)', np.arange(0, 20.1, 2), None, 'Acid, amine AGR')]
HX, HY = 4.0, 2.0      # kernel bandwidths (mol%)


def smooth(x, y, ok, gx, gy):
    X, Y = np.meshgrid(gx, gy)
    w = np.exp(-0.5 * (((X[..., None] - x) / HX) ** 2 + ((Y[..., None] - y) / HY) ** 2))
    ws = w.sum(-1)
    return (w * ok).sum(-1) / np.where(ws > 0, ws, np.nan), ws


rows = []; bnd = []
fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.7), sharex=True)
for j, (key, col, ylab, yb, other, title) in enumerate(MAPS):
    s = d[d.config == key] if key.endswith('GWP') else d[d.regime == key]
    x, y = s.gas_comp_H2.values, s[col].values
    gx = np.linspace(50, 95, 181); gy = np.linspace(yb[0], yb[-1], 121)
    for i, (t, tl) in enumerate(TH):
        ax = axes[i, j]
        q = (s.onsite_reg <= t).values
        for a0, a1 in zip(H2B[:-1], H2B[1:]):
            for b0, b1 in zip(yb[:-1], yb[1:]):
                m = (x >= a0) & (x < a1) & (y >= b0) & (y < b1)
                n = m.sum()
                if n == 0: continue
                p = q[m].mean()
                ax.add_patch(Rectangle((a0, b0), a1 - a0, b1 - b0, facecolor=blue(p), edgecolor='white', lw=0.6))
                ax.text((a0 + a1) / 2, (b0 + b1) / 2, str(n), ha='center', va='center', fontsize=4.2,
                        color='white' if p > .55 else '#333')
                row = dict(map=title, threshold=t, h2_lo=a0, imp_lo=b0, n=n)
                for pw, *_ in PW: row[f'P_{pw}'] = (s[f'{pw}_reg'].values[m] <= t).mean()
                rows.append(row)
        allq, noneq = [], []
        for pw, lab, c, ls in PW:
            P, ws = smooth(x, y, (s[f'{pw}_reg'].values <= t).astype(float), gx, gy)
            P = np.where(ws > 1.0, P, np.nan)
            if np.nanmin(P) >= .5: allq.append(lab.split(' (')[0].lower()); continue
            if np.nanmax(P) <= .5: noneq.append(lab.split(' (')[0].lower()); continue
            for hx in [50, 55, 60, 65, 70, 75, 80, 85, 90]:
                k = np.argmin(abs(gx - hx)); col_ = P[:, k]; ok_ = ~np.isnan(col_)
                cr = np.where(ok_[:-1] & ok_[1:] & ((col_[:-1] - .5) * (col_[1:] - .5) < 0))[0]
                bnd.append(dict(map=title, threshold=t, power=pw, h2=hx,
                                boundary_impurity=';'.join(f'{gy[c]:.1f}' for c in cr)))
            if True:
                ax.contour(gx, gy, P, levels=[.5], colors=[c], linewidths=1.6 if pw == 'onsite' else 1.3, linestyles=ls)
        # composition above 100 mol%
        top = 100 - (other if other is not None else 0.1 + 1.0)   # CH4 map: CO2 2%; acid map: CH4 0.1 + mean H2S ~1
        ax.add_patch(Polygon([(top - yb[-1], yb[-1]), (95, yb[-1]), (95, top - 95)], closed=True, facecolor='#e8e8e8',
                             edgecolor='#aaa', hatch='///', lw=0, zorder=2))
        note = '\n'.join(([f"> 50% everywhere: {', '.join(allq)}"] if allq else []) +
                         ([f"< 50% everywhere: {', '.join(noneq)}"] if noneq else []))
        if note:
            ax.text(0.02, 0.98, note, transform=ax.transAxes, fontsize=5.3, va='top', ha='left', zorder=7,
                    bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='#bbb', lw=0.5, alpha=0.92))
        if key == 'CH4-bearing':
            ax.plot(84, 13, marker='*', ms=9, mfc='#ffd166', mec='#222', mew=0.8, zorder=5)
            ax.annotate('Bulqizë', (84, 13), (73, 15.2), fontsize=6.5, zorder=6, bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.85), arrowprops=dict(arrowstyle='-', lw=0.6))
        ax.set_xlim(50, 95); ax.set_ylim(yb[0], yb[-1])
        if i == 1: ax.set_xlabel('Hydrogen (mol%)', fontsize=8.5)
        if j == 0: ax.set_ylabel(f'{tl}\n\n{ylab}', fontsize=8)
        elif j == 1: ax.set_ylabel(ylab, fontsize=8, labelpad=1)
        ax.tick_params(labelsize=6.5); ax.set_yticks(np.arange(yb[0] if yb[0] % 4 == 0 else yb[0], yb[-1] + 0.1, 4 if yb[0] == 0 else 2) if False else ax.get_yticks()); ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter('%g'))
        if i == 0: ax.set_title(title, fontsize=8.5, fontweight='bold')
        ax.text(0.01, 1.01, 'abcdef'[i * 3 + j], transform=ax.transAxes, fontsize=10, fontweight='bold', va='bottom')
sm = plt.cm.ScalarMappable(cmap=blue, norm=plt.Normalize(0, 100))
cax = fig.add_axes([0.12, 0.115, 0.3, 0.018]); cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
cb.set_label('P(qualify), onsite tail-gas power (%)', fontsize=8); cb.ax.tick_params(labelsize=7)
h = [Line2D([], [], color=c, lw=1.5, ls=ls) for _, _, c, ls in PW]
fig.legend(h, [f'{l}' for _, l, _, _ in PW], title='50% boundary, power source', title_fontsize=8, fontsize=7.5,
           loc='lower right', bbox_to_anchor=(0.97, 0.045), ncol=2, frameon=False)
fig.text(0.01, 0.005, 'Regulatory CI (no H$_2$ leakage). Numbers: trials per cell. Hatched: composition above 100 mol%. Off map: Zambales (39–55% CH$_4$), '
         'Bourakébougou and Kansas (CH$_4$ < 2%, H$_2$-rich regime),\nS. Australia bores (< 1% CO$_2$, below sampled range), Iceland geothermal (14% H$_2$, 63% CO$_2$).',
         fontsize=5.8, color='#555')
plt.subplots_adjust(left=0.1, right=0.99, top=0.94, bottom=0.25, hspace=0.12, wspace=0.28)
plt.savefig(OUT + '.png', dpi=300); plt.savefig(OUT + '.pdf')
pd.DataFrame(rows).to_csv(OUT + '_cells.csv', index=False)
pd.DataFrame(bnd).to_csv(OUT + '_boundaries.csv', index=False)
