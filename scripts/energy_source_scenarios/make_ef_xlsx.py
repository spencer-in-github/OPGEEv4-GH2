from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.comments import Comment
F='Arial'
wb=Workbook()
H=Font(name=F,bold=True,color='FFFFFF'); HF=PatternFill('solid',fgColor='1F3A5F')
B=Font(name=F,size=10); BLUE=Font(name=F,size=10,color='0000FF'); LINK=Font(name=F,size=10,color='0563C1',underline='single')
BOLD=Font(name=F,size=10,bold=True); YEL=PatternFill('solid',fgColor='FFF2CC')
thin=Side(style='thin',color='BFBFBF')
def header(ws,row,cols):
    for j,c in enumerate(cols,1):
        x=ws.cell(row,j,c); x.font=H; x.fill=HF; x.alignment=Alignment(wrap_text=True,vertical='center')
def fmt(ws,widths):
    for k,w in widths.items(): ws.column_dimensions[k].width=w
    for r in ws.iter_rows():
        for c in r:
            if c.font.name!=F: c.font=Font(name=F,size=10,bold=c.font.bold,color=c.font.color,underline=c.font.underline)
            c.alignment=Alignment(wrap_text=True,vertical='top')

# ---------------- Inputs (raw values as published)
ws=wb.active; ws.title='Source values'
ws['A1']='Raw values as published (blue = hardcoded input copied from the source; edit here and every derived factor updates)'; ws['A1'].font=BOLD
header(ws,3,['ID','Quantity','Value','Unit','Basis / notes','Reference ID','Link'])
rows=[
 ('G1','eGRID2023 U.S. total output emission rate, CO2e',770.9,'lb CO2e/MWh','Generation-based, combustion only (no upstream fuel cycle). 2023 data, released 2025 (rev2).','R1','https://www.epa.gov/system/files/documents/2025-06/summary_tables_rev2.pdf'),
 ('G2','eGRID2023 U.S. grid gross loss rate',0.042,'fraction','Transmission and distribution losses; converts generation-based to delivered (consumption-based) rate.','R1','https://www.epa.gov/system/files/documents/2025-06/summary_tables_rev2.pdf'),
 ('G3','eGRID2022 U.S. total output emission rate, CO2e',827.5,'lb CO2e/MWh','Previous edition, combustion only. Shown for comparison.','R2','https://www.epa.gov/system/files/documents/2024-01/egrid2022_summary_tables.pdf'),
 ('G4','OPGEE/GREET imported-electricity upstream CI',160844.2661,'g CO2e/mmBtu electricity','OPGEEv4 table upstream-CI.csv (GREET1_2016 U.S. mix, life cycle incl. upstream). Used as a high grid case.','R3','https://github.com/spencer-in-github/OPGEEv4-GH2/blob/main/opgee/tables/upstream-CI.csv'),
 ('W1','Onshore wind, life-cycle median',11,'g CO2e/kWh','IPCC AR5 WGIII Annex III, Table A.III.2 (harmonized literature median).','R4','https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf'),
 ('W2','Offshore wind, life-cycle median',12,'g CO2e/kWh','IPCC AR5 WGIII Annex III, Table A.III.2.','R4','https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf'),
 ('S1','Solar PV utility-scale, life-cycle median',48,'g CO2e/kWh','IPCC AR5 WGIII Annex III, Table A.III.2.','R4','https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf'),
 ('S2','Solar PV rooftop, life-cycle median',41,'g CO2e/kWh','IPCC AR5 WGIII Annex III, Table A.III.2.','R4','https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf'),
 ('S3','Solar PV poly-Si (ground-mounted), life-cycle',37,'g CO2e/kWh','UNECE (2021) regional LCA, newer and lower than AR5 for PV.','R5','https://unece.org/sites/default/files/2021-11/LCA_final.pdf'),
 ('W3','Onshore wind, life-cycle',12,'g CO2e/kWh','UNECE (2021).','R5','https://unece.org/sites/default/files/2021-11/LCA_final.pdf'),
 ('D1','Diesel (distillate No. 2) combustion CO2 factor',73.96,'kg CO2/mmBtu (HHV)','EPA 2025 GHG Emission Factors Hub, Table 1 Stationary Combustion. Cross-check for the OPGEE LHV value.','R6','https://www.epa.gov/system/files/documents/2025-01/ghg-emission-factors-hub-2025.pdf'),
 ('D2','Diesel combustion CH4 factor',3.0,'g CH4/mmBtu (HHV)','EPA 2025 Emission Factors Hub, Table 1.','R6','https://www.epa.gov/system/files/documents/2025-01/ghg-emission-factors-hub-2025.pdf'),
 ('D3','Diesel combustion N2O factor',0.60,'g N2O/mmBtu (HHV)','EPA 2025 Emission Factors Hub, Table 1.','R6','https://www.epa.gov/system/files/documents/2025-01/ghg-emission-factors-hub-2025.pdf'),
 ('D4','Diesel combustion EF used in model (OnsiteElectricityGeneration, diesel)',78491,'g CO2e/mmBtu (LHV)','OPGEEv4 table process-specific-EF.csv (GREET-derived, LHV basis).','R3','https://github.com/spencer-in-github/OPGEEv4-GH2/blob/main/opgee/tables/process-specific-EF.csv'),
 ('D5','Diesel upstream (well-to-tank) EF used in model',19559.27325,'g CO2e/mmBtu (LHV)','OPGEEv4 table upstream-CI.csv (GREET1_2016).','R3','https://github.com/spencer-in-github/OPGEEv4-GH2/blob/main/opgee/tables/upstream-CI.csv'),
 ('D6','Diesel genset fuel-to-electricity efficiency',0.35,'fraction (LHV)','Model assumption. Consistent with OPGEE diesel-engine brake efficiency curve (33-40% for 100-2,000 hp, opgee/processes/shared.py get_efficiency) times ~95% alternator efficiency.','R3','https://github.com/spencer-in-github/OPGEEv4-GH2/blob/main/opgee/processes/shared.py'),
 ('D7','Diesel HHV/LHV ratio',1.065,'ratio','Approximate HHV/LHV for diesel, used only for the EPA cross-check. Assumption; GREET fuel specs give ~1.06-1.07.','R7','https://greet.anl.gov/'),
 ('O1','Onsite tail-gas generator efficiency (base case)',0.40,'fraction','Existing OPGEE-GH2 model assumption (OnsiteElectricityGeneration.efficiency, hardcoded TODO). Needs a source.','R3','https://github.com/spencer-in-github/OPGEEv4-GH2/blob/main/opgee/processes/onsite_electricity_generation.py'),
 ('C1','lb to g',453.59237,'g/lb','Exact.','',''),
 ('C2','mmBtu to kWh',293.07107,'kWh/mmBtu','Exact (1 mmBtu = 1.05506 GJ).','',''),
]
for i,r in enumerate(rows,4):
    for j,v in enumerate(r,1):
        c=ws.cell(i,j,v)
        if j==3: c.font=BLUE
        if j==7 and v: c.hyperlink=v; c.font=LINK
