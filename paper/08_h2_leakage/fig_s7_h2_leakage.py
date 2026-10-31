"""Supplementary Fig. 7: CI and threshold shares against site-wide hydrogen leak rate.
Run note7_h2_leakage.py first."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from note7_h2_leakage import CONFIGS, load

import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import OUT as OUTROOT, FIG
OUT = OUTROOT / "h2_leakage"
plt.rcParams.update({'font.size': 7, 'axes.spines.top': False, 'axes.spines.right': False})
COL = dict(zip(CONFIGS.values(), ['#1c5cab', '#6fa3e0', '#1a9850', '#7fcf8f', '#d95f02', '#f5a35c']))
LS = dict(zip(CONFIGS.values(), ['-', '--', '-', '--', '-', '--']))

fig, axs = plt.subplots(2, 2, figsize=(7.2, 5.0), sharex=True)
for j, (power, title) in enumerate([("onsite", "Onsite tail-gas power"), ("renewable", "Renewable power")]):
    sw = pd.read_csv(OUT / f"note7_h2_leakage_sweep_{power}.csv")
    d = load(power)
    for lab in CONFIGS.values():
        s = sw[sw.group == lab]
        mid, lo, hi = (s[s.gwp == g].sort_values("L") for g in (11.6, 6, 18))
        x = 100 * mid.L.values
        axs[0, j].fill_between(x, lo.mean_ci, hi.mean_ci, color=COL[lab], alpha=.15, lw=0)
        axs[0, j].plot(x, mid.mean_ci, color=COL[lab], ls=LS[lab], lw=1, label=lab)
        axs[1, j].fill_between(x, 100 * hi["share_le_0.45"], 100 * lo["share_le_0.45"], color=COL[lab], alpha=.15, lw=0)
        axs[1, j].plot(x, 100 * mid["share_le_0.45"], color=COL[lab], ls=LS[lab], lw=1)
        L0 = 100 * np.median(d.L0[d.label == lab])
        axs[0, j].plot(L0, np.interp(L0, x, mid.mean_ci), 'o', ms=3, color=COL[lab], mec='k', mew=.4)
    for v in (0.45, 2.4, 4.0):
        axs[0, j].axhline(v, color='#888', lw=.5, ls=':')
        axs[0, j].text(10, v, f' {v}', va='center', ha='left', fontsize=6, color='#555')
    axs[0, j].set_title(title, fontsize=7.5)
    axs[0, j].set_ylim(0, 6)
    axs[1, j].set_ylim(0, 100)
    axs[1, j].set_xlabel('Site-wide hydrogen leak rate (% of hydrogen handled)')
    axs[1, j].set_xlim(0, 10)
for i, ab in enumerate('ab'):
    axs[0, i].text(-0.15, 1.05, ab, transform=axs[0, i].transAxes, fontweight='bold', fontsize=8)
    axs[1, i].text(-0.15, 1.05, 'cd'[i], transform=axs[1, i].transAxes, fontweight='bold', fontsize=8)
axs[0, 0].set_ylabel('Mean climate-complete CI (kgCO₂eq/kgH₂)')
axs[1, 0].set_ylabel('Developments with climate-complete\nCI ≤ 0.45 kgCO₂eq/kgH₂ (%)')
h, l = axs[0, 1].get_legend_handles_labels(); axs[1, 0].legend(h, l, frameon=False, fontsize=6, loc='upper right')
for ax in axs.flat: ax.tick_params(labelbottom=True)
plt.tight_layout()
plt.savefig(FIG / 'figS7_h2_leakage.png', dpi=300); plt.savefig(FIG / 'figS7_h2_leakage.pdf')
