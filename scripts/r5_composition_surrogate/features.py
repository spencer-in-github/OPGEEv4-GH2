"""Shared feature definitions for the R5 CI surrogate (corrected OPGEEv4-GH2, manuscript MCS ranges)."""
import numpy as np, pandas as pd
DECLINE_SUM = 365 * 0.1 * sum(0.9 ** k for k in range(30))   # GOR (scf/bbl) x this = 30-yr gas per field (scf)
CONFIGS = ['H2_rich_high_P_withGWP', 'H2_rich_low_P_withGWP', 'CH4_rich_high_P_withGWP', 'CH4_rich_low_P_withGWP',
           'acid_dehyd_withGWP', 'acid_agr_withGWP']
FEATURES = ['h2_pct', 'ch4_pct', 'co2_pct', 'h2s_pct', 'n2_pct', 'depth_ft', 'wells', 'eur_bcf_per_well', 'wgr',
            'psa_slip', 'psa_suction_psia', 'pressure_gradient', 'downhole_pump', 'amine_agr', 'acid_treatment',
            'reinject_surplus']
TARGETS = {'onsite_other': 'regulatory CI with onsite power (kg CO2e/kg H2)',
           'onsite_h2': 'H2 emitted per kg H2, onsite power',
           'imported_other': 'regulatory CI with zero-carbon imported power',
           'kwh': 'imported electricity, kWh per kg H2',
           'imported_h2': 'H2 emitted per kg H2, imported power'}
EF = {'grid': 365.0, 'renewable': 29.5, 'diesel': (78491 + 19559.27325) / 0.35 / 293.07107}
FLOOR = 1e-6


def features(d):
    """Model features from trial inputs (OPGEE trial_data names + config)."""
    f = pd.DataFrame(index=d.index)
    f['h2_pct'] = d.gas_comp_H2; f['ch4_pct'] = d.gas_comp_C1; f['co2_pct'] = d.gas_comp_CO2
    f['h2s_pct'] = d.gas_comp_H2S; f['n2_pct'] = d.gas_comp_N2.clip(lower=0)
    f['depth_ft'] = d.depth; f['wells'] = d.num_prod_wells
    f['eur_bcf_per_well'] = d.GOR * DECLINE_SUM / 1e9 / d.num_prod_wells
    f['wgr'] = (d.WGR if 'WGR' in d else np.nan); f['wgr'] = f.wgr.fillna(d.WOR / d.GOR * 1e6)
    f['psa_slip'] = d.slip_rate; f['psa_suction_psia'] = d['PsaPreCompressor.suction_pressure']
    f['pressure_gradient'] = (d.res_press / d.depth) if 'res_press' in d else np.nan
    low = d.config.str.contains('low_P') | d.config.str.startswith('acid')
    f['downhole_pump'] = low.astype(int)
    f['amine_agr'] = (d.config == 'acid_agr_withGWP').astype(int)
    f['acid_treatment'] = d.config.str.startswith('acid').astype(int)
    r = d.onsite_generation_waste_gas_reinjection if 'onsite_generation_waste_gas_reinjection' in d else np.nan
    f['reinject_surplus'] = pd.Series(r, index=d.index).where(d.config.str.startswith('H2'), 1).fillna(1)
    return f[FEATURES].astype(float)


def targets(d, gwp=11.6):
    t = pd.DataFrame(index=d.index)
    t['onsite_h2'] = d.h2_onsite; t['imported_h2'] = d.h2_imported
    t['onsite_other'] = d.onsite - gwp * d.h2_onsite
    t['imported_other'] = d.ext_noelec - gwp * d.h2_imported
    t['kwh'] = d.kWh_per_kg
    return t


def combine(p, source='onsite', ef=None, gwp=11.6, basis='regulatory'):
    """CI from predicted parts. p: DataFrame with TARGETS columns (linear units)."""
    if source == 'onsite':
        ci, h2 = p.onsite_other, p.onsite_h2
    else:
        e = EF[source] if ef is None else ef
        ci, h2 = p.imported_other + p.kwh * e / 1000, p.imported_h2
    return ci + (gwp * h2 if basis == 'climate' else 0)
