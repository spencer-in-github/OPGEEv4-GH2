"""R3/R4 numbers on the final runs (5,186 wellsite_leak_mc trials). usage: python r3r4_numbers.py [PER_TRIAL_R3R4_CSV OUTDIR] (defaults: outputs/power/per_trial_r3r4.csv, outputs/power)"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT as OUTDIR, FIG
ARG = sys.argv[1:] or [str(OUTDIR / 'power' / 'per_trial_r3r4.csv'), str(OUTDIR / 'power')]
T = pd.read_csv(ARG[0]); OUT = ARG[1]
D = str(MC)
PW = ['onsite', 'renewable', 'grid', 'diesel']
TH = {'US 45V top tier': 0.45, 'Australia': 0.6, 'India': 2.0, 'UK': 2.4, 'EU': 3.38, 'US/Korea/Canada cut-off': 4.0}
H = T[T.regime == 'H2-rich']
G = {'H2-rich, reinject': H[H.fate == 'reinject'], 'H2-rich, burn': H[H.fate == 'burn'], 'H2-rich, all': H,
     'CH4-bearing': T[T.regime == 'CH4-bearing'], 'Acid, dehyd–PSA': T[T.config == 'acid_dehyd_withGWP'],
     'Acid, amine AGR': T[T.config == 'acid_agr_withGWP'], 'All': T}
L = []; p = L.append
pct = lambda x: f'{100 * x:.1f}'
f2 = lambda x: f'{x:.2f}'

p('# R3 and R4 numbers on the final runs\n')
p('5,186 wellsite_leak_mc trials (manuscript + fill; composition-fill excluded), final model (branch jt3siv: per-trial fugitives, '
  'wellsite leaks, H2 GWP100 11.6). Power-source CI from one grid-import run per trial (renewable 29.5, grid 365, diesel 956 g/kWh). '
  'Imported power keeps each trial\'s sampled tail-gas fate, so H2-rich burn-all trials still burn their surplus. '
  f"Counts: H2-rich {len(H)} (reinject {len(G['H2-rich, reinject'])}, burn {len(G['H2-rich, burn'])}), CH4-bearing {len(G['CH4-bearing'])}, "
  f"dehyd–PSA {len(G['Acid, dehyd–PSA'])}, AGR {len(G['Acid, amine AGR'])}.\n")

p('## R3 (climate-complete CI, kgCO2eq/kgH2)\n')
p('**All developments, mean CI** onsite/renewable/grid/diesel: ' + ' / '.join(f2(T[s].mean()) for s in PW) + ' (old 1.76/1.00/1.98/3.70)\n')
p(f"**Share ≤ 0.45**: onsite {pct((T.onsite <= .45).mean())}% → renewable {pct((T.renewable <= .45).mean())}% (old 12→41)\n")
p(f"**Share ≤ 4.0**: onsite {pct((T.onsite <= 4).mean())}% → diesel {pct((T.diesel <= 4).mean())}% (old 94→67)\n")
p('**Mean CI by group** (onsite / renewable / grid / diesel), with change for renewable:\n')
p('| group | n | onsite | renewable | grid | diesel | renewable vs onsite |\n|---|---|---|---|---|---|---|')
for k, g in G.items():
    p(f"| {k} | {len(g)} | " + ' | '.join(f2(g[s].mean()) for s in PW) + f" | {100 * (g.renewable.mean() / g.onsite.mean() - 1):+.0f}% |")
p('\nOld: renewable H2 reinject 0.49→0.21, CH4 1.82→0.70, dehyd 2.53→0.48, AGR 3.24→3.27; grid CH4 1.91, dehyd 1.52; H2 burn renewable 1.18 vs onsite 1.15.\n')
r = G['H2-rich, reinject']
p(f"**H2-rich reinject, P(≤0.45)** onsite {pct((r.onsite <= .45).mean())}% → renewable {pct((r.renewable <= .45).mean())}% (old 45→96)\n")
p('**Break-even EF and tail-gas power EF** (g CO2eq/kWh), median (25th–75th; 5th–95th):\n')
p('| group | break-even EF | tail-gas power EF |\n|---|---|---|')
q = lambda v: f"{v.median():.0f} ({v.quantile(.25):.0f}–{v.quantile(.75):.0f}; {v.quantile(.05):.0f}–{v.quantile(.95):.0f})"
for k in ['H2-rich, reinject', 'H2-rich, burn', 'H2-rich, all', 'CH4-bearing', 'Acid, dehyd–PSA', 'Acid, amine AGR', 'All']:
    p(f"| {k} | {q(G[k].breakeven_EF)} | {q(G[k].tailgas_EF)} |")
p('\nOld break-even: 137/113/355/678/7 (5–17) for H2 reinject/H2 all/CH4/dehyd/AGR; old tail-gas EF 209/434/1040/12 (H2 reinject/CH4/dehyd/AGR). '
  'Tail-gas power EF = OPGEE waste_emission_rate (g CO2/MJ tail gas) × 3.6 / 0.40, weighted over years by tail-gas energy burned; it reproduces the old per-trial values exactly on the 2,664 manuscript trials, so differences from the old medians are from the larger trial set and the old values\' trial subset.\n')
p('**Share of realizations where imported power beats onsite** (CI_import < CI_onsite), renewable / grid / diesel:\n')
p('| group | renewable | grid | diesel |\n|---|---|---|---|')
for k, g in G.items():
    p(f"| {k} | " + ' | '.join(pct((g[s] < g.onsite).mean()) for s in PW[1:]) + ' |')
p('\nOld: H2 reinject 100/0/0, CH4 100/43/0, dehyd 100/77/25, AGR 4/1/0.\n')

c = G['CH4-bearing']
p('### CH4-bearing tail-gas options\n')
p('Burn all tail gas, derived post hoc from the final base runs exactly as before: reinjection compressor and well emissions removed, '
  'surplus tail gas combusted completely (CH4 and CO2 to CO2, no slip), H2 emitted minus reinjection H2 fugitives. '
  'On the 997 manuscript CH4 trials this gives 5.73, matching the old value, so the derivation is reproduced.\n')
rng = lambda v: f"{v.mean():.2f} ({v.quantile(.05):.2f}–{v.quantile(.95):.2f})"
p(f"| option (n={len(c)}) | mean (5–95%) | P≤0.45 | P≤4.0 |\n|---|---|---|---|")
for lab, v in [('burn all tail gas, onsite', c.burnall_onsite), ('burn for power + reinject surplus (base)', c.onsite),
               ('reinject all + renewable', c.renewable), ('reinject all + grid', c.grid), ('reinject all + diesel', c.diesel),
               ('burn all + renewable', c.burnall_renewable), ('burn all + grid', c.burnall_grid), ('burn all + diesel', c.burnall_diesel)]:
    p(f"| {lab} | {rng(v)} | {pct((v <= .45).mean())}% | {pct((v <= 4).mean())}% |")
p('\nOld (997 trials): burn all 5.73 (2.09–9.96), P≤4 29%; base 1.82 (0.82–3.20), P≤4 99%; reinject all + renewable 0.71 (0.26–1.64), P≤0.45 31%; grid 1.92; diesel 4.05; burn all + renewable/grid/diesel 5.84/7.05/9.18.\n')

a, dd = G['Acid, amine AGR'], G['Acid, dehyd–PSA']
pc = pd.read_csv(f'{D}/lifetime_ci_by_process_category.csv'); pc['source'] = pc.source.astype(str)
pc = pc.merge(T[['config', 'source', 'trial']], on=['config', 'source', 'trial'])
def share(cfg, proc, cat='Combustion'):
    x = pc[pc.config == cfg]
    col = [c_ for c_ in x.columns if c_ not in ('config', 'source', 'trial', 'process', 'category')][0]
    tot = x.groupby(['source', 'trial'])[col].sum().mean(); part = x[(x.process == proc) & (x.category == cat)].groupby(['source', 'trial'])[col].sum().sum() / x.groupby(['source', 'trial']).ngroups
    return part, tot
ra, ta = share('acid_agr_withGWP', 'AcidGasRemoval'); rd, td = share('acid_dehyd_withGWP', 'OnsiteElectricityGeneration')
p('### Acid-bearing: AGR vs dehydration–PSA (onsite power)\n')
p(f"AGR (n={len(a)}): mean {f2(a.onsite.mean())}, median {f2(a.onsite.median())}, P95 {f2(a.onsite.quantile(.95))}. "
  f"Dehyd–PSA (n={len(dd)}): mean {f2(dd.onsite.mean())}, median {f2(dd.onsite.median())}, P95 {f2(dd.onsite.quantile(.95))}. (old 3.24/2.02/10.2 vs 2.53/2.30/5.5)\n")
p(f"AGR reboiler (AcidGasRemoval combustion) {ra:.2f} of {ta:.2f} mean CI = {100 * ra / ta:.0f}% (R2 says 86%; old R3 88%). "
  f"Dehyd–PSA onsite generator combustion {rd:.2f} of {td:.2f} = {100 * rd / td:.0f}%.\n")
p('Median CI by CO2 bin (AGR / dehyd–PSA):\n')
p('| CO2 (mol%) | AGR median (n) | dehyd median (n) |\n|---|---|---|')
for lo, hi in [(0, 5), (5, 10), (10, 15), (15, 20.01)]:
    xa = a[(a.gas_comp_CO2 >= lo) & (a.gas_comp_CO2 < hi)].onsite; xd = dd[(dd.gas_comp_CO2 >= lo) & (dd.gas_comp_CO2 < hi)].onsite
    p(f"| {lo}–{int(hi)} | {f2(xa.median())} ({len(xa)}) | {f2(xd.median())} ({len(xd)}) |")
sel = lambda x: x[(x.gas_comp_H2 >= 50) & (x.gas_comp_H2 < 60) & (x.gas_comp_CO2 >= 15)].onsite
p(f"| H2 50–60%, CO2 15–20% | {f2(sel(a).median())} ({len(sel(a))}) | {f2(sel(dd).median())} ({len(sel(dd))}) |")
p('\nOld: 0.37/0.87; 1.00/1.52; 2.37/2.57; 5.61/3.87; H2 50–60 & CO2 15–20: 12.46/5.93.\n')

p('## R4 (regulatory CI: no H2 leakage)\n')
reg = lambda g, s: g[f'{s}_reg']
p('**Onsite, all developments, P(≤ threshold)**: ' + ', '.join(f"{v:g}: {pct((T.onsite_reg <= v).mean())}%" for v in TH.values()) + ' (old 20/26/75/82/92/95)\n')
p('**P(≤0.45)** onsite / renewable / grid / diesel:\n')
p('| group | onsite | renewable | grid | diesel |\n|---|---|---|---|---|')
for k in ['H2-rich, all', 'H2-rich, reinject', 'H2-rich, burn', 'CH4-bearing', 'Acid, dehyd–PSA', 'Acid, amine AGR', 'All']:
    g = G[k]; p(f"| {k} | " + ' | '.join(pct((reg(g, s) <= .45).mean()) for s in PW) + ' |')
p('\nOld: H2-rich 48/65/6/0, CH4 0.2/43/0/0, dehyd 6/100/2/0, AGR 19/17/0.3/0, all 20/55/2/0; H2 burn 0 for all; H2 reinject 74/100/10/0.\n')
p('**P(≤3.38, EU)** onsite / renewable, all: ' + f"{pct((T.onsite_reg <= 3.38).mean())} / {pct((T.renewable_reg <= 3.38).mean())}%\n")
best = T[[f'{s}_reg' for s in PW]].min(axis=1)
p('**Best power source per trial**, P(≤ threshold): ' + ', '.join(f"{v:g}: {pct((best <= v).mean())}%" for v in TH.values()) + ' (old 0.45: 55, 0.6: 64, 2.0: 93, 3.38: 96)\n')
p(f"**Leakage**, onsite: P(≤0.45) regulatory {pct((T.onsite_reg <= .45).mean())}% → climate-complete {pct((T.onsite <= .45).mean())}% (old 20→12). "
  'Share of regulatory qualifiers that fail once H2 leakage is counted: ' +
  ', '.join(f"{v:g}: {pct(((T.onsite_reg <= v) & (T.onsite > v)).sum() / (T.onsite_reg <= v).sum())}%" for v in TH.values()) +
  ' (old 41/23/4/3.6/1.7/1.0). Share of all developments that change outcome: ' +
  ', '.join(f"{v:g}: {pct(((T.onsite_reg <= v) & (T.onsite > v)).mean())}%" for v in TH.values()) + '\n')

# r4_pqualify.csv in the fig4.py format
lab = {'H2_rich_high_P_withGWP': 'Hydrogen-rich', 'H2_rich_low_P_withGWP': 'Hydrogen-rich', 'CH4_rich_high_P_withGWP': 'Methane-bearing',
       'CH4_rich_low_P_withGWP': 'Methane-bearing', 'acid_dehyd_withGWP': 'Acid, dehydration–PSA', 'acid_agr_withGWP': 'Acid, amine AGR'}
T['grp'] = T.config.map(lab); rows = []
for basis, suf in [('regulatory', '_reg'), ('climate', '')]:
    for g, x in list(T.groupby('grp', sort=False)) + [('All', T)]:
        for s in PW:
            v = x[s + suf]
            rows.append(dict(basis=basis, group=g, power=s, n=len(v), mean=v.mean(), **{k: 100 * (v <= t).mean() for k, t in TH.items()}))
pd.DataFrame(rows).to_csv(f'{OUT}/r4_pqualify.csv', index=False)
open(f'{OUT}/R3_R4_numbers.md', 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
