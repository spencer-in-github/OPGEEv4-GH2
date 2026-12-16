"""Supplementary figure: embodied-emission CI by configuration (onsite tail-gas power), next to the base-case CI.
Run embodied_emissions.py first."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import OUT as OUTROOT, FIG

S = pd.read_csv(OUTROOT / 'embodied' / 'embodied_summary.csv', index_col=0)
plt.rcParams.update({'font.size': 7, 'axes.spines.top': False, 'axes.spines.right': False})
LAB = ['(1) H₂-rich,\nhigh P', '(2) H₂-rich,\nlow P', '(3) CH₄-bearing,\nhigh P', '(4) CH₄-bearing,\nlow P',
       '(5) Acid-bearing,\namine AGR', '(6) Acid-bearing,\ndehydration–PSA', 'All\ndevelopments']
PARTS = [('CI_well_steel_mean', 'Well casing and tubing steel', '#2f4b7c'),
         ('CI_well_cement_mud_mean', 'Well cement and drilling mud', '#7a9cc6'),
         ('CI_surface_mean', 'Surface equipment and piping', '#e3a33b'),
         ('CI_transport_mean', 'Material transport', '#c9c9c9')]

x = np.arange(len(S)); w = 0.36
fig, ax = plt.subplots(figsize=(7.2, 3.3))
ax.bar(x - w / 2, S.CI_base_mean, w, color='#8c8c8c', label='Base-case CI (embodied excluded)')
bottom = np.zeros(len(S))
for col, lab, c in PARTS:
    ax.bar(x + w / 2, S[col], w, bottom=bottom, color=c, label=lab)
    bottom += S[col].values
lo, hi = S.CI_embodied_simple_mean, S.CI_embodied_complex_mean
ax.errorbar(x + w / 2, S.CI_embodied_mean, yerr=[S.CI_embodied_mean - lo, hi - S.CI_embodied_mean],
            fmt='none', ecolor='k', elinewidth=.6, capsize=2, label='Simple–complex well design')
for i, (m, b, p) in enumerate(zip(S.CI_embodied_mean, S.CI_base_mean, S.increase_of_mean_CI_pct)):
    ax.text(x[i] + w / 2, hi.iloc[i] + 0.06, f'+{p:.0f}%', ha='center', va='bottom', fontsize=6.5)
    ax.text(x[i] - w / 2, b + 0.04, f'{b:.2f}', ha='center', va='bottom', fontsize=6, color='#444')
ax.axvline(len(S) - 1.5, color='#bbb', lw=.5)
ax.set_xticks(x); ax.set_xticklabels(LAB)
ax.set_ylabel('Mean CI (kgCO₂eq/kgH₂)')
ax.set_ylim(0, max(S.CI_base_mean.max(), hi.max()) * 1.12)
ax.legend(frameon=False, fontsize=6, loc='upper left', ncol=2)
plt.tight_layout()
plt.savefig(FIG / 'figS_embodied.png', dpi=300); plt.savefig(FIG / 'figS_embodied.pdf')
print('saved', FIG / 'figS_embodied.png')
