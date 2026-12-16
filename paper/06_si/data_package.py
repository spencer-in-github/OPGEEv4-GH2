"""Supplementary data package for submission: Supplementary Data 2 and 3 and the Source Data files for the main and
Supplementary figures, built from the outputs of run_analysis.sh (Supplementary Data 1 is supplementary_data_1.py).
usage: python data_package.py  -> outputs/data_package/
"""
import os, sys, shutil
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import MC, POWER, OUT, FIG

P = OUT / 'data_package'; (P / 'csv').mkdir(parents=True, exist_ok=True)
CFG = {'H2_rich_high_P_withGWP': '(1) H2-rich, high pressure', 'H2_rich_low_P_withGWP': '(2) H2-rich, low pressure',
       'CH4_rich_high_P_withGWP': '(3) CH4-bearing, high pressure', 'CH4_rich_low_P_withGWP': '(4) CH4-bearing, low pressure',
       'acid_agr_withGWP': '(5) Acid-bearing, amine AGR', 'acid_dehyd_withGWP': '(6) Acid-bearing, dehydration-PSA'}
SRC = {'manuscript': 'random sampling', 'fill': 'Latin hypercube', 'compfill': 'composition fill'}
COLS = {  # column dictionary shared by every workbook
    'configuration': 'Surface configuration (1)-(6)', 'sample_set': 'Monte Carlo set: random sampling, Latin hypercube or composition fill',
    'trial': 'Trial number within its configuration and set', 'regime': 'Composition regime',
    'num_prod_wells': 'Production wells (count)', 'depth': 'Reservoir depth (ft)', 'gas_comp_H2': 'H2 in raw gas (mol%)',
    'gas_comp_C1': 'CH4 in raw gas (mol%)', 'gas_comp_CO2': 'CO2 in raw gas (mol%)', 'gas_comp_H2S': 'H2S in raw gas (mol%)',
    'gas_comp_N2': 'N2 in raw gas, balance (mol%)', 'WGR': 'Water-to-gas ratio (bbl/MMscf)', 'GOR': 'OPGEE gas-to-oil ratio in year 0 (scf/bbl at 0.1 bbl/d nominal oil); 30-year gas per field = GOR x 1,101 bbl',
    'WOR': 'OPGEE water-to-oil ratio in year 0 (bbl/bbl)', 'slip_rate': 'PSA H2 slip to tail gas (fraction)',
    'PsaPreCompressor.suction_pressure': 'PSA feed-compressor suction pressure (psia)', 'res_press': 'Reservoir pressure, low-pressure configurations (psia)',
    'onsite_generation_waste_gas_reinjection': 'H2-rich only: 1 = surplus tail gas reinjected, 0 = burned without energy recovery',
    'fate': 'Surplus tail-gas fate', 'CI': 'Climate-complete lifetime CI, onsite tail-gas power (kgCO2eq/kgH2)',
    'onsite': 'Climate-complete CI, onsite tail-gas power (kgCO2eq/kgH2)', 'renewable': 'Climate-complete CI, renewable power at 29.5 gCO2eq/kWh (kgCO2eq/kgH2)',
    'grid': 'Climate-complete CI, US grid at 365 gCO2eq/kWh (kgCO2eq/kgH2)', 'diesel': 'Climate-complete CI, onsite diesel generator at 956 gCO2eq/kWh (kgCO2eq/kgH2)',
    'onsite_reg': 'Regulatory CI (hydrogen leakage excluded), onsite tail-gas power (kgCO2eq/kgH2)', 'renewable_reg': 'Regulatory CI, renewable power (kgCO2eq/kgH2)',
    'grid_reg': 'Regulatory CI, US grid (kgCO2eq/kgH2)', 'diesel_reg': 'Regulatory CI, diesel generator (kgCO2eq/kgH2)',
    'ext_noelec': 'CI0: climate-complete CI with imported power at zero emission factor (kgCO2eq/kgH2)',
    'kWh_per_kg': 'E: imported electricity per kg H2 (kWh/kgH2)', 'h2_onsite': 'H2 emitted per kg H2 product, onsite power (kg/kg)',
    'h2_imported': 'H2 emitted per kg H2 product, imported power (kg/kg)',
    'breakeven_EF': 'Break-even emission factor: imported-power EF at which CI equals onsite tail-gas power (gCO2eq/kWh)',
    'tailgas_EF': 'Emission factor of onsite tail-gas power (gCO2/kWh)',
    'burnall_onsite': 'CH4-bearing: climate-complete CI burning all tail gas, onsite power (kgCO2eq/kgH2)',
    'GHG': '30-year GHG emissions (t CO2eq x days, sum of daily rates)', 'H2': '30-year H2 emitted (t x days)',
    'H2_prod': '30-year H2 product (t x days)', 'n_years': 'Simulated years solved (of 8)', 'solved': 'Solved in all simulated years',
}