for i,r in enumerate(rows,4):
    if r[0] in ('D6','D7','O1'): ws.cell(i,3).fill=YEL
ws.cell(len(rows)+5,1,'Yellow = model assumption rather than a published value; replace with a cited value if you have one.').font=Font(name=F,size=9,italic=True)
fmt(ws,{'A':6,'B':42,'C':12,'D':22,'E':60,'F':10,'G':55})
ref={r[0]:f"'Source values'!$C${i}" for i,r in enumerate(rows,4)}

# ---------------- Scenario emission factors (formulas)
ws2=wb.create_sheet('Scenario EFs')
ws2['A1']='Electricity emission factors used in the energy-source scenarios (all g CO2e per kWh delivered; formulas reference Source values)'; ws2['A1'].font=BOLD
header(ws2,3,['Scenario','Role','EF (g CO2e/kWh)','Formula logic','Scope','Reference IDs','Model attribute'])
L=ref
S=[
 ('US average grid (central)','Central case',f"={L['G1']}*{L['C1']}/1000/(1-{L['G2']})",'eGRID2023 CO2e rate, lb/MWh to g/kWh, divided by (1 - grid loss) to get a delivered rate','Combustion at power plants plus T&D losses; excludes upstream fuel supply','R1','grid_electricity_EF'),
 ('US average grid (eGRID2022)','Comparison',f"={L['G3']}*{L['C1']}/1000/(1-{L['G2']})",'eGRID2022 CO2e, with the same loss adjustment','Combustion + T&D losses','R2, R1',''),
 ('US average grid, life cycle (OPGEE/GREET1_2016)','High case',f"={L['G4']}/{L['C2']}",'g/mmBtu to g/kWh','Life cycle incl. upstream; older grid mix','R3',''),
 ('Renewable (wind/solar mix, central)','Central case',f"=AVERAGE({L['W1']},{L['S1']})",'Midpoint of onshore wind and utility PV medians','Life cycle (manufacturing, construction, O&M, end of life)','R4','renewable_electricity_EF'),
 ('Renewable, low (onshore wind)','Range',f"={L['W1']}",'','Life cycle','R4',''),
 ('Renewable, high (utility PV)','Range',f"={L['S1']}",'','Life cycle','R4',''),
 ('Diesel generator','Central case',f"=({L['D4']}+{L['D5']})/{L['D6']}/{L['C2']}",'(combustion + upstream EF per mmBtu fuel) / genset efficiency / kWh per mmBtu','Combustion + well-to-tank diesel supply','R3','diesel_generator_efficiency'),
 ('Diesel generator, EPA cross-check','Check',f"=({L['D1']}*1000+{L['D2']}*28+{L['D3']}*265)*{L['D7']}/{L['D6']}/{L['C2']}",'EPA HHV factors (GWP AR5: CH4 28, N2O 265) converted to LHV, combustion only','Combustion only','R6, R7',''),
 ('Onsite tail-gas generation (base)','Base case','n/a','Computed inside the model from the burned tail-gas composition (CO2 from combusted CH4, H2 burns to water)','Direct combustion','R3',''),
]
for i,r in enumerate(S,4):
    for j,v in enumerate(r,1):
        c=ws2.cell(i,j,v)
        if j==3 and isinstance(v,str) and v.startswith('='): c.number_format='0'
