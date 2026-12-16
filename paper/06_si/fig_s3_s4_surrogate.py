"""Supplementary Figs. 3 (surrogate parity on held-out developments) and 4 (Sobol indices)."""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import EXTERNAL as DATA, OUT as OUTROOT, FIG, POWER, MC
OUT = OUTROOT / 'si'; OUT.mkdir(parents=True, exist_ok=True)
S, O = OUTROOT / 'surrogate', FIG
plt.rcParams.update({'font.size': 7, 'axes.spines.top': False, 'axes.spines.right': False})
REGC = {'H2-rich': '#1c5cab', 'CH4-bearing': '#1a9850', 'Acid-bearing': '#d95f02'}
REGL = {'H2-rich': 'Hydrogen-rich', 'CH4-bearing': 'Methane-bearing', 'Acid-bearing': 'Acid-bearing'}
# parity
t = pd.read_csv(f'{S}/test_predictions.csv'); t = t[t.basis == 'regulatory']
REG = lambda c: 'H2-rich' if c.startswith('H2') else 'CH4-bearing' if c.startswith('CH4') else 'Acid-bearing'
PW = {'onsite': 'Onsite tail-gas power', 'renewable': 'Renewable (29.5 gCO$_2$eq/kWh)', 'grid': 'US grid (365 gCO$_2$eq/kWh)', 'diesel': 'Diesel (956 gCO$_2$eq/kWh)'}
fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.3), sharey=True)
for ax, pw in zip(axs, PW):
    x = t[t.power == pw]
    for g in REGC:
        s = x[x.config.map(REG) == g]; ax.scatter(s.opgee, s.surrogate, s=2, alpha=.5, color=REGC[g], label=REGL[g], lw=0)
    ax.plot([.02, 40], [.02, 40], color='#333', lw=.6); ax.set_xscale('log'); ax.set_yscale('log')
    for v in [.45, 4]: ax.axvline(v, color='#aaa', lw=.5, ls='--'); ax.axhline(v, color='#aaa', lw=.5, ls='--')
    ax.set_xlim(.02, 40); ax.set_ylim(.02, 40); ax.set_title(PW[pw], fontsize=7); ax.tick_params(labelsize=6)
    ax.set_xlabel('Full-model CI (kgCO$_2$eq/kgH$_2$)', fontsize=6.5)
axs[0].set_ylabel('Surrogate CI (kgCO$_2$eq/kgH$_2$)', fontsize=6.5); axs[0].legend(fontsize=5.5, markerscale=3, frameon=False, loc='upper left')
for ax in axs:
    ax.tick_params(labelleft=True)
    for f in (ax.set_xticks, ax.set_yticks): f([0.1, 1, 10], ['0.1', '1', '10'])
plt.tight_layout(); plt.savefig(FIG / 'figS3_surrogate_parity.png', dpi=300); plt.savefig(FIG / 'figS3_surrogate_parity.pdf'); plt.close()
# sobol
d = pd.read_csv(f'{S}/sobol_indices.csv'); d = d[d.basis == 'regulatory']
NAME = {'power': 'Power source', 'reinject_surplus': 'Tail-gas fate (H$_2$-rich)', 'h2_pct': 'H$_2$ content', 'ch4_pct': 'CH$_4$ content',
        'co2_pct': 'CO$_2$ content', 'h2s_pct': 'H$_2$S content', 'design': 'Pressure design / acid treatment', 'eur_bcf_per_well': 'EUR per well',
        'psa_suction_psia': 'PSA feed-compressor suction pressure', 'psa_slip': 'PSA H$_2$ slip', 'wells': 'Production wells', 'depth_ft': 'Reservoir depth',
        'wgr': 'Water-to-gas ratio', 'pressure_gradient': 'Pressure gradient'}
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.4), sharey=True)
order = [k for k in NAME if k in set(d.input)]
from matplotlib.patches import Patch
for ax, pin, title in zip(axs, [True, False], ['a  Power source as an input', 'b  Onsite tail-gas power only']):
    x = d[d.power_input == pin]
    for j, g in enumerate(REGC):
        y = x[x.regime == g].set_index('input')
        for i, k in enumerate(order):
            if k not in y.index: continue
            yy = i + (j - 1) * 0.26
            ax.barh(yy, y.loc[k, 'ST'], height=0.25, color=REGC[g], alpha=0.85, label=REGL[g])
            ax.errorbar(y.loc[k, 'ST'], yy, xerr=y.loc[k, 'ST_conf'], fmt='none', ecolor='#333', lw=0.5, capsize=1)
            if y.loc[k, 'ST'] < 0.005: continue  # negligible: skip the dot to keep empty rows clean
            ax.plot(max(y.loc[k, 'S1'], 0), yy, marker='o', mfc='white', mec='k', ms=2.6, mew=0.6)
    ax.set_title(title, loc='left', fontsize=8); ax.set_xlim(0, 1); ax.set_xlabel('Sobol index of log$_{10}$ regulatory CI (dimensionless)')
    ax.grid(axis='x', alpha=.25)
axs[0].set_yticks(range(len(order))); axs[0].set_yticklabels([NAME[k] for k in order]); axs[0].invert_yaxis()
axs[1].legend([Patch(color=c, alpha=.85) for c in REGC.values()], list(REGL.values()), frameon=False, loc='lower right', fontsize=6.5, title='Bar: total index (whisker: 95% CI)\nDot: first-order index', title_fontsize=6)
plt.tight_layout(); plt.savefig(FIG / 'figS4_surrogate_sobol.png', dpi=300); plt.savefig(FIG / 'figS4_surrogate_sobol.pdf')