def tidy(d):
    d = d.copy()
    if 'config' in d: d.insert(0, 'configuration', d.pop('config').map(CFG))
    if 'source' in d: d.insert(1, 'sample_set', d.pop('source').astype(str).map(SRC))
    return d


def book(path, title, sheets, notes):
    readme = [(title, '')] + [(k, v) for k, v in notes] + [('', ''), ('Sheet', 'Contents')] + [(n, desc) for n, desc, _ in sheets]
    used = sorted({c for _, _, d in sheets for c in d.columns if c in COLS})
    readme += [('', ''), ('Column', 'Definition')] + [(c, COLS[c]) for c in used]
    with pd.ExcelWriter(path, engine='openpyxl') as xw:
        pd.DataFrame(readme, columns=['Item', 'Description']).to_excel(xw, sheet_name='README', index=False)
        for n, _, d in sheets:
            d.to_excel(xw, sheet_name=n, index=False)
        for n, ws in xw.sheets.items():
            ws.freeze_panes = 'A2'
            for c in ws[1]: c.font = Font(bold=True); c.fill = PatternFill('solid', fgColor='DDE7F0'); c.alignment = Alignment(wrap_text=True, vertical='top')
            for col in ws.columns:
                L = max(len(str(c.value)) if c.value is not None else 0 for c in list(col)[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, L + 2), 100 if n == 'README' else 40)
        xw.sheets['README']['A2'].font = Font(bold=True, size=13)
    print(path.name, [(n, d.shape) for n, _, d in sheets])


lt = pd.read_csv(MC / 'lifetime_trials.csv'); lt = lt[lt.solved == True]
pw = pd.read_csv(POWER / 'per_trial_ci_by_power_source.csv')
r34 = pd.read_csv(OUT / 'power' / 'per_trial_r3r4.csv')
keys = ['config', 'source', 'trial']
inp = ['regime', 'num_prod_wells', 'depth', 'gas_comp_H2', 'gas_comp_C1', 'gas_comp_CO2', 'gas_comp_H2S', 'gas_comp_N2', 'WGR', 'GOR',
       'WOR', 'slip_rate', 'PsaPreCompressor.suction_pressure', 'res_press', 'onsite_generation_waste_gas_reinjection']
ci = ['onsite', 'renewable', 'grid', 'diesel', 'onsite_reg', 'renewable_reg', 'grid_reg', 'diesel_reg', 'ext_noelec', 'kWh_per_kg',
      'h2_onsite', 'h2_imported', 'breakeven_EF']
ch4 = pd.read_csv(OUT / 'ch4_coproduct' / 'ch4_coproduct_per_trial.csv')
ch4_cols = keys + ['H2_kg', 'CH4_sold_kg', 'CH4_per_H2', 'share_H2_energy', 'share_H2_mass', 'share_H2_economic_central'] + \
    [f'sales_{p}_central_{m}{s}' for p in ['renewable', 'grid', 'diesel'] for m in ['unalloc', 'economic_central', 'energy', 'mass'] for s in ['_noH2', '']] + \
    [f'reinj_all_{p}{s}' for p in ['renewable', 'grid', 'diesel'] for s in ['_noH2', '']]

