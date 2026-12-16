"""Build an OPGEE MCS directory for a set of trials, reusing a manuscript panel's merged_model.xml.

trials: DataFrame with one row per trial holding the year-0 trial_data columns of that panel.
Per-year trial_data follows the manuscript recipe: GOR declines 10%/yr, WOR = WGR * GOR / 1e6,
every other attribute is constant over the 30 years.
"""
import os, shutil, json
import pandas as pd, numpy as np
from lxml import etree
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import INPUTS, REPO, RUNS, CONFIGS
MCSIN = INPUTS / 'mcs'   # <config>/merged_model.xml, metadata.json, trial_data_Y0.csv (manuscript MCS panels)
NEW_ATTRS = {'electricity_source': 'onsite_waste_gas', 'drilling_fracturing_multiplier': '1'}
ATTR_SRC = REPO / 'opgee' / 'etc' / 'attributes-h2.xml'

def model_xml(config, out):
    analysis = CONFIGS[config]
    tree = etree.parse(str(MCSIN / config / 'merged_model.xml'))
    cur = etree.parse(str(ATTR_SRC)).getroot()
    fca = [e for e in tree.getroot().iter('ClassAttrs') if e.get('name') == 'Field'][0]
    for name in ['electricity_source', 'grid_electricity_EF', 'renewable_electricity_EF',
                 'diesel_generator_efficiency', 'drilling_fracturing_multiplier']:
        src = [e for e in cur.iter('AttrDef') if e.get('name') == name][0]
        for old in fca.findall(f"AttrDef[@name='{name}']"): fca.remove(old)
        fca.append(src.__copy__())
    opt = [e for e in cur.iter('Options') if e.get('name') == 'electricity_source'][0]
    for old in fca.findall("Options[@name='electricity_source']"): fca.remove(old)
    fca.insert(0, opt.__copy__())
    n = 0
    for fld in tree.getroot().iter('Field'):
        if not fld.get('name', '').startswith(analysis + '_Y'): continue
        for k, v in NEW_ATTRS.items():
            for old in fld.findall(f"A[@name='{k}']"): fld.remove(old)
            a = etree.Element('A', name=k); a.text = v; fld.insert(0, a)
        n += 1
    assert n == 30, n
    tree.write(f'{out}/merged_model.xml', pretty_print=True, xml_declaration=True, encoding='utf-8')

def yearly(trials0, y):
    t = trials0.copy()
    t['GOR'] = trials0.GOR * 0.9 ** y
    t['WOR'] = trials0.WOR * 0.9 ** y   # WOR = WGR*GOR/1e6 with constant WGR
    return t

def build(config, trials0, workdir):
    analysis = CONFIGS[config]
    out = f'{workdir}/mcs'
    if os.path.exists(workdir): shutil.rmtree(workdir)
    os.makedirs(out)
    meta = json.load(open(MCSIN / config / 'metadata.json'))
    meta['trials'] = len(trials0)
    json.dump(meta, open(f'{out}/metadata.json', 'w'), indent=2)
    cols = list(pd.read_csv(MCSIN / config / 'trial_data_Y0.csv', nrows=1).columns)
    t0 = trials0.reset_index(drop=True).copy(); t0['trial_num'] = range(len(t0))
    for y in range(30):
        os.makedirs(f'{out}/{analysis}_Y{y}')
        yearly(t0, y)[cols].to_csv(f'{out}/{analysis}_Y{y}/trial_data.csv', index=False)
    model_xml(config, out)
    return out
