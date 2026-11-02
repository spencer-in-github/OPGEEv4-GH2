"""CH4 co-product allocation for methane-bearing developments (configurations 3 and 4).

usage: python ch4_coproduct_allocate.py [OUTDIR MC_DIR] (defaults: outputs/ch4_coproduct, data/mc)

Scenario "CH4 sales": power is imported (grid 365, renewable 29.5, diesel 956 g CO2e/kWh), no tail gas is
burned for power, and the PSA tail gas goes to a CH4 recovery unit downstream of PSA. Pipeline-quality CH4 is
compressed and sold; the reject stream (slipped H2, N2, CO2, unrecovered CH4) is reinjected as in the base design.
Built from the wellsite-leak Monte Carlo base runs (onsite power, surplus reinjected), trial-year by trial-year:
  - all processes other than OnsiteElectricityGeneration and the reinjection compressor/well keep their
    emissions and electricity use (identical physics with imported power);
  - reinjection compressor electricity and reinjection fugitives (per gas) scale from the reinjected surplus
    (1 - p_burned) to the reject stream;
  - CH4 recovery takes UPGRADE_KWH per Nm3 of tail gas, sales compression SALES_KWH per Nm3 of CH4 sold, and each
    of the two units leaks CH4 at the reinjection compressor's per-throughput rate.
Lifetime totals: 8 simulated years, log-linear interpolation (linear if any value <= 0), as in process_level.py.
Allocation shares (to H2) by energy (LHV), mass and market value; CI in kg CO2e/kg H2.
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, OUT as OUTROOT

ARG = sys.argv[1:] or [str(OUTROOT / 'ch4_coproduct'), str(MC)]
OUT = ARG[0]; os.makedirs(OUT, exist_ok=True)
D = ARG[1]  # directory with the base Monte Carlo outputs (03_process_runs/process_level.py)
CFG = ['CH4_rich_high_P_withGWP', 'CH4_rich_low_P_withGWP']
K = ['config', 'source', 'trial']
Y = [0, 2, 4, 7, 11, 16, 22, 29]; YY = np.arange(30)
EF = {'renewable': 29.5, 'grid': 365.0, 'diesel': (78491 + 19559.27325) / 0.35 / 293.07107}  # g CO2e/kWh
GWP = {'CH4': 34.0, 'CO2': 1.0, 'H2': 11.6}           # OPGEE tables/GWP.csv, AR5_CCF, H2 = 11.6
MW = {'H2': 2.016, 'CH4': 16.043, 'N2': 28.014, 'CO2': 44.01}
LHV = {'H2': 120.21, 'CH4': 50.0}                      # MJ/kg (OPGEE)
CH4_HHV_MMBTU_KG = 55.5 / 1055.056                     # MMBtu/kg
MMBTU_KWH = 293.07107; NM3_MOL = 0.0224141; MMBTU_MJ = 1055.056
RECOVERY = 0.95                                        # CH4 recovered from tail gas
UPGRADE_KWH = {'low': 0.15, 'central': 0.25, 'high': 0.40}   # kWh per Nm3 tail gas fed to CH4 recovery
H2_PRICE = {'low': 1.0, 'central': 2.0, 'high': 5.0}   # USD/kg
NG_PRICE = {'low': 2.19, 'central': 3.52, 'high': 6.0} # USD/MMBtu HHV (EIA Henry Hub annual average 2024, 2025; high case)
THRESH = [0.45, 2.4, 4.0]
REINJ = ['GasReinjectionCompressor', 'GasReinjectionWell']
TAIL_P = 14.7                                          # psia, PSA tail gas (PSA_waste_gas_P)
REJECT_P = float(os.environ.get('REJECT_P', 101.5))    # psia, reject leaving CH4 recovery (7 bar; 14.7 = recompress from atm)
RES_P_CFG3 = 4500.0                                    # psia, fixed res_press of configuration 3 (CH4_simple_water_inj.csv)


def stage_work(ratio, k=1.4):
    """Relative multistage compression work, OPGEE stage rule (fewest stages, <= 5, with stage ratio < 5)."""
    e = (k - 1) / k
    for n in range(1, 6):
        if ratio ** (1 / n) < 5: break
    return n * (ratio ** (e / n) - 1)


def sales_kwh_per_nm3(p1=101.325, p2=7000., T=310., k=1.31, stages=2, eta=0.75, motor=0.95):
    """Electricity per Nm3 CH4 to compress the CH4 product, multistage isentropic with intercooling.
    p1, p2 in kPa; default 7 bar (recovery outlet) to 70 bar (pipeline) is set below."""
    e = (k - 1) / k
    w = 8.314 * T / e * stages * ((p2 / p1) ** (e / stages) - 1) / eta / motor  # J/mol
    return w / NM3_MOL / 3.6e6


SALES_KWH = sales_kwh_per_nm3(p1=700., p2=7000.)


def interp(s):
    s = s.reindex(Y).fillna(0)
    if (s <= 0).any(): return np.interp(YY, Y, s.values).sum()
    return np.exp(np.interp(YY, Y, np.log(s.values))).sum()


inp = pd.read_csv(f'{D}/lifetime_trials.csv')
inp = inp[inp.config.isin(CFG) & inp.solved & (inp.source == 'manuscript')]
gas = pd.read_csv(f'{D}/trial_year_emissions_by_process_gas_category.csv.gz')
gas = gas[gas.config.isin(CFG) & (gas.source == 'manuscript')]
ec = pd.read_csv(f'{D}/trial_year_energy_use_by_process_carrier.csv.gz')
ec = ec[ec.config.isin(CFG) & (ec.source == 'manuscript') & (ec.carrier == 'Electricity')]
el = pd.read_csv(f'{D}/trial_year_onsite_electricity_tail_gas.csv.gz')
el = el[el.config.isin(CFG) & (el.source == 'manuscript')]
eo = pd.read_csv(f'{D}/trial_year_ci_by_node.csv.gz', usecols=K + ['year', 'energy_output'])
eo = eo[eo.config.isin(CFG) & (eo.source == 'manuscript')]

ty = eo.set_index(K + ['year'])
ty['H2_kg'] = ty.energy_output * MMBTU_MJ / LHV['H2']                          # kg/d
ghg = gas[gas.gas == 'GHG']
ty['GHG_fixed'] = ghg[~ghg.process.isin(REINJ + ['OnsiteElectricityGeneration'])].groupby(K + ['year']).t_per_d.sum() * 1e3
ty['GHG_onsite_gen'] = ghg[ghg.process == 'OnsiteElectricityGeneration'].groupby(K + ['year']).t_per_d.sum() * 1e3
ty['GHG_reinj_on'] = ghg[ghg.process.isin(REINJ)].groupby(K + ['year']).t_per_d.sum() * 1e3
h2e = gas[gas.gas == 'H2']
ty['H2em_fixed'] = h2e[~h2e.process.isin(REINJ)].groupby(K + ['year']).t_per_d.sum() * 1e3
for g in ['CH4', 'CO2', 'H2']:
    s = gas[(gas.gas == g) & gas.process.isin(REINJ)]
    ty[f'fug_{g}_reinj_on'] = s.groupby(K + ['year']).t_per_d.sum() * 1e3
    ty[f'fug_{g}_rc_on'] = s[s.process == 'GasReinjectionCompressor'].groupby(K + ['year']).t_per_d.sum() * 1e3
kwh = ec.assign(kwh=ec.value * MMBTU_KWH)
ty['kWh_other'] = kwh[kwh.process != 'GasReinjectionCompressor'].groupby(K + ['year']).kwh.sum()
ty['kWh_rc_on'] = kwh[kwh.process == 'GasReinjectionCompressor'].groupby(K + ['year']).kwh.sum()
e = el.set_index(K + ['year'])
ty['p_burn'] = e.percentage_waste_gas_burned
ty['tail_kg'] = e.burned_waste_gas_mass_t_d / e.percentage_waste_gas_burned * 1e3
ty['tail_LHV_model'] = e.waste_heating_value_mj_kg
ty = ty.fillna({c: 0 for c in ty.columns if c not in ('p_burn', 'tail_kg', 'tail_LHV_model')}).reset_index()

# tail-gas composition per mole of PSA feed (gas_comp in mol%; slipped H2 only)
c = inp.set_index(K)
mol = pd.DataFrame({'H2': c.gas_comp_H2 * c.slip_rate, 'CH4': c.gas_comp_C1, 'N2': c.gas_comp_N2.clip(lower=0),
                    'CO2': c.gas_comp_CO2}) / 100
mass = sum(mol[g] * MW[g] for g in mol)
comp = pd.DataFrame({'mol_per_kg_tail': mol.sum(1) / mass * 1e3, 'xCH4_tail': mol.CH4 / mol.sum(1),
                     'wCH4_tail': mol.CH4 * MW['CH4'] / mass,
                     'res_press': c.res_press,
                     'LHV_calc': (mol.H2 * MW['H2'] * LHV['H2'] + mol.CH4 * MW['CH4'] * LHV['CH4']) / mass}).reset_index()
ty = ty.merge(comp, on=K)

surplus = 1 - ty.p_burn
n_tail = ty.tail_kg * ty.mol_per_kg_tail                                     # mol/d
n_ch4 = n_tail * ty.xCH4_tail
f_rej = 1 - RECOVERY * ty.xCH4_tail                                          # reject / tail, molar
# reject enters the reinjection compressor at REJECT_P instead of the tail-gas pressure; discharge = res_press + 500
p_dis = np.where(ty.config == 'CH4_rich_high_P_withGWP', RES_P_CFG3, ty.res_press) + 500
w_rej = np.array([stage_work(p / REJECT_P) / stage_work(p / TAIL_P) for p in p_dis])
ch4_rec_kg = n_ch4 * RECOVERY * MW['CH4'] / 1e3
rc_leak = ty.fug_CH4_rc_on / (ty.tail_kg * ty.wCH4_tail * surplus)           # CH4 leaked per CH4 compressed
ty['CH4_leak_new'] = 2 * rc_leak * ch4_rec_kg
ty['CH4_sold_kg'] = ch4_rec_kg - ty.CH4_leak_new
# reinjection (reject stream) fugitives, per gas, scaled from the onsite-run surplus
fCH4 = ty.fug_CH4_reinj_on / surplus * (1 - RECOVERY)
fCO2 = ty.fug_CO2_reinj_on / surplus; fH2 = ty.fug_H2_reinj_on / surplus
ty['GHG_reinj_sales'] = fCH4 * GWP['CH4'] + fCO2 + fH2 * GWP['H2'] + ty.CH4_leak_new * GWP['CH4']
ty['H2em_sales'] = ty.H2em_fixed + fH2
ty['GHG_reinj_all'] = ty.GHG_reinj_on / surplus                              # validation: reinject all
ty['H2em_reinj_all'] = ty.H2em_fixed + ty.fug_H2_reinj_on / surplus
ty['kWh_reinj_all'] = ty.kWh_other + ty.kWh_rc_on / surplus
for lvl, u in UPGRADE_KWH.items():
    ty[f'kWh_sales_{lvl}'] = (ty.kWh_other + ty.kWh_rc_on / surplus * f_rej * w_rej + u * n_tail * NM3_MOL
                              + SALES_KWH * ty.CH4_sold_kg * 1e3 / MW['CH4'] * NM3_MOL)

cols = ['H2_kg', 'GHG_fixed', 'GHG_onsite_gen', 'GHG_reinj_on', 'GHG_reinj_sales', 'GHG_reinj_all', 'H2em_fixed',
        'H2em_sales', 'H2em_reinj_all', 'kWh_reinj_all', 'CH4_sold_kg', 'kWh_other'] + [f'kWh_sales_{l}' for l in UPGRADE_KWH]
lt = ty.groupby(K)[cols].apply(lambda d: pd.Series({col: interp(d.set_index(ty.loc[d.index, 'year'])[col]) for col in cols}))
lt = lt.join(inp.set_index(K)[['gas_comp_H2', 'gas_comp_C1', 'slip_rate', 'CI']]).reset_index()
H = lt.H2_kg
lt['CI_onsite_check'] = (lt.GHG_fixed + lt.GHG_onsite_gen + lt.GHG_reinj_on) / H
lt['CH4_per_H2'] = lt.CH4_sold_kg / H
sh = {'energy': H * LHV['H2'] / (H * LHV['H2'] + lt.CH4_sold_kg * LHV['CH4']),
      'mass': H / (H + lt.CH4_sold_kg)}
for lvl in H2_PRICE:
    vh = H * H2_PRICE[lvl]; vc = lt.CH4_sold_kg * CH4_HHV_MMBTU_KG * NG_PRICE[lvl]
    sh[f'economic_{lvl}'] = vh / (vh + vc)
# economic with central H2 and high/low gas only, and the reverse (bounds)
vc_hi = lt.CH4_sold_kg * CH4_HHV_MMBTU_KG * NG_PRICE['high']; vc_lo = lt.CH4_sold_kg * CH4_HHV_MMBTU_KG * NG_PRICE['low']
sh['economic_minH2share'] = H * H2_PRICE['low'] / (H * H2_PRICE['low'] + vc_hi)
sh['economic_maxH2share'] = H * H2_PRICE['high'] / (H * H2_PRICE['high'] + vc_lo)
for k_, v in sh.items(): lt[f'share_H2_{k_}'] = v

rows = []
for src, ef in EF.items():
    lt[f'reinj_all_{src}'] = (lt.GHG_fixed + lt.GHG_reinj_all + lt.kWh_reinj_all * ef / 1e3) / H
    lt[f'reinj_all_{src}_noH2'] = lt[f'reinj_all_{src}'] - GWP['H2'] * lt.H2em_reinj_all / H
    for lvl in UPGRADE_KWH:
        tot = (lt.GHG_fixed + lt.GHG_reinj_sales + lt[f'kWh_sales_{lvl}'] * ef / 1e3) / H
        noh2 = tot - GWP['H2'] * lt.H2em_sales / H
        lt[f'sales_{src}_{lvl}_unalloc'] = tot; lt[f'sales_{src}_{lvl}_unalloc_noH2'] = noh2
        for k_ in sh:
            lt[f'sales_{src}_{lvl}_{k_}'] = tot * lt[f'share_H2_{k_}']
            lt[f'sales_{src}_{lvl}_{k_}_noH2'] = noh2 * lt[f'share_H2_{k_}']
lt.to_csv(f'{OUT}/ch4_coproduct_per_trial.csv', index=False)


def summ(v, label, boundary, src, lvl, method):
    r = dict(power=src, upgrade_energy=lvl, method=method, boundary=boundary, case=label, N=len(v), mean=v.mean(),
             p5=v.quantile(.05), median=v.median(), p95=v.quantile(.95))
    r.update({f'P(CI<={t})': (v <= t).mean() for t in THRESH})
    return r


for src in EF:
    for b, suf in [('regulatory', '_noH2'), ('climate-complete', '')]:
        rows.append(summ(lt[f'reinj_all_{src}{suf}'], 'reinject all tail gas (manuscript)', b, src, '-', 'none'))
        for lvl in UPGRADE_KWH:
            for m in ['unalloc'] + list(sh):
                rows.append(summ(lt[f'sales_{src}_{lvl}_{m}{suf}'], 'CH4 sold', b, src, lvl,
                                 'none' if m == 'unalloc' else m))
S = pd.DataFrame(rows)
S.round(4).to_csv(f'{OUT}/ch4_coproduct_summary.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
print('sales compression kWh/Nm3 CH4', round(SALES_KWH, 4))
print(lt[[c for c in lt.columns if c.startswith('share_H2')] + ['CH4_per_H2']].describe().round(3).T)
print('onsite reconstruction vs lifetime CI: max abs diff', (lt.CI_onsite_check - lt.CI).abs().max(), 'mean', (lt.CI_onsite_check - lt.CI).mean())
print('tail LHV calc vs model:', (ty.LHV_calc / ty.tail_LHV_model).describe().round(3).to_dict())
print(S[(S.upgrade_energy.isin(['central', '-'])) & S.method.isin(['none', 'energy', 'mass', 'economic_central'])].round(3).to_string())