# ---------- Supplementary Data 2: per-development results
sd2 = [
    ('Power_source_CI', 'Per development (N = 5,782: 5,186 base Monte Carlo + 596 composition fill): inputs and lifetime CI under each power source (Supplementary Note 4, Tables 2 and 6, Figs. 3-5)',
     tidy(pw[keys + inp + ci])),
    ('Tail_gas_fate', 'Per base development (N = 5,186): surplus tail-gas fate, tail-gas power emission factor, and CH4-bearing CI when all tail gas is burned',
     tidy(r34[keys + ['fate', 'tailgas_EF', 'burnall_onsite', 'burnall_renewable', 'burnall_grid', 'burnall_diesel', 'burnall_onsite_reg']])),
    ('CH4_coproduct', 'Per CH4-bearing random-sampling development (N = 997), central recovery energy: CH4 sold, allocation shares and CI. Columns sales_<power>_central_<rule> are climate-complete CI; _noH2 is regulatory; reinj_all_<power> is the reinjected design (Supplementary Note 6)',
     tidy(ch4[ch4_cols])),
]
book(P / 'Supplementary_Data_2.xlsx', 'Supplementary Data 2. Per-development results by power source, tail-gas fate and methane co-product',
     sd2, [('Units', 'CI in kgCO2eq per kg H2 (lifetime, 30 years); emission factors in gCO2eq/kWh'),
           ('Code', 'OPGEEv4-GH2 repository, paper/ (03_process_runs/analyze_power_runs.py, 04_main/r3r4_data.py, 07_ch4_coproduct/ch4_coproduct_allocate.py)')])

# ---------- Supplementary Data 3: summary tables behind the SI tables and notes
ms = OUT / 'mc_summary'; sur = OUT / 'surrogate'; si = OUT / 'si'; hl = OUT / 'h2_leakage'
sd3 = [
    ('CI_summary', 'Lifetime CI statistics by configuration, regime and all developments, onsite power (Results; Supplementary Data 1 S4)', pd.read_csv(ms / 'ci_summary_all_trials.csv')),
    ('CI_by_category', 'Mean CI by emission category and configuration', pd.read_csv(ms / 'breakdown_by_config_category.csv')),
    ('CI_by_process', 'Mean CI by process and emission category and configuration', pd.read_csv(ms / 'breakdown_by_config_process_category.csv')),
    ('Policy_shares', 'Share of developments (%) at or below each policy threshold, by group, power source and CI basis (Fig. 4; Supplementary Table 2)', pd.read_csv(OUT / 'power' / 'r4_pqualify.csv')),
    ('Regional_grid', 'Mean CI with grid power in each eGRID2023 subregion (Supplementary Table 6)', pd.read_csv(si / 'subregion_ci_rescaled_full.csv')),
    ('Regional_reference', 'Reference mean CIs for Supplementary Table 6', pd.read_csv(si / 'reference_values.csv')),
    ('Subregion_prospectivity', 'USGS prospectivity statistics by eGRID subregion (Supplementary Note 4)', pd.read_csv(si / 'subregion_prospectivity.csv')),
    ('Surrogate_validation', 'Surrogate accuracy on the held-out test set (N = 1,198, about 20%) by power source and CI basis (Supplementary Table 7)', pd.read_csv(sur / 'validation_by_power_source.csv')),
    ('Surrogate_by_regime', 'Surrogate accuracy by regime and power source', pd.read_csv(sur / 'validation_by_regime.csv')),
    ('Sobol_indices', 'First-order (S1) and total (ST) Sobol indices with 95% confidence intervals (Supplementary Fig. 4)', pd.read_csv(sur / 'sobol_indices.csv')),
    ('CH4_coproduct_summary', 'Methane co-product CI by power source, recovery energy and allocation rule (Supplementary Table 3)', pd.read_csv(OUT / 'ch4_coproduct' / 'ch4_coproduct_summary.csv')),
    ('H2_leak_onsite', 'Hydrogen leak-rate and GWP sensitivity by configuration, onsite power (Supplementary Table 8)', pd.read_csv(hl / 'note7_h2_leakage_summary_onsite.csv')),
    ('H2_leak_renewable', 'Hydrogen leak-rate and GWP sensitivity by configuration, renewable power (Supplementary Table 8)', pd.read_csv(hl / 'note7_h2_leakage_summary_renewable.csv')),
]
book(P / 'Supplementary_Data_3.xlsx', 'Supplementary Data 3. Summary tables behind the Results and Supplementary Tables', sd3,
     [('Units', 'CI in kgCO2eq/kgH2; shares in % unless the column says fraction'), ('Code', 'OPGEEv4-GH2 repository, paper/run_analysis.sh')])

