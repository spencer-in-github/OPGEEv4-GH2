"""Lifetime CI for the composition-fill trials, merged with the manuscript MCS, and Figure 3 redrawn."""
import glob, os, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from recon import load, X18, X16, Y, YW
H2_LHV = 120.21
W = '/home/claude/work/fill'

def lifetime(resdir):
    f = [x for x in glob.glob(f'{resdir}/carbon_intensity_*.csv') if os.path.getsize(x) > 2]
    if not f: return pd.DataFrame(columns=['trial', 'n_years', 'CI'])
    ci = pd.concat(pd.read_csv(x) for x in f); ci = ci[ci.node == 'TOTAL']
    eo = pd.concat(pd.read_csv(x) for x in [x for x in glob.glob(f'{resdir}/energy_output_*.csv') if os.path.getsize(x) > 2])
    m = ci.merge(eo[['field', 'trial', 'energy_output']], on=['field', 'trial'])
    m['w'] = m.CI * m.energy_output
    g = m.groupby('trial').agg(w=('w', 'sum'), e=('energy_output', 'sum'), n_years=('field', 'count')).reset_index()
    g['CI'] = g.w / g.e * H2_LHV / 1000
    return g[['trial', 'n_years', 'CI']]

def fill_results():
    tr = pd.read_csv('fill_trials.csv')
    out = []
    for w in [W, W + '2']:
        if not os.path.exists(f'{w}/trial_map.csv'): continue
        tm = pd.read_csv(f'{w}/trial_map.csv')
        for cfg in tm.config.unique():
            g = lifetime(f'{w}/{cfg}/mcs/results'); g['config'] = cfg; out.append(g.merge(tm, on=['config', 'trial']))
    r = pd.concat(out)
    d = tr.merge(r[['fill_id', 'n_years', 'CI']], on='fill_id', how='left')
    d['regime'] = d.config.map(lambda c: 'H2-rich' if c.startswith('H2') else 'CH4-bearing' if c.startswith('CH4') else 'acid-bearing')
    d['impurity'] = np.where(d.regime == 'CH4-bearing', d.gas_comp_C1,
                    np.where(d.regime == 'acid-bearing', d.gas_comp_CO2 + d.gas_comp_H2S, d.gas_comp_CO2))
    d['water_y1'] = d.WOR * 0.1 * 365
    return d

COLS = ['#fde725', '#5ec962', '#21918c', '#3b528b', '#440154']
LABELS = ['≤ 0.45', '0.45–1.5', '1.5–2.5', '2.5–4.0', '> 4.0']
cmap = ListedColormap(COLS); norm = BoundaryNorm([0, 0.45, 1.5, 2.5, 4.0, 1e9], 5)

def panel(ax, s, x, y, xe, ye, title, ylabel, infeasible=None, mark_new=None, failed=None):
    ix = np.digitize(s[x], xe) - 1; iy = np.digitize(s[y], ye) - 1
    ok = (ix >= 0) & (ix < len(xe) - 1) & (iy >= 0) & (iy < len(ye) - 1)
    g = pd.DataFrame(dict(i=iy[ok], j=ix[ok], v=s.CI.values[ok], new=s.source.values[ok] == 'fill')).groupby(['i', 'j'])
    H = np.full((len(ye) - 1, len(xe) - 1), np.nan)
    for (i, j), v in g.v.mean().items(): H[i, j] = v
    ax.pcolormesh(xe, ye, np.ma.masked_invalid(H), cmap=cmap, norm=norm)
    if infeasible is not None:   # composition above 100 mol%
        xx = np.linspace(xe[0], xe[-1], 200)
        ax.fill_between(xx, np.clip(100 - infeasible - xx, ye[0], ye[-1]), ye[-1], color='0.88', hatch='///', edgecolor='0.7', lw=0)
    if mark_new:
        onlynew = g.new.all()
        for (i, j), v in onlynew.items():
            if v: ax.plot((xe[j] + xe[j + 1]) / 2, (ye[i] + ye[i + 1]) / 2, '.', color='white', ms=2.5)
    if failed is not None and len(failed):   # attempted, but no trial solved all 30 years
        fi = np.digitize(failed[x], xe) - 1; fj = np.digitize(failed[y], ye) - 1
        for i, j in set(zip(fj, fi)):
            if 0 <= i < len(ye) - 1 and 0 <= j < len(xe) - 1 and np.isnan(H[i, j]):
                ax.plot((xe[j] + xe[j + 1]) / 2, (ye[i] + ye[i + 1]) / 2, 'x', color='0.45', ms=4, mew=0.8)
    ax.set_xlim(xe[0], xe[-1]); ax.set_ylim(ye[0], ye[-1])
    ax.set_title(title, loc='left', fontsize=12); ax.set_xlabel('Hydrogen mole fraction (%)'); ax.set_ylabel(ylabel)
    return H

