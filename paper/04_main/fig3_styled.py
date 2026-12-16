"""Fig. 3a/3b in the Fig. 2 house style (full frame, inward ticks, 0.8 pt lines, Inter 9 pt, bold panel letters,
no in-figure footnote). Data/logic as fig3.py (final 5,186 wellsite_leak_mc trials, CH4 burn-all panel, linear axis).
usage: fig3_styled.py PER_TRIAL_R3R4_CSV OUTDIR"""
import pandas as pd, numpy as np, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
EF_GRID, EF_RENEW, EF_DIESEL = 365.0, 29.5, (78491 + 19559.27325) / 0.35 / 293.07107
ARG = sys.argv[1:] or [str(OUTDIR / 'power' / 'per_trial_r3r4.csv'), str(FIG)]
out = ARG[1]
T = pd.read_csv(ARG[0])
LW = 0.8
plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 9, "pdf.fonttype": 42, "axes.spines.top": True, "axes.spines.right": True,
                     "axes.edgecolor": "#222", "axes.linewidth": LW, "xtick.direction": "in", "ytick.direction": "in",
                     "xtick.major.width": LW, "ytick.major.width": LW, "xtick.color": "#222", "ytick.color": "#222",
                     "axes.labelcolor": "#222", "xtick.top": False, "ytick.right": False})
INK = '#222'; TG = '#8a4fbf'; THR = '#e34948'
# Fig. 2 configuration colours
CC = {1: "#2a78d6", 2: "#1baf7a", 3: "#eda100", 4: "#eb6834", 5: "#e87ba4", 6: "#6a3d9a"}
SC = ['onsite', 'renewable', 'grid', 'diesel']
COL = {'onsite': '#2a78d6', 'renewable': '#1baf7a', 'grid': '#eb6834', 'diesel': '#eda100'}
MED = {s: '#ffffff' for s in ['onsite', 'renewable', 'grid', 'diesel']}
NAME = {'onsite': 'Onsite tail-gas to electricity', 'renewable': f'Average renewable electricity ({EF_RENEW:g} g CO$_2$e/kWh)',
        'grid': f'Average US grid electricity ({EF_GRID:.0f} g CO$_2$e/kWh)', 'diesel': f'Diesel generator ({EF_DIESEL:.0f} g CO$_2$e/kWh)'}

def panel(r):
    if r.regime == 'H2-rich': return 'H2 ' + r.fate
    if r.regime == 'CH4-bearing': return 'CH4 reinject'
    return {'acid_agr_withGWP': 'AGR', 'acid_dehyd_withGWP': 'DEHYD'}[r.config]
T['panel'] = T.apply(panel, axis=1)
c = T[T.regime == 'CH4-bearing'].copy(); c['burn_all'] = c.burnall_onsite
c['onsite'] = c.ext_noelec = c.burn_all
for s, ef in [('renewable', EF_RENEW), ('grid', EF_GRID), ('diesel', EF_DIESEL)]: c[s] = c.burn_all + c.kWh_per_kg * ef / 1000
c['panel'] = 'CH4 burn'
T = pd.concat([T, c.drop(columns='burn_all')], ignore_index=True)
# (key, two-line label, one-line label, configuration numbers)
PAN = [('H2 reinject', '(1)+(2) H$_2$-rich\nreinject surplus', '(1)+(2) H$_2$-rich, reinject surplus', [1, 2]),
       ('H2 burn', '(1)+(2) H$_2$-rich\nburn all tail gas', '(1)+(2) H$_2$-rich, burn all tail gas', [1, 2]),
       ('CH4 reinject', '(3)+(4) CH$_4$-bearing\nreinject surplus', '(3)+(4) CH$_4$-bearing, reinject surplus', [3, 4]),
       ('CH4 burn', '(3)+(4) CH$_4$-bearing\nburn all tail gas', '(3)+(4) CH$_4$-bearing, burn all tail gas', [3, 4]),
       ('AGR', '(5) Acid\namine AGR', '(5) Acid, amine AGR', [5]),
       ('DEHYD', '(6) Acid\ndehydration–PSA', '(6) Acid, dehydration–PSA', [6])]