# ---------- Source Data, main figures
src_main = [
    ('Fig2ab', 'Fig. 2a,b: climate-complete lifetime CI of every solved development, onsite tail-gas power', tidy(lt[keys + ['CI']])),
    ('Fig2c', 'Fig. 2c: mean CI by process group and emission pattern in each hydrogen-purity bin, with 5th-95th percentiles of total CI', tidy(pd.read_csv(OUT / 'fig2c_process_breakdown_by_h2_values.csv'))),
    ('Fig3', 'Fig. 3a,b: per-development CI under each power source; CI with any imported emission factor EF is ext_noelec + EF x kWh_per_kg / 1000', tidy(r34[keys + ['regime', 'fate'] + ci])),
    ('Fig4', 'Fig. 4: share of developments (%) at or below each policy threshold', pd.read_csv(OUT / 'power' / 'r4_pqualify.csv')),
    ('Fig5_maps', 'Fig. 5a-d: median regulatory CI per composition cell under each power source', pd.read_csv(FIG / 'fig5_composition_ci_map_cells.csv')),
]
book(P / 'Source_Data_main_figures.xlsx', 'Source Data for main-text Figs. 2-5', src_main, [('Units', 'CI in kgCO2eq/kgH2'), ('Fig. 1', 'Schematic; no data')])

# ---------- Source Data, Extended Data figures
bench = pd.DataFrame([('PEM electrolysis, wind', 1.83, 1.64, 2.09), ('PEM electrolysis, solar', 2.76, 2.60, 3.00),
                      ('SMR with CCS', 4.37, 2.90, 8.30), ('ATR with CCS', 5.50, 4.11, 9.21), ('SMR, unabated', 10.4, 8.98, 14.1)],
                     columns=['route', 'median', 'p5', 'p95'])
bench['source'] = 'Henriksen et al. 2024, Int. J. Hydrogen Energy 49, 1221-1234 (NETL), Table S-1; cradle-to-gate, IPCC AR6 GWP100'
src_ed = [
    ('ED1_cells', 'Extended Data Fig. 1: share of developments (fraction) with regulatory CI at or below each threshold per composition cell, by power source; n = developments per cell',
     pd.read_csv(FIG / 'fig5_composition_envelopes_cells.csv')),
    ('ED1_boundaries', 'Extended Data Fig. 1: impurity content (or band) at which 50% of developments qualify, by power source',
     pd.read_csv(FIG / 'fig5_composition_envelopes_boundaries.csv')),
    ('ED2_developments', 'Extended Data Fig. 2 (top): climate-complete lifetime CI of every solved base development, onsite tail-gas power', tidy(lt[keys + ['CI']])),
    ('ED2_summary', 'Extended Data Fig. 2 (top): summary statistics, pooled and by configuration', pd.read_csv(FIG / 'ed_fig2_routes_source.csv')),
    ('ED2_other_routes', 'Extended Data Fig. 2 (bottom): CI of other production routes (median and 5th-95th percentiles)', bench),
    ('ED3_narrowing', 'Extended Data Fig. 3: surrogate-predicted regulatory CI as inputs become known (median, P5-P95, % at or below 0.45 and 4.0)',
     pd.read_csv(FIG / 'ed_fig3_narrowing_narrowing.csv')),
]
book(P / 'Source_Data_Extended_Data.xlsx', 'Source Data for Extended Data Figs. 1-3', src_ed, [('Units', 'CI in kgCO2eq/kgH2')])
ED = P / 'extended_data'; ED.mkdir(exist_ok=True)
for src, dst in [('fig5_composition_envelopes', 'Extended_Data_Fig1'), ('ed_fig2_routes', 'Extended_Data_Fig2'), ('ed_fig3_narrowing', 'Extended_Data_Fig3')]:
    for ext in ('pdf', 'png'):
        if (FIG / f'{src}.{ext}').exists(): shutil.copy(FIG / f'{src}.{ext}', ED / f'{dst}.{ext}')