fmt(ws2,{'A':42,'B':14,'C':16,'D':60,'E':42,'F':12,'G':26})
ws2.cell(len(S)+5,1,'Note: CI is exactly linear in the electricity EF for the external-supply cases, so the manuscript figure of CI vs EF lets readers apply any grid factor.').font=Font(name=F,size=9,italic=True)
ws2.cell(len(S)+6,1,'The grid scenario runs were executed at 410 g/kWh; results at any other EF are rescaled exactly from the recorded electricity demand (kWh/kg H2).').font=Font(name=F,size=9,italic=True)

# ---------------- References
ws3=wb.create_sheet('References')
header(ws3,1,['ID','Citation','Link'])
R=[
 ('R1','U.S. Environmental Protection Agency (2025). Emissions & Generation Resource Integrated Database (eGRID2023), Summary Tables (rev. 2). Washington, DC.','https://www.epa.gov/system/files/documents/2025-06/summary_tables_rev2.pdf'),
 ('R2','U.S. Environmental Protection Agency (2024). Emissions & Generation Resource Integrated Database (eGRID2022), Summary Tables. Washington, DC.','https://www.epa.gov/system/files/documents/2024-01/egrid2022_summary_tables.pdf'),
 ('R3','OPGEEv4-GH2 model tables and source (adapted from OPGEE v4, Stanford University; upstream and process emission factors derived from Argonne GREET1_2016).','https://github.com/spencer-in-github/OPGEEv4-GH2'),
 ('R4','Schlömer, S. et al. (2014). Annex III: Technology-specific cost and performance parameters. In: Climate Change 2014: Mitigation of Climate Change. Contribution of Working Group III to the Fifth Assessment Report of the IPCC. Cambridge University Press. Table A.III.2.','https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf'),
 ('R5','United Nations Economic Commission for Europe (2021). Life Cycle Assessment of Electricity Generation Options. Geneva: UNECE.','https://unece.org/sites/default/files/2021-11/LCA_final.pdf'),
 ('R6','U.S. Environmental Protection Agency (2025). GHG Emission Factors Hub (January 2025), Table 1: Stationary Combustion.','https://www.epa.gov/system/files/documents/2025-01/ghg-emission-factors-hub-2025.pdf'),
 ('R7','Argonne National Laboratory. GREET model (fuel specifications: heating values). Approximate HHV/LHV ratio; confirm against the GREET version cited in the paper.','https://greet.anl.gov/'),
]
for i,r in enumerate(R,2):
    for j,v in enumerate(r,1):
        c=ws3.cell(i,j,v)
        if j==3: c.hyperlink=v; c.font=LINK
