"""Supplementary Note (embodied emissions): post-hoc estimate of the embodied (materials) emissions of each base-case
development, onsite tail-gas power, and their contribution to lifetime CI.

OPGEEv4-GH2 books no embodied emissions (Process.compute_embodied_emissions returns 0), so this script ports the
materials inventory of OPGEE v3's 'Embodied Emissions' sheet, as used by Brandt (2023, Joule) for natural hydrogen,
to the 5,186 solved developments. All factors below are read from that sheet (joul_00001461_OPGEE_3.0a_BETA_
GeologicH2_V23_Baseline.xlsm, Ecoinvent 3.0 intensities) unless marked [this work].

Inventory per development
  Wells      every well the drilling unit counts (num_prod_wells + 1 water-injection well + 0.25 x num_prod_wells
             gas-injection wells, rounded up) plus OPGEE's 1 dry and 3 exploratory wells, each drilled to the sampled
             depth with OPGEE's 'moderate' well design: casing and tubing steel, cement, water-based mud, and an
             abandonment plug. Low/high cases use OPGEE's 'simple' and 'complex' designs.
  Surface    wellsite tubing (250 ft/well) and gathering line (3,772 ft per production well) at 3.653 lb/ft;
             separator, PSA, glycol dehydrator and amine unit masses from Brandt's field (2.85 MMscf/d), scaled
             linearly with each development's peak (year-0) raw-gas rate [this work]; compressors and pumps at
             OPGEE's 31.8 lb/bhp x 2 auxiliary factor on their year-0 power; a gas-engine generator set at 12 kg
             steel per kWe of year-0 electricity demand [this work]; OPGEE's 1.5 multiplier for unmodelled small
             equipment on all surface equipment. Brandt's oil storage tanks and crude pipeline share are dropped
             (no liquid hydrocarbon product).
  Transport  OPGEE's shipment factors per lb of steel (1,000 mi rail), cement (100 mi truck) and mud (1,000 mi rail).
Total embodied emissions are spread over the 30-year field life, like drilling diesel, so the CI increment is total
embodied tCO2e / lifetime net H2 (t).

usage: python embodied_emissions.py      -> outputs/embodied/embodied_per_trial.csv, embodied_summary.csv
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import MC, OUT as OUTROOT

OUT = OUTROOT / 'embodied'; OUT.mkdir(parents=True, exist_ok=True)
G_PER_LB = 453.59237
MMBTU_D_TO_KW = 1055.056e3 / 86400          # 1 mmbtu/d = 12.21 kW
KW_PER_HP = 0.7457
H2_LHV = 120.21; MMBTU_MJ = 1055.056
KMOL_SCF = 836.6                            # scf per kmol at 60 F, 1 atm
MW = dict(H2=2.016, C1=16.043, CO2=44.01, N2=28.014, H2O=18.015, H2S=34.08)

# ---- OPGEE v3 material intensities (Ecoinvent 3.0), gCO2e per unit
EF_STEEL = 1246.758                         # g/lb, low-alloy steel (2,748 g/kg)
EF_CEMENT = 36587.79                        # g/ft3 of moderate-density class A slurry
EF_MUD = 1014.61e6 / 18.1643e6              # g/lb of medium water-based mud (bentonite + barite) = 55.9
T_STEEL, T_CEMENT, T_MUD = 193.932e6 / 13.2711e6, 25.465e6 / 6.68257e6, 265.436e6 / 18.1643e6   # g/lb shipped
CEMENT_LB_FT3 = 6.68257e6 / 62988.2         # lb per ft3 slurry, for shipment
MUD_LB_FT3 = 18.1643e6 / 172944.4           # lb per ft3 mud
# length-specific well materials per ft of depth: (steel lb/ft, cement ft3/ft, mud ft3/ft)
WELL = {'simple': (16.265, 0.021954, 0.208752), 'moderate': (41.2167, 0.174729, 0.576481),
        'complex': (61.1491, 0.385588, 0.895139)}
PLUG_FT3 = 85.788                           # abandonment plug cement per well
DRY_EXPL_WELLS = 1 + 3                      # OPGEE number_wells_dry + number_wells_exploratory

# ---- surface equipment
TUBE_LB_FT = 3.653; TUBE_FT_WELL = 250; GATHER_FT_WELL = 3772
Q_REF = 2.8503                              # MMscf/d, Brandt's sizing basis
SEP_LB, PSA_LB, DEHY_LB, AGR_LB = 2538 / 1.5, 12690, 850.5 + 760.1, 27267.5   # lb at Q_REF (separator net of its 1.5)
COMP_LB_HP = 6360.381 / 199.7965 * 2        # 63.7 lb/bhp incl. auxiliary materials
GEN_KG_KW = 12.0                            # [this work] gas-engine genset, ~10-15 kg/kWe (e.g. 2 MW sets ~25 t)
SMALL_EQUIP = 1.5
ROTATING = ['PsaPreCompressor', 'GasReinjectionCompressor', 'SourGasCompressor', 'WaterInjection', 'DownholePump']


def load():
    lt = pd.read_csv(MC / 'lifetime_trials.csv')
    lt = lt[lt.solved == True].copy()
    K = ['config', 'source', 'trial']
    # year-0 electricity by process (kW) and total demand
    ec = pd.read_csv(MC / 'trial_year_energy_use_by_process_carrier.csv.gz')
    ec = ec[(ec.year == 0) & (ec.carrier == 'Electricity')]
    kw = ec.pivot_table(index=K, columns='process', values='value', aggfunc='sum').fillna(0) * MMBTU_D_TO_KW
    rot_kw = kw.reindex(columns=ROTATING, fill_value=0).sum(axis=1).rename('rot_kw')
    gen_kw = kw.sum(axis=1).rename('gen_kw')
    # peak raw-gas rate: lifetime wellhead gas scaled by year-0 share of lifetime H2 output
    mb = pd.read_csv(MC / 'trial_material_balance.csv.gz')
    mb = mb[(mb.stream == 'Reservoir => ReservoirWellInterface') & (mb.phase == 'gas')]
    mb = mb[mb.component != 'H2O']
    kmol = (mb.t_x_days_30yr * 1000 / mb.component.map(MW)).groupby([mb.config, mb.source, mb.trial]).sum()
    cn = pd.read_csv(MC / 'trial_year_ci_by_node.csv.gz')
    y0 = cn[cn.year == 0].set_index(K).energy_output * MMBTU_MJ / H2_LHV / 1000
    lt = lt.set_index(K)
    q0 = (kmol * KMOL_SCF / 1e6 * y0 / lt.H2_prod).rename('q0_mmscfd')
    return lt.join([rot_kw, gen_kw, q0]).reset_index()


def embodied(d, design='moderate'):
    st, cm, md = WELL[design]
    n_dev = np.ceil(1.25 * d.num_prod_wells + 1)
    n = n_dev + DRY_EXPL_WELLS
    ft = n * d.depth
    w_steel = ft * st
    w_cement = ft * cm + n * PLUG_FT3
    w_mud = ft * md * MUD_LB_FT3
    acid_agr = d.config.eq('acid_agr_withGWP'); dehy = d.config.eq('acid_dehyd_withGWP')
    proc = (SEP_LB + PSA_LB + DEHY_LB * dehy + AGR_LB * acid_agr) * d.q0_mmscfd / Q_REF
    rot = COMP_LB_HP * d.rot_kw / KW_PER_HP
    gen = GEN_KG_KW * d.gen_kw / 0.45359237
    piping = TUBE_LB_FT * (TUBE_FT_WELL * n_dev + GATHER_FT_WELL * d.num_prod_wells)
    s_steel = SMALL_EQUIP * (proc + rot + gen) + piping
    t = 1e-6   # g -> t
    out = pd.DataFrame({
        'wells_n': n, 'well_steel_lb': w_steel, 'surface_steel_lb': s_steel,
        'Well steel': w_steel * EF_STEEL * t,
        'Well cement and mud': (w_cement * EF_CEMENT + w_mud * EF_MUD) * t,
        'Surface equipment and piping': s_steel * EF_STEEL * t,
        'Material transport': ((w_steel + s_steel) * T_STEEL + w_cement * CEMENT_LB_FT3 * T_CEMENT
                               + w_mud * T_MUD) * t,
    })
    out['embodied_t'] = out[['Well steel', 'Well cement and mud', 'Surface equipment and piping',
                             'Material transport']].sum(axis=1)
    return out


COMP = ['Well steel', 'Well cement and mud', 'Surface equipment and piping', 'Material transport']

if __name__ == '__main__':
    d = load()
    h2_t = d.H2_prod * 365                                   # lifetime net H2, t (H2_prod is t/d summed over 30 yr)
    base = embodied(d, 'moderate')
    res = pd.concat([d[['config', 'source', 'trial', 'num_prod_wells', 'depth', 'q0_mmscfd', 'rot_kw', 'gen_kw', 'CI']]
                     .rename(columns={'CI': 'CI_base'}), base], axis=1)
    res['h2_lifetime_t'] = h2_t
    res['CI_embodied'] = base.embodied_t / h2_t
    res['CI_well_steel'] = base['Well steel'] / h2_t
    res['CI_well_cement_mud'] = base['Well cement and mud'] / h2_t
    res['CI_surface'] = base['Surface equipment and piping'] / h2_t
    res['CI_transport'] = base['Material transport'] / h2_t
    for k in ('simple', 'complex'):
        res[f'CI_embodied_{k}'] = embodied(d, k).embodied_t / h2_t
    res['CI_with_embodied'] = res.CI_base + res.CI_embodied
    res['embodied_share'] = res.CI_embodied / res.CI_with_embodied
    res.to_csv(OUT / 'embodied_per_trial.csv', index=False)

    def summ(g):
        return pd.Series({
            'n': len(g), 'CI_base_mean': g.CI_base.mean(),
            'CI_embodied_mean': g.CI_embodied.mean(), 'CI_embodied_median': g.CI_embodied.median(),
            'CI_embodied_p5': g.CI_embodied.quantile(.05), 'CI_embodied_p95': g.CI_embodied.quantile(.95),
            'CI_embodied_simple_mean': g.CI_embodied_simple.mean(),
            'CI_embodied_complex_mean': g.CI_embodied_complex.mean(),
            'CI_well_steel_mean': g.CI_well_steel.mean(), 'CI_well_cement_mud_mean': g.CI_well_cement_mud.mean(),
            'CI_surface_mean': g.CI_surface.mean(), 'CI_transport_mean': g.CI_transport.mean(),
            'increase_of_mean_CI_pct': 100 * g.CI_embodied.mean() / g.CI_base.mean(),
            'embodied_share_median_pct': 100 * g.embodied_share.median(),
            'embodied_t_per_well_median': (g.embodied_t / g.wells_n).median(),
            'embodied_kt_per_dev_median': g.embodied_t.median() / 1e3,
        })
    order = ['H2_rich_high_P_withGWP', 'H2_rich_low_P_withGWP', 'CH4_rich_high_P_withGWP', 'CH4_rich_low_P_withGWP',
             'acid_agr_withGWP', 'acid_dehyd_withGWP']
    s = res.groupby('config').apply(summ, include_groups=False).reindex(order)
    s.loc['all'] = summ(res)
    s.to_csv(OUT / 'embodied_summary.csv')
    pd.set_option('display.width', 250)
    print(s.T.round(3).to_string())
