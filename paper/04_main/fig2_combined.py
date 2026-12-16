"""Fig. 2 combined: a (stacked CI histogram) over b (CI by configuration) in the left column,
c (mean CI by process and H2 bin, 2x3 configurations) in the right column. Legends at the bottom.
Logic copied from all_sim_distribution/plot_all_sim_distribution.py (a, b) and plot_process_breakdown_by_h2_fig2c.py (c).
usage: fig2_combined.py [TRIALS_CSV DATA_MC_DIR OUTPREFIX]  (defaults: data/mc/lifetime_trials.csv, data/mc, outputs/figures/fig2_combined)"""
import sys, os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
src, B, OUT = sys.argv[1:4] if len(sys.argv) > 3 else (str(MC / 'lifetime_trials.csv'), str(MC), str(FIG / 'fig2_combined'))
LW = 0.8
plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 9, "pdf.fonttype": 42, "axes.edgecolor": "#222",
                     "axes.linewidth": LW, "xtick.direction": "in", "ytick.direction": "in", "xtick.major.width": LW,
                     "ytick.major.width": LW, "xtick.color": "#222", "ytick.color": "#222", "hatch.linewidth": 0.6, "axes.titlesize": 9})
CFG = [("H2_rich_high_P_withGWP", "(1) H₂-rich, high P", "#2a78d6"), ("H2_rich_low_P_withGWP", "(2) H₂-rich, low P", "#1baf7a"),
       ("CH4_rich_high_P_withGWP", "(3) CH₄-bearing, high P", "#eda100"), ("CH4_rich_low_P_withGWP", "(4) CH₄-bearing, low P", "#eb6834"),
       ("acid_agr_withGWP", "(5) Acid, amine AGR", "#e87ba4"), ("acid_dehyd_withGWP", "(6) Acid, dehydration–PSA", "#6a3d9a")]

fig = plt.figure(figsize=(15, 7.6))
outer = fig.add_gridspec(1, 2, width_ratios=[1, 1.75], wspace=0.20, left=0.115, right=0.99, top=0.95, bottom=0.17)
L = outer[0].subgridspec(2, 1, height_ratios=[1.25, 1], hspace=0.22)
R = outer[1].subgridspec(2, 3, wspace=0.08, hspace=0.30)
a = fig.add_subplot(L[0]); b = fig.add_subplot(L[1], sharex=a)

# ---------- a, b ----------
d = pd.read_csv(src); d = d[d.solved == True]; ci = d.CI.values
p5, p50, p95, mean = np.quantile(ci, .05), np.median(ci), np.quantile(ci, .95), ci.mean()
bins = np.logspace(np.log10(0.1), np.log10(50), 55)
a.hist([d[d.config == c].CI for c, _, _ in CFG], bins=bins, stacked=True, color=[k for *_, k in CFG], edgecolor="white", linewidth=0.5)
a.axvspan(p5, p95, color="#888", alpha=0.08, lw=0); a.set_ylim(0, 440)
for v, lab, ha in [(p5, f"P5 {p5:.2f}", "right"), (p95, f"P95 {p95:.2f}", "left")]:
    a.axvline(v, color="#333", lw=LW, ls=(0, (3, 2)), ymax=410 / 440)
    a.text(v * (0.96 if ha == "right" else 1.04), 425, lab, ha=ha, va="center", fontsize=7.5, color="#333")
for v, lab, y in [(p50, f"median {p50:.2f}", 395), (mean, f"mean {mean:.2f}", 360)]:
    a.axvline(v, color="#333", lw=LW, ymax=y / 440)
    a.annotate(lab, xy=(v * 1.02, y), xytext=(9, y), ha="left", va="center", fontsize=7.5, color="#333",
               arrowprops=dict(arrowstyle="->", color="#333", lw=LW, shrinkA=2, shrinkB=0))
n_hi = (ci > p95).sum()
a.annotate(f"{n_hi} developments\nabove P95\n({(d[d.CI > p95].config.str.startswith('acid')).mean():.0%} acid-bearing)\nmax {ci.max():.1f} (amine AGR)",
           xy=(16, 70), fontsize=7.5, color="#333", ha="center")