# ---- Fig 3a
fig, ax = plt.subplots(figsize=(8.0, 3.6))
w = 0.18; YCAP = 8.0
for i, s in enumerate(SC):
    for j, (k, *_ ) in enumerate(PAN):
        v = T[T.panel == k][s]; x = j + (i - 1.5) * (w + 0.02)
        lo, hi, m, med = v.quantile(.05), v.quantile(.95), v.mean(), v.median()
        q1, q3 = v.quantile(.25), v.quantile(.75)
        ax.plot([x, x], [lo, min(hi, YCAP)], color=INK, lw=LW, zorder=2)
        if hi > YCAP:
            ax.plot(x, YCAP, marker='^', ms=3.5, color=INK, zorder=2, clip_on=False)
            lab = f'{hi:.1f}' + (f'\nμ {m:.1f}' if m > YCAP else '') + (f'\nmed {med:.1f}' if med > YCAP else '')
            ax.text(x + (0.05 if '\n' in lab else 0), YCAP + 0.17, lab, ha='center', va='bottom', fontsize=5.5, color=INK, linespacing=1.1)
        else:
            ax.plot([x - w / 4, x + w / 4], [hi, hi], color=INK, lw=LW, zorder=2)
        ax.plot([x - w / 4, x + w / 4], [lo, lo], color=INK, lw=LW, zorder=2)
        ax.add_patch(plt.Rectangle((x - w / 2, q1), w, min(q3, YCAP) - q1, facecolor=COL[s], edgecolor=INK, lw=LW, zorder=3))
        if med <= YCAP: ax.plot([x - w / 2, x + w / 2], [med, med], color=MED[s], lw=1.2, zorder=4)
        if m <= YCAP: ax.plot(x, m, 'o', ms=3.2, mfc='white', mec=INK, mew=0.8, zorder=5)
for y, l in [(0.45, '0.45'), (4.0, '4.0')]:
    ax.axhline(y, color=THR, lw=LW, ls=(0, (3, 2)), zorder=1.5)
    ax.text(-0.72, y * 1.04, l, color=THR, va='bottom', ha='left', fontsize=7)
for b in np.arange(0.5, len(PAN) - 1, 1): ax.axvline(b, color='#c9c8c3', lw=0.6, zorder=1)
ax.set_xlim(-0.75, len(PAN) - 0.5)
ax.set_xticks(range(len(PAN))); ax.tick_params(axis='x', length=0)
ax.set_xticklabels([l2 for _, l2, _, _ in PAN], fontsize=8)
for j, (k, _, _, nums) in enumerate(PAN):
    tq = T[T.panel == k].tailgas_EF.quantile([.05, .5, .95]).values
    ax.text(j, 0.975, f'Tail-gas EF (g CO$_2$e/kWh)\n{tq[1]:.0f} ({tq[0]:.0f}–{tq[2]:.0f})', transform=ax.get_xaxis_transform(), ha='center', va='top', fontsize=6.5, color=TG)
ax.set_ylabel('CI (kg CO$_2$e/kg H$_2$)')
ax.set_ylim(0, 11.6); ax.set_yticks(range(0, 9, 1))
ax.axhline(YCAP, color='#999', lw=0.6, zorder=1)
h = [plt.Rectangle((0, 0), 1, 1, fc=COL[s], ec=INK, lw=LW) for s in SC]
ax.legend(h, [NAME[s] for s in SC], ncol=2, frameon=False, loc='lower left', fontsize=8, bbox_to_anchor=(0, 1.0))
fig.text(0.008, 0.985, 'a', va='top', fontweight='bold', fontsize=11)
fig.tight_layout()
fig.savefig(f'{out}/fig3a_energy_source_ci_by_config.png', dpi=300); fig.savefig(f'{out}/fig3a_energy_source_ci_by_config.pdf'); plt.close(fig)

