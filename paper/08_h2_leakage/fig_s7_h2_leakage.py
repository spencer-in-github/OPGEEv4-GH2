"""Supplementary Fig. 7: sensitivity of climate-complete CI to the site-wide hydrogen leak rate (GWP100 fixed
at 11.6) and, separately, to the hydrogen GWP (each development's modelled leak rate).
Run note7_h2_leakage.py first."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from note7_h2_leakage import CONFIGS, GWP0, load

import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import OUT as OUTROOT, FIG
OUT = OUTROOT / "h2_leakage"
plt.rcParams.update({'font.size': 7, 'axes.spines.top': False, 'axes.spines.right': False})
COL = dict(zip(CONFIGS.values(), ['#1c5cab', '#6fa3e0', '#1a9850', '#7fcf8f', '#d95f02', '#f5a35c']))
LS = dict(zip(CONFIGS.values(), ['-', '--', '-', '--', '-', '--']))
POWER = [("onsite", "onsite tail-gas power"), ("renewable", "renewable power")]
POW = {"onsite": "Onsite tail-gas power", "renewable": "Renewable power"}

fig, axs = plt.subplots(4, 2, figsize=(7.2, 9.0))
for i, (power, pname) in enumerate(POWER):
    sw = pd.read_csv(OUT / f"note7_h2_leakage_sweep_{power}.csv")
    gw = pd.read_csv(OUT / f"note7_gwp_sweep_{power}.csv")
    d = load(power)
    aC, aS = axs[i, 0], axs[i + 2, 0]          # leak-rate sweep
    bC, bS = axs[i, 1], axs[i + 2, 1]          # GWP sweep
    for lab in CONFIGS.values():
        s = sw[(sw.group == lab) & np.isclose(sw.gwp, GWP0)].sort_values("L")
        x = 100 * s.L.values
        kw = dict(color=COL[lab], ls=LS[lab], lw=1)
        aC.plot(x, s.mean_ci, label=lab, **kw)
        aS.plot(x, 100 * s["share_le_0.45"], **kw)
        L0 = 100 * np.median(d.L0[d.label == lab])
        aC.plot(L0, np.interp(L0, x, s.mean_ci), 'o', ms=3, color=COL[lab], mec='k', mew=.4)
        g = gw[gw.group == lab].sort_values("gwp")
        bC.plot(g.gwp, g.mean_ci, **kw)
        bS.plot(g.gwp, 100 * g["share_le_0.45"], **kw)
    for ax in (aC, bC):
        for v in (0.45, 2.4, 4.0):
            ax.axhline(v, color='#888', lw=.5, ls=':')
        ax.set_ylim(0, 6); ax.set_ylabel(f'{POW[power]}\nmean CI (kgCO₂eq/kgH₂)')
    for ax in (aS, bS):
        ax.set_ylim(0, 100); ax.set_ylabel(f'{POW[power]}\nshare ≤ 0.45 kgCO₂eq/kgH₂ (%)')
    for v in (0.45, 2.4, 4.0):
        aC.text(10, v, f' {v}', va='center', ha='left', fontsize=6, color='#555')
    for ax in (bC, bS):
        for v, t in ((11.6, 'GWP₁₀₀'), (37.3, 'GWP₂₀')):
            ax.axvline(v, color='#888', lw=.5, ls=':')
            ax.text(v, ax.get_ylim()[1], t, ha='center', va='bottom', fontsize=6, color='#555')
for ax in axs[:, 0]:
    ax.set_xlim(0, 10); ax.set_xlabel('Site-wide hydrogen leak rate (% of hydrogen handled)')
for ax in axs[:, 1]:
    ax.set_xlim(0, 40); ax.set_xlabel('Hydrogen GWP (dimensionless)')
axs[0, 0].set_title('Leak rate varied, GWP₁₀₀ = 11.6', fontsize=7.5, pad=10)
axs[0, 1].set_title('GWP varied, modelled leak rates', fontsize=7.5, pad=10)
for k, ax in enumerate(axs.flat):
    ax.text(-0.17, 1.04, 'abcdefgh'[k], transform=ax.transAxes, fontweight='bold', fontsize=8)
h, l = axs[0, 0].get_legend_handles_labels(); axs[2, 1].legend(h, l, frameon=False, fontsize=6, loc='upper right')
plt.tight_layout(h_pad=1.2, w_pad=2)
plt.savefig(FIG / 'figS7_h2_leakage.png', dpi=300); plt.savefig(FIG / 'figS7_h2_leakage.pdf')