# ---------- Source Data, Supplementary figures
cw = pd.read_csv(OUT / 'ch4_coproduct' / 'ch4_coproduct_summary.csv')
src_si = [
    ('FigS1', 'Supplementary Fig. 1: eGRID subregion emission factors and USGS prospectivity statistics (the raster is in the code repository, data/external/map)', pd.read_csv(si / 'subregion_prospectivity.csv').merge(pd.read_csv(si / 'subregion_ci_rescaled_full.csv')[['sub', 'EF']], on='sub', how='left')),
    ('FigS2', 'Supplementary Fig. 2: subregion emission factors, prospectivity and CI with grid power', pd.read_csv(si / 'subregion_ci_rescaled_full.csv')),
    ('FigS3', 'Supplementary Fig. 3: full-model and surrogate CI on the held-out test set (N = 1,198)', tidy(pd.read_csv(sur / 'test_predictions.csv'))),
    ('FigS4', 'Supplementary Fig. 4: Sobol indices', pd.read_csv(sur / 'sobol_indices.csv')),
    ('FigS5', 'Supplementary Fig. 5: mean imported electricity and allocation shares, central recovery energy', cw[cw.upgrade_energy.isin(['central', '-'])]),
    ('FigS6', 'Supplementary Fig. 6: per-development CI by power source and allocation rule', tidy(ch4[ch4_cols])),
    ('FigS7_leak_onsite', 'Supplementary Fig. 7a,e: CI and share at or below 0.45 against site-wide H2 leak rate (use gwp = 11.6), onsite power', pd.read_csv(hl / 'note7_h2_leakage_sweep_onsite.csv')),
    ('FigS7_leak_renewable', 'Supplementary Fig. 7c,g: as above, renewable power', pd.read_csv(hl / 'note7_h2_leakage_sweep_renewable.csv')),
    ('FigS7_gwp_onsite', 'Supplementary Fig. 7b,f: CI and share at or below 0.45 against hydrogen GWP at modelled leak rates, onsite power', pd.read_csv(hl / 'note7_gwp_sweep_onsite.csv')),
    ('FigS7_gwp_renewable', 'Supplementary Fig. 7d,h: as above, renewable power', pd.read_csv(hl / 'note7_gwp_sweep_renewable.csv')),
    ('FigS8', 'Supplementary Fig. 8: embodied emissions per development (well steel, cement and mud, surface equipment, transport), onsite power (Supplementary Note 8)',
     tidy(pd.read_csv(OUT / 'embodied' / 'embodied_per_trial.csv'))),
    ('FigS8_summary', 'Supplementary Fig. 8: embodied-emission summary by configuration', pd.read_csv(OUT / 'embodied' / 'embodied_summary.csv')),
]
book(P / 'Source_Data_SI_figures.xlsx', 'Source Data for Supplementary Figs. 1-8', src_si, [('Units', 'CI in kgCO2eq/kgH2; EF in gCO2eq/kWh')])

# ---------- machine-readable copies of the intermediate data
for f in [MC / 'lifetime_trials.csv', MC / 'lifetime_ci_by_process_category.csv', MC / 'lifetime_energy_by_process.csv',
          POWER / 'per_trial_ci_by_power_source.csv', OUT / 'power' / 'per_trial_r3r4.csv', OUT / 'ch4_coproduct' / 'ch4_coproduct_per_trial.csv']:
    shutil.copy(f, P / 'csv' / f.name)
for f in MC.glob('trial_*.csv.gz'): shutil.copy(f, P / 'csv' / f.name)
if (OUT / 'Supplementary_Data_1.xlsx').exists(): shutil.copy(OUT / 'Supplementary_Data_1.xlsx', P / 'Supplementary_Data_1.xlsx')