a.set_ylabel("Simulated developments"); a.tick_params(axis="x", labelbottom=True)
rng = np.random.default_rng(0)
for i, (c, l, k) in enumerate(CFG):
    x = d[d.config == c].CI.values; y = 5 - i
    q5, q25, q50, q75, q95 = np.quantile(x, [.05, .25, .5, .75, .95])
    b.scatter(x, y + rng.uniform(-0.28, 0.28, len(x)), s=2.5, color=k, alpha=0.25, lw=0)
    b.plot([q5, q95], [y, y], color="#333", lw=LW); b.vlines([q5, q95], y - 0.09, y + 0.09, color="#333", lw=LW)
    b.add_patch(plt.Rectangle((q25, y - 0.18), q75 - q25, 0.36, facecolor="none", edgecolor="#333", lw=LW))
    b.plot([q50, q50], [y - 0.18, y + 0.18], color="#333", lw=LW)
    b.text(48, y + 0.32, f"{x.mean():.2f} ({q5:.2f}–{q95:.2f})", ha="right", va="center", fontsize=7, color="#333")
b.text(48, 5.75, "mean (P5–P95)", ha="right", va="bottom", fontsize=7, color="#555")
b.set_yticks(range(6)); b.set_yticklabels([l for _, l, _ in CFG][::-1], fontsize=8); b.set_ylim(-0.6, 6.15)
b.set_xscale("log"); b.set_xlim(0.1, 50)
b.set_xticks([0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]); b.set_xticklabels(["0.1", "0.2", "0.5", "1", "2", "5", "10", "20", "50"]); b.minorticks_off()
b.set_xlabel("Carbon intensity (kgCO₂eq/kgH₂, log scale)")
for ax, s in ((a, "a"), (b, "b")): fig.text(0.012, ax.get_position().y1 + 0.012, s, fontweight="bold", fontsize=12)
fig.legend(handles=[Patch(color=k, label=l) for _, l, k in CFG], loc="lower left", bbox_to_anchor=(0.005, 0.005), ncol=2,
           frameon=False, fontsize=8, title="Configuration (a)", title_fontsize=8.5, alignment="left")

# ---------- c ----------
Y = [0, 2, 4, 7, 11, 16, 22, 29]; YY = np.arange(30); K = ['config', 'source', 'trial']
GROUP = {'Drilling': 'Drilling & exploration', 'Exploration': 'Drilling & exploration', 'DownholePump': 'Artificial lift',
         'Separation': 'Separation & processing', 'PsaPreCompressor': 'Separation & processing', 'PressureSwingAdsorption': 'Separation & processing',
         'GasDehydration': 'Acid gas treatment', 'AcidGasRemoval': 'Acid gas treatment', 'SourGasCompressor': 'Acid gas treatment', 'SourGasInjection': 'Acid gas treatment',
         'GasReinjectionCompressor': 'Waste treatment', 'GasReinjectionWell': 'Waste treatment', 'WaterTreatment': 'Waste treatment', 'WaterInjection': 'Waste treatment',
         'Reservoir': 'Other process fugitives', 'ReservoirWellInterface': 'Other process fugitives', 'GasNode': 'Other process fugitives',
         'OnsiteElectricityGeneration': 'Other electricity & combustion emissions'}
ORDER = ['Drilling & exploration', 'Artificial lift', 'Separation & processing', 'Acid gas treatment', 'Waste treatment', 'Other process fugitives', 'Other electricity & combustion emissions']
COL = {'Drilling & exploration': '#8c510a', 'Artificial lift': '#2b83ba', 'Separation & processing': '#f7e27a', 'Acid gas treatment': '#f4a582',
       'Waste treatment': '#7fc97f', 'Other process fugitives': '#c994c7', 'Other electricity & combustion emissions': '#bdbdbd'}
t = pd.read_csv(f'{B}/lifetime_trials.csv'); t = t[t.solved == True]
p = pd.read_csv(f'{B}/lifetime_ci_by_process_category.csv')
c_ = pd.read_csv(f'{B}/trial_year_energy_use_by_process_carrier.csv.gz'); c_ = c_[c_.carrier == 'Electricity']
w = c_.pivot_table(index=K + ['process'], columns='year', values='value', aggfunc='sum').reindex(columns=Y).fillna(0)
el = w.index.to_frame(index=False); el['e'] = [np.interp(YY, Y, r).sum() for r in w.values]
el['share'] = el.e / el.groupby(K).e.transform('sum')
oeg = p[(p.process == 'OnsiteElectricityGeneration') & (p.category == 'Combustion')].groupby(K).CI.sum().rename('oeg').reset_index()
al = el.merge(oeg, on=K); al = al.assign(CI=al.share * al.oeg, pattern='Combustion', group=al.process.map(GROUP))[K + ['pattern', 'group', 'CI']]
left = oeg.merge(al.groupby(K).CI.sum().rename('al').reset_index(), on=K, how='left').fillna(0)
left = left.assign(CI=left.oeg - left.al, pattern='Combustion', group='Other electricity & combustion emissions')[K + ['pattern', 'group', 'CI']]
own = p[~((p.process == 'OnsiteElectricityGeneration') & (p.category == 'Combustion'))].copy()
own['pattern'] = np.where(own.category == 'Fugitives', 'Fugitives', 'Combustion'); own['group'] = own.process.map(GROUP)
bb = pd.concat([al, left, own[K + ['pattern', 'group', 'CI']]]); assert bb.group.notna().all()
bb = bb.groupby(K + ['group', 'pattern']).CI.sum().reset_index().merge(t[K + ['gas_comp_H2', 'CI']].rename(columns={'CI': 'CI_tot'}), on=K)
chk = bb.groupby(K).agg(s=('CI', 'sum'), t=('CI_tot', 'first')); assert np.allclose(chk.s, chk.t, rtol=1e-6, atol=1e-6)
PAN = [('H2_rich_high_P_withGWP', '(1) H₂-rich, high P', (0, 0)), ('H2_rich_low_P_withGWP', '(2) H₂-rich, low P', (1, 0)),
       ('CH4_rich_high_P_withGWP', '(3) CH₄-bearing, high P', (0, 1)), ('CH4_rich_low_P_withGWP', '(4) CH₄-bearing, low P', (1, 1)),
       ('acid_agr_withGWP', '(5) Acid, amine AGR', (0, 2)), ('acid_dehyd_withGWP', '(6) Acid, dehydration–PSA', (1, 2))]
