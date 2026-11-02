"""Fig. 2a,b: pooled lifetime CI distribution of all 5,186 solved developments (climate-complete, H2 GWP100 = 11.6,
onsite tail-gas power). usage: python fig2ab_distribution.py [lifetime_trials.csv]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src = sys.argv[1] if len(sys.argv) > 1 else MC / "lifetime_trials.csv"
d = pd.read_csv(src); d = d[d.solved == True]
CFG = [("H2_rich_high_P_withGWP", "(1) H₂-rich, high P", "#2a78d6"),
       ("H2_rich_low_P_withGWP", "(2) H₂-rich, low P", "#1baf7a"),
       ("CH4_rich_high_P_withGWP", "(3) CH₄-bearing, high P", "#eda100"),
       ("CH4_rich_low_P_withGWP", "(4) CH₄-bearing, low P", "#eb6834"),
       ("acid_agr_withGWP", "(5) Acid, amine AGR", "#e87ba4"),
       ("acid_dehyd_withGWP", "(6) Acid, dehydration–PSA", "#6a3d9a")]
ci = d.CI.values
p5, p50, p95, mean = np.quantile(ci, .05), np.median(ci), np.quantile(ci, .95), ci.mean()

LW = 0.8  # panel frame, axis ticks and boxplot lines share one width
plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 9, "pdf.fonttype": 42, "axes.spines.top": True, "axes.spines.right": True,
                     "axes.edgecolor": "#222", "axes.linewidth": LW, "xtick.direction": "in", "ytick.direction": "in",
                     "xtick.major.width": LW, "ytick.major.width": LW, "xtick.color": "#222", "ytick.color": "#222"})
fig, (a, b) = plt.subplots(2, 1, figsize=(8.0, 6.6), gridspec_kw={"height_ratios": [1.3, 1]}, sharex=True)
bins = np.logspace(np.log10(0.1), np.log10(50), 55)

# (a) stacked histogram by configuration, log-x
a.hist([d[d.config == c].CI for c, _, _ in CFG], bins=bins, stacked=True, color=[k for *_, k in CFG],
       label=[l for _, l, _ in CFG], edgecolor="white", linewidth=0.6)
a.axvspan(p5, p95, color="#888", alpha=0.08, lw=0)
a.set_ylim(0, 440)
for v, lab, ha in [(p5, f"P5 {p5:.2f}", "right"), (p95, f"P95 {p95:.2f}", "left")]:
    a.axvline(v, color="#333", lw=LW, ls=(0, (3, 2)), ymax=410 / 440)
    a.text(v * (0.96 if ha == "right" else 1.04), 425, lab, ha=ha, va="center", fontsize=7.5, color="#333")
# median and mean labelled in the white space right of P95, stacked, with arrows to their lines
for v, lab, y in [(p50, f"median {p50:.2f}", 395), (mean, f"mean {mean:.2f}", 360)]:
    a.axvline(v, color="#333", lw=LW, ymax=y / 440)
    a.annotate(lab, xy=(v * 1.02, y), xytext=(9, y), ha="left", va="center", fontsize=7.5, color="#333",
               arrowprops=dict(arrowstyle="->", color="#333", lw=LW, shrinkA=2, shrinkB=0))
n_hi = (ci > p95).sum()
a.annotate(f"{n_hi} developments\nabove P95\n({(d[d.CI > p95].config.str.startswith('acid')).mean():.0%} acid-bearing)\nmax {ci.max():.1f} (amine AGR)",
           xy=(16, 70), fontsize=7.5, color="#333", ha="center")
a.set_ylabel("Simulated developments")
a.legend(frameon=False, fontsize=7.5, loc="upper left", bbox_to_anchor=(1.0, 1.0))
a.text(-0.08, 1.02, "a", transform=a.transAxes, fontweight="bold", fontsize=11)

# (b) one row per configuration: 5-95 bar, IQR box, median tick, all trials as faint dots
rng = np.random.default_rng(0)
for i, (c, l, k) in enumerate(CFG):
    x = d[d.config == c].CI.values; y = 5 - i
    q5, q25, q50, q75, q95 = np.quantile(x, [.05, .25, .5, .75, .95])
    b.scatter(x, y + rng.uniform(-0.28, 0.28, len(x)), s=3, color=k, alpha=0.25, lw=0)
    b.plot([q5, q95], [y, y], color="#333", lw=LW)
    b.vlines([q5, q95], y - 0.09, y + 0.09, color="#333", lw=LW)  # whisker caps
    b.add_patch(plt.Rectangle((q25, y - 0.18), q75 - q25, 0.36, facecolor="none", edgecolor="#333", lw=LW))
    b.plot([q50, q50], [y - 0.18, y + 0.18], color="#333", lw=LW)
    b.annotate(f"{x.mean():.2f} ({q5:.2f}–{q95:.2f})", xy=(1, y), xycoords=b.get_yaxis_transform(), xytext=(8, 0),
               textcoords="offset points", va="center", fontsize=7.5, color="#333")
b.set_yticks(range(6)); b.set_yticklabels([l for _, l, _ in CFG][::-1], fontsize=8)
b.set_xscale("log"); b.set_xlim(0.1, 50)
b.set_xticks([0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]); b.set_xticklabels(["0.1", "0.2", "0.5", "1", "2", "5", "10", "20", "50"]); b.minorticks_off()
b.set_xlabel("Carbon intensity (kgCO₂eq/kgH₂, log scale)")
a.tick_params(axis="x", labelbottom=True)  # numbers on panel a too (sharex hides them by default)
b.annotate("mean (P5–P95)", xy=(1, 1.02), xycoords="axes fraction", xytext=(8, 0), textcoords="offset points", fontsize=7.5, color="#333")
b.text(-0.08, 1.02, "b", transform=b.transAxes, fontweight="bold", fontsize=11)
b.set_axisbelow(True)
fig.tight_layout(rect=(0, 0, 0.86, 1))
for ext in ("png", "pdf"):
    fig.savefig(FIG / f"fig2ab_all_sim_distribution.{ext}", dpi=300)
print(p5, p50, mean, p95, n_hi)