fmt(ws3,{'A':6,'B':110,'C':70})
for w in wb.worksheets: w.freeze_panes='A4' if w.title!='References' else 'A2'
# ---------------- Comparison with what OPGEE already contains
ws4=wb.create_sheet('OPGEE comparison')
ws4['A1']='How the factors in this study compare with the defaults already in OPGEE (comparison only; the study values are not replaced by OPGEE ones)'; ws4['A1'].font=BOLD
header(ws4,3,['Parameter','OPGEE default','Unit','Where it lives in OPGEE','OPGEE equivalent (g CO2e/kWh or fraction)','This study','Study / OPGEE','What differs and why'])
GH='https://github.com/spencer-in-github/OPGEEv4-GH2/blob/main/opgee/'
GREEN=Font(name=F,size=10,color='008000')
C=[
 ('Grid electricity EF',160844.2661,'g CO2e/mmBtu electricity','tables/upstream-CI.csv, row Electricity (GREET1_2016 U.S. mix)',f'=B4/{L["C2"]}',"='Scenario EFs'!C4",'=F4/E4','OPGEE uses a life-cycle factor (power-plant combustion plus upstream fuel supply) for a ~2014 U.S. mix. eGRID2023 is combustion only and reflects the coal-to-gas/renewables shift since then. The OPGEE value is kept as the study high case (548.8).',GH+'tables/upstream-CI.csv'),
 ('Renewable electricity EF','none','','No renewable or low-carbon electricity option exists in OPGEE; imported electricity always takes the GREET grid factor.','n/a',"='Scenario EFs'!C7",'n/a','New option added in this study (electricity_source = renewable).',GH+'tables/upstream-CI.csv'),
 ('Diesel combustion EF (process-specific)',78491,'g CO2e/mmBtu (LHV)','tables/process-specific-EF.csv, column Diesel (Drilling and most compressor rows)',f'=B6',f'={L["D4"]}','=F6/E6','Identical: the study uses this OPGEE value directly.',GH+'tables/process-specific-EF.csv'),
 ('Diesel combustion EF, stationary reciprocating engine','=77148.69115+4.221*30+0.6*265','g CO2e/mmBtu (LHV)','tables/stationary-application-EF.csv (CO2 77,149; CH4 4.221; N2O 0.6 g/mmBtu), weighted with OPGEE AR5 GWPs (CH4 30, N2O 265, tables/GWP.csv)',f'=B7',f'={L["D4"]}','=F7/E7','OPGEE also carries an engine-specific diesel factor about 1.4% lower; the study uses the process-specific one, which OPGEE applies to diesel burned in drilling.',GH+'tables/stationary-application-EF.csv'),
 ('Diesel upstream (well-to-tank) EF',19559.27325,'g CO2e/mmBtu (LHV)','tables/upstream-CI.csv, row Diesel',f'=B8',f'={L["D5"]}','=F8/E8','Identical: the study uses this OPGEE value directly.',GH+'tables/upstream-CI.csv'),
 ('Diesel engine brake efficiency at 500 hp','=2544.43/(0.0004*500^2-1.6298*500+7955.8)','fraction (LHV)','processes/shared.py get_efficiency("Diesel_engine"): BSFC = 0.0004 hp^2 - 1.6298 hp + 7955.8 btu/hp-hr',f'=B9',f'={L["D6"]}','=F9/E9','OPGEE curve gives shaft (brake) efficiency. A genset loses another ~5% in the alternator, so 35% delivered electricity sits at the OPGEE curve for engines of roughly 1,000 hp and above.',GH+'processes/shared.py'),
 ('Diesel engine brake efficiency at 1,000 hp','=2544.43/(0.0004*1000^2-1.6298*1000+7955.8)','fraction (LHV)','same curve',f'=B10',f'={L["D6"]}','=F10/E10','',GH+'processes/shared.py'),
 ('Diesel engine brake efficiency at 3,000 hp (curve cap)','=2544.43/(0.0004*3000^2-1.6298*3000+7955.8)','fraction (LHV)','same curve; OPGEE caps diesel engines at 3,000 hp',f'=B11',f'={L["D6"]}','=F11/E11','',GH+'processes/shared.py'),
 ('Diesel generator EF built only from OPGEE defaults',f'=(B6+B8)/(B10*0.95)/{L["C2"]}','g CO2e/kWh','process-specific EF + upstream EF, 1,000 hp brake efficiency x 0.95 alternator (alternator factor is an assumption)',f'=B12',"='Scenario EFs'!C10",'=F12/E12','The study diesel factor is within 3% of what the OPGEE defaults give for a ~1,000 hp genset.',GH+'processes/shared.py'),
 ('Onsite gas-fired generation efficiency, gas turbines A to D',0.227,'fraction','tables/gas-turbine-specs.csv: turbine efficiency 22.7% (A), 26.2% (B), 31.0% (C), 35.8% (D)','=B13',f'={L["O1"]}','=F13/E13','The OPGEE-GH2 tail-gas generator uses a hardcoded 40%, above every OPGEE turbine (max 35.8%). A lower efficiency would mean more product H2 or imported NG burned in the base case, so the base case is optimistic relative to OPGEE turbine data.',GH+'tables/gas-turbine-specs.csv'),
 ('Onsite gas-fired generation efficiency, best OPGEE turbine (D)',0.358,'fraction','tables/gas-turbine-specs.csv, turbine D','=B14',f'={L["O1"]}','=F14/E14','',GH+'tables/gas-turbine-specs.csv'),
 ('Cogeneration turbine efficiency (heavy-oil upgrading)',0.309562081,'fraction','tables/heavy-oil-upgrading.csv, Cogen turbine efficiency','=B15',f'={L["O1"]}','=F15/E15','',GH+'tables/heavy-oil-upgrading.csv'),
]
for i,r in enumerate(C,4):
    vals=r[:8]
    for j,v in enumerate(vals,1):
        c=ws4.cell(i,j,v)
        if j==2 and not (isinstance(v,str) and v.startswith('=')) and v!='none': c.font=BLUE
        if j==6 and isinstance(v,str) and v.startswith("='"): c.font=GREEN
    ws4.cell(i,4).hyperlink=r[8]; ws4.cell(i,4).font=LINK
    unit=r[2]
    pct = unit.startswith('fraction')
    for col in (2,5,6):
        x=ws4.cell(i,col)
        if isinstance(x.value,(int,float)) or (isinstance(x.value,str) and x.value.startswith('=')):
            x.number_format='0.0%' if pct else '#,##0.0'
    ws4.cell(i,7).number_format='0.00x'
ws4.cell(len(C)+5,1,'Blue = value copied from the OPGEE table or code; green = linked from the other sheets of this workbook; black = formula. Column E converts the OPGEE default to the same basis as the study value.').font=Font(name=F,size=9,italic=True)
ws4.cell(len(C)+6,1,'Links point to the files on the main branch of spencer-in-github/OPGEEv4-GH2, which carries the OPGEE v4 tables unchanged.').font=Font(name=F,size=9,italic=True)
fmt(ws4,{'A':40,'B':14,'C':20,'D':52,'E':18,'F':14,'G':12,'H':70})
ws4.freeze_panes='B4'

wb.save('/mnt/project-files/energy_source/energy_source_emission_factors.xlsx')
