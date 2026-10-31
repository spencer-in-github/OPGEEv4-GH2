# R3 and R4 numbers on the final runs

5,186 wellsite_leak_mc trials (manuscript + fill; composition-fill excluded), final model (branch jt3siv: per-trial fugitives, wellsite leaks, H2 GWP100 11.6). Power-source CI from one grid-import run per trial (renewable 29.5, grid 365, diesel 956 g/kWh). Imported power keeps each trial's sampled tail-gas fate, so H2-rich burn-all trials still burn their surplus. Counts: H2-rich 1645 (reinject 1044, burn 601), CH4-bearing 1991, dehyd–PSA 748, AGR 802.

## R3 (climate-complete CI, kgCO2eq/kgH2)

**All developments, mean CI** onsite/renewable/grid/diesel: 1.79 / 1.02 / 2.02 / 3.78 (old 1.76/1.00/1.98/3.70)

**Share ≤ 0.45**: onsite 10.7% → renewable 41.1% (old 12→41)

**Share ≤ 4.0**: onsite 93.4% → diesel 65.1% (old 94→67)

**Mean CI by group** (onsite / renewable / grid / diesel), with change for renewable:

| group | n | onsite | renewable | grid | diesel | renewable vs onsite |
|---|---|---|---|---|---|---|
| H2-rich, reinject | 1044 | 0.51 | 0.22 | 1.10 | 2.65 | -57% |
| H2-rich, burn | 601 | 1.05 | 1.08 | 1.42 | 2.00 | +3% |
| H2-rich, all | 1645 | 0.71 | 0.53 | 1.21 | 2.41 | -25% |
| CH4-bearing | 1991 | 1.83 | 0.70 | 1.93 | 4.09 | -62% |
| Acid, dehyd–PSA | 748 | 2.45 | 0.47 | 1.54 | 3.41 | -81% |
| Acid, amine AGR | 802 | 3.29 | 3.33 | 4.36 | 6.17 | +1% |
| All | 5186 | 1.79 | 1.02 | 2.02 | 3.78 | -43% |

Old: renewable H2 reinject 0.49→0.21, CH4 1.82→0.70, dehyd 2.53→0.48, AGR 3.24→3.27; grid CH4 1.91, dehyd 1.52; H2 burn renewable 1.18 vs onsite 1.15.

**H2-rich reinject, P(≤0.45)** onsite 42.5% → renewable 96.1% (old 45→96)

**Break-even EF and tail-gas power EF** (g CO2eq/kWh), median (25th–75th; 5th–95th):

| group | break-even EF | tail-gas power EF |
|---|---|---|
| H2-rich, reinject | 135 (113–178; 98–261) | 210 (169–287; 139–467) |
| H2-rich, burn | -1 (-2–-0; -4–-0) | 276 (220–398; 160–661) |
| H2-rich, all | 111 (-1–151; -3–235) | 234 (183–324; 143–543) |
| CH4-bearing | 353 (305–389; 231–432) | 435 (394–471; 321–509) |
| Acid, dehyd–PSA | 643 (351–944; 115–1461) | 980 (553–1496; 186–2366) |
| Acid, amine AGR | 6 (5–9; 2–22) | 12 (9–16; 7–26) |
| All | 236 (13–370; -1–823) | 371 (188–467; 10–1289) |

Old break-even: 137/113/355/678/7 (5–17) for H2 reinject/H2 all/CH4/dehyd/AGR; old tail-gas EF 209/434/1040/12 (H2 reinject/CH4/dehyd/AGR). Tail-gas power EF = OPGEE waste_emission_rate (g CO2/MJ tail gas) × 3.6 / 0.40, weighted over years by tail-gas energy burned; it reproduces the old per-trial values exactly on the 2,664 manuscript trials, so differences from the old medians are from the larger trial set and the old values' trial subset.

**Share of realizations where imported power beats onsite** (CI_import < CI_onsite), renewable / grid / diesel:

| group | renewable | grid | diesel |
|---|---|---|---|
| H2-rich, reinject | 100.0 | 0.0 | 0.0 |
| H2-rich, burn | 0.7 | 0.0 | 0.0 |
| H2-rich, all | 63.7 | 0.0 | 0.0 |
| CH4-bearing | 100.0 | 41.2 | 0.0 |
| Acid, dehyd–PSA | 100.0 | 73.7 | 24.1 |
| Acid, amine AGR | 4.5 | 0.2 | 0.0 |
| All | 73.7 | 26.5 | 3.5 |

Old: H2 reinject 100/0/0, CH4 100/43/0, dehyd 100/77/25, AGR 4/1/0.

### CH4-bearing tail-gas options

Burn all tail gas, derived post hoc from the final base runs exactly as before: reinjection compressor and well emissions removed, surplus tail gas combusted completely (CH4 and CO2 to CO2, no slip), H2 emitted minus reinjection H2 fugitives. On the 997 manuscript CH4 trials this gives 5.73, matching the old value, so the derivation is reproduced.

