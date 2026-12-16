"""Sample new Monte Carlo trials targeted at the empty cells of manuscript Figure 3.

Composition (and, for H2-rich panel b, first-year water production) is drawn uniformly inside each
target cell; every other input is drawn from the manuscript MCS distributions (Table 2 /
*_parameter_distributions.csv), so only the composition coverage changes.
"""
import numpy as np, pandas as pd
from recon import load, X18, Y, YW
from setup_mcs import CONFIGS, MCSIN

rng = np.random.default_rng(20261009)
DECLINE_SUM = 365 * 0.1 * sum(0.9 ** k for k in range(30))   # bbl oil over 30 yr at 0.1 bbl/d, -10%/yr
LOWP_GRAD = {'H2_rich_low_P_withGWP': (0.3, 0.45), 'CH4_rich_low_P_withGWP': (0.3, 0.46),
             'acid_dehyd_withGWP': (0.3, 0.46), 'acid_agr_withGWP': (0.3, 0.46)}
P_REINJECT = 0.7   # H2-rich: onsite_generation_waste_gas_reinjection ~ Bernoulli (68.7% in the manuscript draws)

def other_params(config, n):
    wells = rng.integers(1, 51, n).astype(float)
    eur_well = rng.uniform(0.5, 5, n)                          # BCF per well
    d = pd.DataFrame(dict(num_prod_wells=wells, depth=rng.uniform(328.08, 13126.36, n),
                          slip_rate=rng.uniform(0.07, 0.3, n),
                          **{'PsaPreCompressor.suction_pressure': rng.uniform(64.7, 500, n)}))
    d['GOR'] = wells * eur_well * 1e9 / DECLINE_SUM             # year-0 scf/bbl at 0.1 bbl/d oil
    d['WGR'] = rng.uniform(0, 399, n)                           # bbl/MMscf
    if config in LOWP_GRAD: d['res_press'] = rng.uniform(*LOWP_GRAD[config], n) * d.depth
    if config.startswith('H2'): d['onsite_generation_waste_gas_reinjection'] = (rng.random(n) < P_REINJECT).astype(int)
    return d

def comp_in_cell(regime, xlo, xhi, ylo, yhi):
    """Composition with H2 in [xlo,xhi) and dominant impurity in [ylo,yhi), N2 >= 0."""
    for _ in range(100000):
        h2 = rng.uniform(xlo, xhi); imp = rng.uniform(ylo, yhi)
        if regime == 'CH4':
            c = dict(gas_comp_H2=h2, gas_comp_C1=imp, gas_comp_CO2=2.0, gas_comp_H2S=0.0)
        else:
            h2s = rng.uniform(0.1, 2.0); co2 = imp - h2s
            if not (1.0 <= co2 <= 20.0): continue
            c = dict(gas_comp_H2=h2, gas_comp_C1=0.1, gas_comp_CO2=co2, gas_comp_H2S=h2s)
        n2 = 100 - sum(c.values())
        if n2 >= 0: c['gas_comp_N2'] = n2; return c
    return None

def finish(d):
    d['WOR'] = d.WGR * d.GOR / 1e6
    return d

def sample():
    ms = load(); ms = ms[ms.n_years == 30]
    rows = []
    # Panels c/d (and the H2 > 90% strip of panel a): every feasible cell gets >= 1 completed
    # trial from each of the regime's two configurations.
    for regime, cfgs in [('CH4', ['CH4_rich_high_P_withGWP', 'CH4_rich_low_P_withGWP']),
                         ('acid', ['acid_dehyd_withGWP', 'acid_agr_withGWP'])]:
        for cfg in cfgs:
            s = ms[ms.config == cfg]
            H, _, _ = np.histogram2d(s.impurity, s.gas_comp_H2, [Y, X18])
            for i in range(len(Y) - 1):
                for j in range(len(X18) - 1):
                    if H[i, j] >= 1: continue
                    c = comp_in_cell(regime, X18[j], X18[j + 1], Y[i], Y[i + 1])
                    if c is None: continue     # cell entirely above 100 mol%
                    o = other_params(cfg, 1).iloc[0].to_dict()
                    rows.append(dict(config=cfg, panel='a' if X18[j] >= 90 else ('c' if regime == 'CH4' else 'd'),
                                     cell_x=X18[j], cell_y=Y[i], **c, **o))
    # Panel b: H2-rich, H2 x first-year water production; one trial per empty cell, high/low P at random.
    h = ms[ms.regime == 'H2-rich']
    H, _, _ = np.histogram2d(h.water_y1, h.gas_comp_H2, [YW, X18])
    for i in range(len(YW) - 1):
        for j in range(len(X18) - 1):
            if H[i, j] >= 1: continue
            cfg = rng.choice(['H2_rich_high_P_withGWP', 'H2_rich_low_P_withGWP'])
            for _ in range(200000):
                o = other_params(cfg, 1).iloc[0].to_dict()
                water = rng.uniform(YW[i], YW[i + 1])
                wgr = water / (o['GOR'] * 0.1 * 365) * 1e6
                if wgr <= 399: o['WGR'] = wgr; break
            else:
                continue
            h2 = rng.uniform(X18[j], X18[j + 1])
            c = dict(gas_comp_H2=h2, gas_comp_C1=0.1, gas_comp_CO2=2.0, gas_comp_H2S=0.0, gas_comp_N2=100 - h2 - 2.1)
            rows.append(dict(config=cfg, panel='b', cell_x=X18[j], cell_y=YW[i], **c, **o))
    d = finish(pd.DataFrame(rows))
    d['fill_id'] = range(len(d))
    return d

if __name__ == '__main__':
    d = sample()
    d.to_csv('fill_trials.csv', index=False)
    print(d.groupby(['panel', 'config']).size())
    print('total', len(d))
