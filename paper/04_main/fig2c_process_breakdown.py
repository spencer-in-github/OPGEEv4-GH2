"""Fig. 2c / 3a: mean CI by process group (original manuscript grouping) and pattern, binned by H2 content,
from the final rerun with wellsite leaks (scenarios/wellsite_leak_mc).
Combustion = tail-gas generator combustion allocated to processes by their 30-yr electricity use, plus each process's own
fuel combustion (AGR reboiler, dehydrator, drilling diesel). Fugitives = each process's own leaks (real emission category)."""
import sys, os, numpy as np, pandas as pd, matplotlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
matplotlib.rcParams.update({'font.size': 9, 'axes.titlesize': 10, 'xtick.direction': 'in', 'ytick.direction': 'in',
                            'axes.linewidth': 0.8, 'hatch.linewidth': 0.6, 'pdf.fonttype': 42})
B = sys.argv[1] if len(sys.argv) > 1 else str(MC)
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
# electricity share of each process over 30 years
c = pd.read_csv(f'{B}/trial_year_energy_use_by_process_carrier.csv.gz'); c = c[c.carrier == 'Electricity']
w = c.pivot_table(index=K + ['process'], columns='year', values='value', aggfunc='sum').reindex(columns=Y).fillna(0)
el = w.index.to_frame(index=False); el['e'] = [np.interp(YY, Y, r).sum() for r in w.values]
el['share'] = el.e / el.groupby(K).e.transform('sum')
oeg = p[(p.process == 'OnsiteElectricityGeneration') & (p.category == 'Combustion')].groupby(K).CI.sum().rename('oeg').reset_index()
a = el.merge(oeg, on=K); a = a.assign(CI=a.share * a.oeg, pattern='Combustion', group=a.process.map(GROUP))[K + ['pattern', 'group', 'CI']]
left = oeg.merge(a.groupby(K).CI.sum().rename('al').reset_index(), on=K, how='left').fillna(0)
left = left.assign(CI=left.oeg - left.al, pattern='Combustion', group='Other electricity & combustion emissions')[K + ['pattern', 'group', 'CI']]
own = p[~((p.process == 'OnsiteElectricityGeneration') & (p.category == 'Combustion'))].copy()
own['pattern'] = np.where(own.category == 'Fugitives', 'Fugitives', 'Combustion'); own['group'] = own.process.map(GROUP)
b = pd.concat([a, left, own[K + ['pattern', 'group', 'CI']]]); assert b.group.notna().all()
b = b.groupby(K + ['group', 'pattern']).CI.sum().reset_index().merge(t[K + ['gas_comp_H2', 'CI']].rename(columns={'CI': 'CI_tot'}), on=K)
chk = b.groupby(K).agg(s=('CI', 'sum'), t=('CI_tot', 'first')); assert np.allclose(chk.s, chk.t, rtol=1e-6, atol=1e-6)
PAN = [('H2_rich_high_P_withGWP', '(1) H₂-rich, high P', (0, 0)), ('H2_rich_low_P_withGWP', '(2) H₂-rich, low P', (1, 0)),
       ('CH4_rich_high_P_withGWP', '(3) CH₄-bearing, high P', (0, 1)), ('CH4_rich_low_P_withGWP', '(4) CH₄-bearing, low P', (1, 1)),
       ('acid_dehyd_withGWP', '(6) Acid, dehydration–PSA', (1, 2)), ('acid_agr_withGWP', '(5) Acid, amine AGR', (0, 2))]
