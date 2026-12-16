"""Process flow diagrams: (a) tail gas reinjected, (b) CH4 recovered after PSA and sold, with allocation.
Electricity figures are means over the 997 methane-bearing trials (kWh per kg H2), from ch4_coproduct_per_trial.csv.
usage: pfd.py OUTDIR"""
import sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import EXTERNAL as DATA, OUT as OUTROOT, FIG, POWER, MC
OUT = OUTROOT / 'ch4_coproduct'; OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans'})
INK = '#0b0b0b'; MUTED = '#6b6a66'; LINE = '#52514e'; FILL = '#f1f0ec'
NEW = '#eb6834'; NEWFILL = '#fdeee6'; PROD = '#2a78d6'; PRODFILL = '#e6f0fb'; PWR = '#14946a'
BW, BH = 1.5, 0.8
X = dict(wells=0.85, sep=2.65, comp=4.45, psa=6.25, h2=8.75)
TOP, MID, LOW = 2.6, 1.0, -0.6


def box(ax, x, y, title, sub='', kind='unit', w=BW):
    ec, fc = {'unit': (LINE, FILL), 'new': (NEW, NEWFILL), 'prod': (PROD, PRODFILL), 'sink': (LINE, 'white')}[kind]
    ax.add_patch(FancyBboxPatch((x - w / 2, y - BH / 2), w, BH, boxstyle='round,pad=0,rounding_size=0.08',
                                ec=ec, fc=fc, lw=1.1, ls=(0, (3, 2)) if kind == 'sink' else '-'))
    ax.text(x, y + (0.13 if sub else 0), title, ha='center', va='center', fontsize=7, color=INK, weight='bold', linespacing=1.1)
    if sub: ax.text(x, y - 0.19, sub, ha='center', va='center', fontsize=5.4, color=MUTED, linespacing=1.15)


def arrow(ax, p, q, color=LINE):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=8, color=color, lw=1.0, shrinkA=0, shrinkB=0))


def note(ax, x, y, s, ha='left', va='center', color=MUTED, size=5.6):
    ax.text(x, y, s, ha=ha, va=va, fontsize=size, color=color, linespacing=1.2)


def power(ax, x, ytop, kwh, side='left'):
    """Electricity in from above, label to the side."""
    ax.add_patch(FancyArrowPatch((x, ytop + 0.38), (x, ytop), arrowstyle='-|>', mutation_scale=7, color=PWR, lw=1.0,
                                 ls=(0, (2, 1.5)), shrinkA=0, shrinkB=0))
    note(ax, x + (0.06 if side == 'right' else -0.06), ytop + 0.22, kwh, ha=side == 'right' and 'left' or 'right', color=PWR, size=5.8)


def common(ax, title):
    ax.text(0.1, TOP + 1.05, title, fontsize=8, weight='bold', color=INK, va='center')
    box(ax, X['wells'], TOP, 'Wells', 'H$_2$ 50–90, CH$_4$ 2–20,\nCO$_2$ 2 (mol%)')
    box(ax, X['sep'], TOP, 'Separation', 'water removed')
    box(ax, X['comp'], TOP, 'PSA feed\ncompressor')
    box(ax, X['psa'], TOP, 'PSA', '70–93% H$_2$ recovery')
    box(ax, X['h2'], TOP, 'H$_2$ product', '1 kg H$_2$, 464.7 psia', 'prod')
    for a, b in [('wells', 'sep'), ('sep', 'comp'), ('comp', 'psa'), ('psa', 'h2')]:
        arrow(ax, (X[a] + BW / 2, TOP), (X[b] - BW / 2, TOP))
    power(ax, X['comp'], TOP + BH / 2, '0.9 kWh/kg H$_2$\n(all base units)')
    arrow(ax, (X['psa'], TOP - BH / 2), (X['psa'], MID + BH / 2))


fig, axs = plt.subplots(2, 1, figsize=(7.2, 6.0), gridspec_kw=dict(height_ratios=[3.25, 4.85]))
for ax in axs: ax.set_xlim(0, 12.05); ax.set_aspect('equal'); ax.axis('off')
axs[0].set_ylim(0.45, 3.75); axs[1].set_ylim(-1.05, 3.75)