# ---- Fig 3b
fig, axs = plt.subplots(2, 3, figsize=(8.0, 5.2))
ORDER = [PAN[0], PAN[1], PAN[2], PAN[3], PAN[4], PAN[5]]  # column-major: H2 | CH4 | (5) over (6)
for ax, (k, _, l1, nums) in zip(axs.T.flat, ORDER):
    g = T[T.panel == k]
    tq = g.tailgas_EF.quantile([.05, .5, .95]).values
    xmax = max(1050, tq[2] * 1.08); EF = np.linspace(0, xmax, 121)
    ax.axvspan(tq[0], tq[2], color=TG, alpha=0.13, lw=0, zorder=0)
    ax.axvline(tq[1], color=TG, lw=1.0, ls=(0, (4, 2)), zorder=1)
    ax.text(tq[1], 0.96, f' tail gas\n {tq[1]:.0f} ({tq[0]:.0f}–{tq[2]:.0f})', transform=ax.get_xaxis_transform(), color=TG, fontsize=7, va='top', ha='left')
    ax.set_xlim(-30, xmax)
    M = g.ext_noelec.values[:, None] + g.kWh_per_kg.values[:, None] * EF[None, :] / 1000
    ax.fill_between(EF, np.percentile(M, 5, 0), np.percentile(M, 95, 0), color='#9a9a9a', alpha=0.25, lw=0)
    ax.plot(EF, M.mean(0), color=INK, lw=1.4)
    on = g.onsite
    ax.axhspan(on.quantile(.05), on.quantile(.95), color=COL['onsite'], alpha=0.12, lw=0)
    ax.axhline(on.mean(), color=COL['onsite'], lw=1.4)
    for s, ef in [('renewable', EF_RENEW), ('grid', EF_GRID), ('diesel', EF_DIESEL)]:
        ax.plot(ef, g[s].mean(), 'o', ms=5, color=COL[s], mec='white', mew=1, zorder=5)
    for y in (0.45, 4.0): ax.axhline(y, color=THR, lw=LW, ls=(0, (3, 2)))
    ax.set_title(l1, fontsize=8, loc='left', color=INK, pad=6)
    ax.set_ylim(0, max(8, np.percentile(M, 95, 0).max() * 1.05) if k != 'AGR' else None)
for ax in axs[1]: ax.set_xlabel('Electricity EF (g CO$_2$e/kWh)')
for ax in axs[:, 0]: ax.set_ylabel('CI (kg CO$_2$e/kg H$_2$)')
# legend columns (filled top to bottom): external electricity | onsite tail gas | imported-power dots
blank = plt.Line2D([], [], ls='', marker='')
h = [plt.Line2D([], [], color=INK, lw=1.4), plt.Rectangle((0, 0), 1, 1, fc='#9a9a9a', alpha=.4, lw=0), plt.Line2D([], [], color=TG, lw=1.0, ls=(0, (4, 2))),
     plt.Line2D([], [], color=COL['onsite'], lw=1.4), plt.Rectangle((0, 0), 1, 1, fc=COL['onsite'], alpha=.2, lw=0), blank] + \
    [plt.Line2D([], [], marker='o', ls='', color=COL[s], mec='white', ms=5) for s in ['renewable', 'grid', 'diesel']]
fig.legend(h, ['External electricity, mean', 'External electricity, P5–P95', 'Tail-gas power EF, median (shaded P5–P95)',
               'Onsite tail-gas to electricity, mean', 'Onsite tail-gas to electricity, P5–P95', '',
               'Average renewable electricity', 'Average US grid electricity', 'Diesel generator'],
           ncol=3, frameon=False, fontsize=7.5, loc='upper left', bbox_to_anchor=(0.04, 1.0))
fig.text(0.008, 0.985, 'b', fontweight='bold', fontsize=11, va='top')
fig.tight_layout(rect=(0, 0, 1, 0.88), h_pad=1.2)
fig.savefig(f'{out}/fig3b_ci_vs_electricity_ef.png', dpi=300); fig.savefig(f'{out}/fig3b_ci_vs_electricity_ef.pdf'); plt.close(fig)
print('figures written')