ytop = 8; first = None
for cfg, title, (i, j) in PAN:
    ax = fig.add_subplot(R[i, j]); first = first or ax
    dd = bb[bb.config == cfg]; tt = t[t.config == cfg]
    edges = [50, 60, 70, 80, 90, 100] if cfg.startswith('H2') else [50, 60, 70, 80, 90]
    labs = [f'{x}–{y}' for x, y in zip(edges[:-1], edges[1:])]
    dd = dd.assign(bin=pd.cut(dd.gas_comp_H2, edges, labels=labs, include_lowest=True)); tt = tt.assign(bin=pd.cut(tt.gas_comp_H2, edges, labels=labs, include_lowest=True))
    g = tt.groupby('bin', observed=False).CI; n = g.size(); q5s, q95s = g.quantile(.05), g.quantile(.95)
    comp = dd.groupby(['bin', 'group', 'pattern'], observed=False).CI.sum().div(n, level='bin').fillna(0)
    x = np.arange(len(labs)); bot = np.zeros(len(labs))
    for gg in ORDER:
        for pt, h in (('Combustion', ''), ('Fugitives', '////')):
            v = np.clip(np.array([comp.get((l, gg, pt), 0.0) for l in labs]), 0, None)
            if v.sum() < 1e-6: continue
            ax.bar(x, v, 0.7, bottom=bot, color=COL[gg], hatch=h, edgecolor='k', lw=0.4); bot += v
    ax.errorbar(x, bot, yerr=[np.clip(bot - q5s.reindex(labs).values, 0, None), np.clip(q95s.reindex(labs).values - bot, 0, None)],
                fmt='none', ecolor='k', elinewidth=0.7, capsize=2.5)
    ax.set_ylim(0, ytop)
    for xx, v, top in zip(x, q95s.reindex(labs).values, bot):
        lab = ([f'P95 {v:.1f}'] if v > ytop else []) + ([f'mean {top:.2f}'] if top > ytop else [])
        if lab: ax.text(xx + 0.1, ytop * 0.985, '\n'.join(lab), fontsize=6.5, va='top', ha='left', bbox=dict(fc='white', ec='none', pad=0.3))
    ax.set_xticks(x, labs, fontsize=7.5); ax.set_title(title, loc='left', fontsize=8.5)
    if j > 0: ax.set_yticklabels([])
    else: ax.set_ylabel('Mean CI (kgCO$_2$eq/kgH$_2$)')
    if i == 1: ax.set_xlabel('H$_2$ content (mol%)')
first.text(-0.22, 1.06, "c", transform=first.transAxes, fontweight="bold", fontsize=12)
h = [Patch(facecolor=COL[gg], edgecolor='k', lw=0.4, label=gg) for gg in ORDER]
h += [Patch(facecolor='white', edgecolor='k', lw=0.4, label='Combustion'), Patch(facecolor='white', edgecolor='k', lw=0.4, hatch='////', label='Fugitives')]
fig.legend(handles=h, loc="lower left", bbox_to_anchor=(0.42, 0.005), ncol=3, frameon=False, fontsize=8,
           title="Process and emission type (c)", title_fontsize=8.5, alignment="left")
for e in ('png', 'pdf'): fig.savefig(f'{OUT}.{e}', dpi=300)
print(p5, p50, mean, p95, n_hi)
