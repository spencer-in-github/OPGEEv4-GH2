"""Shared map definitions for Fig. 5 (P(qualify) envelopes) and its median-CI companion."""
import numpy as np
from matplotlib.patches import Polygon
SUC = 'PsaPreCompressor.suction_pressure'
MAPS = [
    dict(title='Hydrogen-rich (reinject surplus)', short='Hydrogen-rich', sel=lambda d: d[(d.regime == 'H2-rich') & (d.onsite_generation_waste_gas_reinjection == 1)],
         ycol=SUC, ylab='PSA feed pressure (psia)', xb=np.arange(50, 100.1, 5), yb=np.linspace(64.7, 500, 10),
         hx=4.0, hy=50.0, top=None, fmt='%d'),
    dict(title='Methane-bearing', short='Methane-bearing', sel=lambda d: d[d.regime == 'CH4-bearing'], ycol='gas_comp_C1', ylab='Methane (mol%)',
         xb=np.arange(50, 95.1, 5), yb=np.arange(2, 20.1, 2), hx=4.0, hy=2.0, top=98.0, fmt='%g'),
    dict(title='Acid, dehydration–PSA', short='Acid, dehyd.–PSA', sel=lambda d: d[d.config == 'acid_dehyd_withGWP'], ycol='gas_comp_CO2', ylab='CO$_2$ (mol%)',
         xb=np.arange(50, 95.1, 5), yb=np.arange(0, 20.1, 2), hx=4.0, hy=2.0, top=98.9, fmt='%g'),
    dict(title='Acid, amine AGR', short='Acid, amine AGR', sel=lambda d: d[d.config == 'acid_agr_withGWP'], ycol='gas_comp_CO2', ylab='CO$_2$ (mol%)',
         xb=np.arange(50, 95.1, 5), yb=np.arange(0, 20.1, 2), hx=4.0, hy=2.0, top=98.9, fmt='%g')]


def smooth(x, y, ok, gx, gy, hx, hy):
    """Gaussian-kernel mean of ok on the grid; NaN where the kernel weight is below one trial."""
    X, Y = np.meshgrid(gx, gy)
    w = np.exp(-0.5 * (((X[..., None] - x) / hx) ** 2 + ((Y[..., None] - y) / hy) ** 2)); ws = w.sum(-1)
    return np.where(ws > 1.0, (w * ok).sum(-1) / np.where(ws > 0, ws, np.nan), np.nan)


def hatch_above_100(ax, m):
    """Grey out compositions above 100 mol% (H2 + impurity > top)."""
    if m['top'] is None: return
    y1, x1 = m['yb'][-1], m['xb'][-1]
    ax.add_patch(Polygon([(m['top'] - y1, y1), (x1, y1), (x1, m['top'] - x1)], closed=True, facecolor='#eee',
                         edgecolor='#aaa', hatch='///', lw=0, zorder=2))


def fields(ax, m):
    """Known accumulations: Bulqizë on the methane map; Kansas range and Bourakébougou on the hydrogen-rich map."""
    if m['title'] == 'Methane-bearing':
        ax.plot(84, 13, marker='*', ms=9, mfc='#ffd166', mec='#222', mew=0.8, zorder=6)
        ax.annotate('Bulqizë', (84, 13), (72, 16.3), fontsize=6.3, zorder=6, arrowprops=dict(arrowstyle='-', lw=0.6),
                    bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.85))
    if m['title'].startswith('Hydrogen-rich'):
        y = m['yb'][0] + 0.035 * (m['yb'][-1] - m['yb'][0])
        ax.annotate('', (50, y), (92, y), arrowprops=dict(arrowstyle='|-|,widthA=0.25,widthB=0.25', lw=1.0, color='#222'), zorder=6)
        ax.text(71, y, 'Kansas', fontsize=5.5, ha='center', va='bottom', zorder=6,
                bbox=dict(boxstyle='round,pad=0.1', fc='white', ec='none', alpha=0.85))
        ax.plot(98, y, marker='*', ms=9, mfc='#ffd166', mec='#222', mew=0.8, zorder=6, clip_on=False)
        ax.text(97, y + 0.05 * (m['yb'][-1] - m['yb'][0]), 'Bourakébougou', fontsize=5.3, ha='right', va='bottom', zorder=6,
                bbox=dict(boxstyle='round,pad=0.1', fc='white', ec='none', alpha=0.85))