| option (n=1991) | mean (5–95%) | P≤0.45 | P≤4.0 |
|---|---|---|---|
| burn all tail gas, onsite | 5.72 (2.06–10.33) | 0.0% | 31.0% |
| burn for power + reinject surplus (base) | 1.83 (0.82–3.31) | 0.0% | 98.8% |
| reinject all + renewable | 0.70 (0.25–1.66) | 33.0% | 100.0% |
| reinject all + grid | 1.93 (0.91–3.33) | 0.0% | 98.9% |
| reinject all + diesel | 4.09 (1.87–7.01) | 0.0% | 53.3% |
| burn all + renewable | 5.82 (2.15–10.48) | 0.0% | 29.3% |
| burn all + grid | 7.05 (2.99–12.19) | 0.0% | 15.7% |
| burn all + diesel | 9.21 (4.30–15.28) | 0.0% | 3.8% |

Old (997 trials): burn all 5.73 (2.09–9.96), P≤4 29%; base 1.82 (0.82–3.20), P≤4 99%; reinject all + renewable 0.71 (0.26–1.64), P≤0.45 31%; grid 1.92; diesel 4.05; burn all + renewable/grid/diesel 5.84/7.05/9.18.

### Acid-bearing: AGR vs dehydration–PSA (onsite power)

AGR (n=802): mean 3.29, median 1.93, P95 10.72. Dehyd–PSA (n=748): mean 2.45, median 2.22, P95 5.06. (old 3.24/2.02/10.2 vs 2.53/2.30/5.5)

AGR reboiler (AcidGasRemoval combustion) 2.84 of 3.29 mean CI = 86% (R2 says 86%; old R3 88%). Dehyd–PSA onsite generator combustion 2.07 of 2.45 = 85%.

Median CI by CO2 bin (AGR / dehyd–PSA):

| CO2 (mol%) | AGR median (n) | dehyd median (n) |
|---|---|---|
| 0–5 | 0.38 (149) | 0.85 (164) |
| 5–10 | 0.99 (202) | 1.71 (208) |
| 10–15 | 2.50 (228) | 2.60 (202) |
| 15–20 | 5.79 (223) | 3.94 (174) |
| H2 50–60%, CO2 15–20% | 12.46 (51) | 6.06 (27) |

Old: 0.37/0.87; 1.00/1.52; 2.37/2.57; 5.61/3.87; H2 50–60 & CO2 15–20: 12.46/5.93.

## R4 (regulatory CI: no H2 leakage)

**Onsite, all developments, P(≤ threshold)**: 0.45: 18.5%, 0.6: 25.1%, 2: 74.4%, 2.4: 81.8%, 3.38: 91.7%, 4: 94.5% (old 20/26/75/82/92/95)

**P(≤0.45)** onsite / renewable / grid / diesel:

| group | onsite | renewable | grid | diesel |
|---|---|---|---|---|
| H2-rich, all | 44.6 | 63.5 | 5.7 | 0.0 |
| H2-rich, reinject | 70.2 | 100.0 | 9.0 | 0.0 |
| H2-rich, burn | 0.0 | 0.0 | 0.0 | 0.0 |
| CH4-bearing | 0.2 | 45.0 | 0.0 | 0.0 |
| Acid, dehyd–PSA | 7.0 | 99.2 | 0.9 | 0.0 |
| Acid, amine AGR | 21.7 | 19.6 | 0.6 | 0.0 |
| All | 18.5 | 54.7 | 2.0 | 0.0 |

Old: H2-rich 48/65/6/0, CH4 0.2/43/0/0, dehyd 6/100/2/0, AGR 19/17/0.3/0, all 20/55/2/0; H2 burn 0 for all; H2 reinject 74/100/10/0.

**P(≤3.38, EU)** onsite / renewable, all: 91.7 / 95.5%

**Best power source per trial**, P(≤ threshold): 0.45: 55.1%, 0.6: 63.3%, 2: 92.7%, 2.4: 93.8%, 3.38: 95.6%, 4: 96.4% (old 0.45: 55, 0.6: 64, 2.0: 93, 3.38: 96)

**Leakage**, onsite: P(≤0.45) regulatory 18.5% → climate-complete 10.7% (old 20→12). Share of regulatory qualifiers that fail once H2 leakage is counted: 0.45: 42.4%, 0.6: 25.9%, 2: 4.3%, 2.4: 3.4%, 3.38: 1.9%, 4: 1.2% (old 41/23/4/3.6/1.7/1.0). Share of all developments that change outcome: 0.45: 7.9%, 0.6: 6.5%, 2: 3.2%, 2.4: 2.8%, 3.38: 1.7%, 4: 1.1%

