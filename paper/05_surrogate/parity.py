"""Parity plot of the R5 surrogate on held-out trials. usage: python parity.py [OUTDIR holding test_predictions.csv, default outputs/surrogate]"""
import sys, os, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import POWER, OUT as OUTDIR, FIG
SUR = OUTDIR / 'surrogate'
O = sys.argv[1] if len(sys.argv) > 1 else str(SUR); t = pd.read_csv(f'{O}/test_predictions.csv'); t = t[t.basis == 'regulatory']
REG = lambda c: 'H2-rich' if c.startswith('H2') else 'CH4-bearing' if c.startswith('CH4') else 'Acid-bearing'
col = {'H2-rich': '#1c5cab', 'CH4-bearing': '#1a9850', 'Acid-bearing': '#d95f02'}
fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.1), sharey=True)
for ax, pw in zip(axs, ['onsite', 'renewable', 'grid', 'diesel']):
    x = t[t.power == pw]
    for g in col:
        s = x[x.config.map(REG) == g]; ax.scatter(s.opgee, s.surrogate, s=2, alpha=.5, color=col[g], label=g, lw=0)
    ax.plot([.02, 40], [.02, 40], color='#333', lw=.6); ax.set_xscale('log'); ax.set_yscale('log')
    for v in [.45, 4]: ax.axvline(v, color='#aaa', lw=.5, ls='--'); ax.axhline(v, color='#aaa', lw=.5, ls='--')
    ax.set_xlim(.02, 40); ax.set_ylim(.02, 40); ax.set_title(pw, fontsize=8); ax.tick_params(labelsize=6)
    ax.set_xlabel('OPGEE CI', fontsize=7)
axs[0].set_ylabel('Surrogate CI', fontsize=7); axs[0].legend(fontsize=5.5, markerscale=3, frameon=False)
plt.tight_layout(); plt.savefig(f'{O}/fig_parity.png', dpi=300); plt.savefig(f'{O}/fig_parity.pdf')