# (a) reinjection
ax = axs[0]; common(ax, 'a   Tail gas reinjected')
note(ax, X['psa'] + 0.08, (TOP + MID) / 2, 'Tail gas, 14.7 psia, ≈9.2 Nm$^3$/kg H$_2$\nslipped H$_2$, CH$_4$, N$_2$, CO$_2$')
box(ax, X['psa'], MID, 'Reinjection\ncompressor')
power(ax, X['psa'] - 0.45, MID + BH / 2, '2.7 kWh/kg H$_2$')
box(ax, X['h2'], MID, 'Reinjection well', 'reservoir', 'sink')
arrow(ax, (X['psa'] + BW / 2, MID), (X['h2'] - BW / 2, MID))
note(ax, (X['psa'] + X['h2']) / 2, MID + 0.08, 'res. P\n+ 500 psi', ha='center', va='bottom', size=5.2)
note(ax, 0.1, MID - 0.05, 'Electricity: 3.6 kWh/kg H$_2$\nAll emissions charged to H$_2$', color=INK, size=6.5)

# (b) CH4 sold
ax = axs[1]; common(ax, 'b   CH$_4$ recovered after PSA and sold')
note(ax, X['psa'] + 0.08, (TOP + MID) / 2, 'Tail gas, 14.7 psia\n≈9.2 Nm$^3$/kg H$_2$')
box(ax, X['psa'], MID, 'CH$_4$ recovery', 'to ~7 bar, then separate\n95% of CH$_4$ recovered', 'new', w=1.75)
power(ax, X['psa'] - 0.5, MID + BH / 2, '2.3 kWh/kg H$_2$')
box(ax, X['h2'], MID, 'Sales\ncompressor', '', 'new')
power(ax, X['h2'] - 0.45, MID + BH / 2, '0.25 kWh/kg H$_2$', side='right')
arrow(ax, (X['psa'] + 0.875, MID), (X['h2'] - BW / 2, MID))
note(ax, (X['psa'] + 0.875 + X['h2'] - BW / 2) / 2, MID + 0.08, 'CH$_4$, 7 bar', ha='center', va='bottom', size=5.2)
xc = 10.75
box(ax, xc, MID, 'CH$_4$ product', '1.5 kg CH$_4$ per kg H$_2$\npipeline, 70 bar', 'prod', w=1.5)
arrow(ax, (X['h2'] + BW / 2, MID), (xc - 0.75, MID))
arrow(ax, (X['psa'], MID - BH / 2), (X['psa'], LOW + BH / 2))
note(ax, X['psa'] + 0.08, (MID + LOW) / 2, 'Reject, 7 bar: slipped H$_2$, N$_2$, CO$_2$, 5% of CH$_4$')
box(ax, X['psa'], LOW, 'Reinjection\ncompressor')
power(ax, X['psa'] - 0.45, LOW + BH / 2, '1.3 kWh/kg H$_2$')
box(ax, X['h2'], LOW, 'Reinjection well', 'reservoir', 'sink')
arrow(ax, (X['psa'] + BW / 2, LOW), (X['h2'] - BW / 2, LOW))
note(ax, (X['psa'] + X['h2']) / 2, LOW + 0.08, 'res. P\n+ 500 psi', ha='center', va='bottom', size=5.2)
# allocation link between the two products
d = dict(color=PROD, lw=0.9, ls=(0, (3, 2)))
ax.plot([X['h2'] + BW / 2, xc - 0.55, xc - 0.55], [TOP, TOP, MID + BH / 2], **d)
note(ax, xc - 0.47, (TOP + MID) / 2 + 0.12, 'Emissions split\nbetween products;\nshare to H$_2$ (median):\neconomic 88%, energy 62%\nmass 40%, none 100%',
     ha='left', color=PROD, size=5.4)
note(ax, 0.1, LOW - 0.05, 'Electricity: 4.8 kWh/kg H$_2$\n(+1.2 kWh/kg H$_2$ vs a)', color=INK, size=6.5)

fig.text(0.01, 0.008, 'Green: mean electricity per kg H$_2$ over 997 methane-bearing developments, imported from grid, renewables or diesel. '
         'Orange: units added to sell CH$_4$.', fontsize=5.6, color=MUTED, ha='left', va='bottom')
fig.subplots_adjust(left=0.01, right=0.99, top=0.995, bottom=0.03, hspace=0.04)
fig.savefig(FIG / 'figS5_ch4_coproduct_pfd.png', dpi=300); fig.savefig(FIG / 'figS5_ch4_coproduct_pfd.pdf')