def figure(d, fn, mark_new=False, note='', failed=None):
    F = (lambda r: None) if failed is None else (lambda r: failed[failed.regime.isin(r)])
    fig, axs = plt.subplots(2, 2, figsize=(13, 11))
    panel(axs[0, 0], d, 'gas_comp_H2', 'impurity', X18, Y, '(a) All simulations', 'Dominant impurity mole fraction (%)', infeasible=0.1, mark_new=mark_new, failed=F(['H2-rich', 'CH4-bearing', 'acid-bearing']))
    h = d[d.regime == 'H2-rich']
    panel(axs[1, 0], h, 'gas_comp_H2', 'water_y1', X18, YW, '(b) Hydrogen-rich systems', 'Water production (BBL/year)', mark_new=mark_new, failed=F(['H2-rich']))
    m = d[d.regime == 'CH4-bearing']
    panel(axs[0, 1], m, 'gas_comp_H2', 'impurity', X16, Y, '(c) Methane-bearing systems', 'Methane mole fraction (%)', infeasible=2.0, mark_new=mark_new, failed=F(['CH4-bearing']))
    s = d[d.regime == 'acid-bearing']
    panel(axs[1, 1], s, 'gas_comp_H2', 'impurity', X16, Y, '(d) Acid-bearing systems', 'Carbon dioxide and hydrogen sulfide mole fraction (%)', infeasible=0.1, mark_new=mark_new, failed=F(['acid-bearing']))
    h = [Patch(color=c, label=l) for c, l in zip(COLS, LABELS)] + [Patch(facecolor='0.88', hatch='///', edgecolor='0.7', label='> 100 mol%')]
    if failed is not None: h.append(plt.Line2D([], [], marker='x', ls='', color='0.45', label='no converged run'))
    if mark_new: h.append(plt.Line2D([], [], marker='.', ls='', color='0.3', label='new trials only'))
    fig.legend(handles=h, title='Carbon intensity\n(kgCO$_2$eq/kgH$_2$)', loc='center right', frameon=False)
    if note: fig.text(0.01, 0.005, note, fontsize=8, color='0.4')
    fig.tight_layout(rect=(0, 0.01, 0.86, 1)); fig.savefig(fn + '.png', dpi=200); fig.savefig(fn + '.pdf'); plt.close(fig)

def empty_counts(d):
    out = {}
    for name, s, x, y, xe, ye, inf in [('a', d, 'gas_comp_H2', 'impurity', X18, Y, 0.1),
                                       ('b', d[d.regime == 'H2-rich'], 'gas_comp_H2', 'water_y1', X18, YW, None),
                                       ('c', d[d.regime == 'CH4-bearing'], 'gas_comp_H2', 'impurity', X16, Y, 2.0),
                                       ('d', d[d.regime == 'acid-bearing'], 'gas_comp_H2', 'impurity', X16, Y, 0.1)]:
        H, _, _ = np.histogram2d(s[y], s[x], [ye, xe])
        feas = np.ones_like(H, bool) if inf is None else np.array([[xe[j] + ye[i] + inf < 100 for j in range(len(xe) - 1)] for i in range(len(ye) - 1)])
        out[name] = (int(((H == 0) & feas).sum()), int(feas.sum()))
    return out

if __name__ == '__main__':
    outdir = sys.argv[1] if len(sys.argv) > 1 else 'out'; os.makedirs(outdir, exist_ok=True)
    ms = load().rename(columns={'lifetime_CI_kgCO2e_per_kgH2': 'CI'}); ms = ms[ms.n_years == 30]; ms['source'] = 'manuscript'
    f = fill_results(); f['source'] = 'fill'
    done = f[f.n_years == 30]
    cols = ['source', 'config', 'regime', 'trial', 'fill_id', 'pass', 'panel', 'gas_comp_H2', 'gas_comp_C1', 'gas_comp_CO2', 'gas_comp_H2S',
            'gas_comp_N2', 'impurity', 'water_y1', 'num_prod_wells', 'depth', 'GOR', 'WOR', 'WGR', 'slip_rate',
            'PsaPreCompressor.suction_pressure', 'res_press', 'onsite_generation_waste_gas_reinjection', 'n_years', 'CI']
    allt = pd.concat([ms, done], ignore_index=True)
    allt.reindex(columns=cols).rename(columns={'CI': 'lifetime_CI_kgCO2e_per_kgH2'}).to_csv(f'{outdir}/fig3_trials_combined.csv', index=False)
    f.reindex(columns=[c for c in cols if c != 'source']).rename(columns={'CI': 'lifetime_CI_kgCO2e_per_kgH2'}).to_csv(f'{outdir}/composition_fill_trials.csv', index=False)
    figure(ms, f'{outdir}/fig3_manuscript_trials_only')
    failed = f[f.n_years != 30]
    figure(allt, f'{outdir}/fig3_with_composition_fill', failed=failed)
    figure(allt, f'{outdir}/fig3_with_composition_fill_marked', mark_new=True, failed=failed)
    print('fill trials run:', int(f.n_years.notna().sum()), 'of', len(f), '| completed 30 yr:', len(done))
    print('empty feasible cells, manuscript only:', empty_counts(ms))
    print('empty feasible cells, with fill     :', empty_counts(allt))