rows = []; ytop = 8
fig, axs = plt.subplots(2, 3, figsize=(14, 6.2))
for cfg, title, (i, j) in PAN:
    ax = axs[i, j]; d = b[b.config == cfg]; tt = t[t.config == cfg]
    ytop = 8
    edges = [50, 60, 70, 80, 90, 100] if cfg.startswith('H2') else [50, 60, 70, 80, 90]
    labs = [f'{x}–{y}%' for x, y in zip(edges[:-1], edges[1:])]
    d = d.assign(bin=pd.cut(d.gas_comp_H2, edges, labels=labs, include_lowest=True)); tt = tt.assign(bin=pd.cut(tt.gas_comp_H2, edges, labels=labs, include_lowest=True))
    g = tt.groupby('bin', observed=False).CI; n = g.size(); mean_tot, p5, p95 = g.mean(), g.quantile(.05), g.quantile(.95)
    comp = d.groupby(['bin', 'group', 'pattern'], observed=False).CI.sum().div(n, level='bin').fillna(0)
    x = np.arange(len(labs)); bot = np.zeros(len(labs))
    for gg in ORDER:
        for pt, h in (('Combustion', ''), ('Fugitives', '////')):
            v = np.clip(np.array([comp.get((l, gg, pt), 0.0) for l in labs]), 0, None)
            if v.sum() < 1e-6: continue
            ax.bar(x, v, 0.7, bottom=bot, color=COL[gg], hatch=h, edgecolor='k', lw=0.5); bot += v
            for l, vv in zip(labs, v): rows.append(dict(config=cfg, h2_bin=l, group=gg, pattern=pt, mean_CI=vv))
    ax.errorbar(x, bot, yerr=[np.clip(bot - p5.reindex(labs).values, 0, None), np.clip(p95.reindex(labs).values - bot, 0, None)], fmt='none', ecolor='k', elinewidth=0.8, capsize=3)
    for l, nn, m, q5, q95 in zip(labs, n.reindex(labs), mean_tot.reindex(labs), p5.reindex(labs), p95.reindex(labs)):
        rows.append(dict(config=cfg, h2_bin=l, group='TOTAL', pattern='', mean_CI=m, p5=q5, p95=q95, n=nn))
    ax.set_ylim(0, ytop)
    for xx, v, top in zip(x, p95.reindex(labs).values, bot):
        # off-scale values stacked in one label right of the whisker
        lab = ([f'95th: {v:.1f}'] if v > ytop else []) + ([f'mean: {top:.2f}'] if top > ytop else [])
        if lab: ax.text(xx + 0.1, ytop * 0.985, '\n'.join(lab), fontsize=7, va='top', ha='left', bbox=dict(fc='white', ec='none', pad=0.3))
    ax.set_xticks(x, labs); ax.set_title(title, loc='left')
    if ytop != 8:
        ax.text(0.98, 0.97, 'Note: y-axis 0–15', transform=ax.transAxes, ha='right', va='top', fontsize=8, fontweight='bold', color='#b2182b',
                bbox=dict(fc='white', ec='#b2182b', lw=0.8, pad=2))
        for sp in ax.spines.values(): sp.set_edgecolor('#b2182b')
    elif j > 0: ax.set_yticklabels([])
    if j == 0: ax.set_ylabel('Carbon intensity\n(kgCO$_2$eq/kgH$_2$)')
    if i == 1: ax.set_xlabel('H$_2$ content')
h = [Patch(facecolor=COL[gg], edgecolor='k', lw=0.5, label=gg) for gg in ORDER]
h += [Patch(visible=False, label='')] + [Patch(facecolor='white', edgecolor='k', label='Combustion'), Patch(facecolor='white', edgecolor='k', hatch='////', label='Fugitives')]
fig.legend(handles=h, loc='center right', bbox_to_anchor=(0.995, 0.5), frameon=False, fontsize=8.5, title='Process  /  Pattern', title_fontsize=9)
fig.tight_layout(rect=(0, 0, 0.77, 0.97))
fig.text(0.018, 0.995, 'c', fontweight='bold', fontsize=18, va='top')  # Fig. 2 panel letter; larger than 2a-b's 11 pt because this figure is ~1.75x wider and is scaled down more on the page
for e in ('png', 'pdf'): fig.savefig(FIG / f'fig2c_process_breakdown_by_h2.{e}', dpi=300)
pd.DataFrame(rows).round(4).to_csv(OUTDIR / 'fig2c_process_breakdown_by_h2_values.csv', index=False)
