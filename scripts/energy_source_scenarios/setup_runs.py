"""Create one MCS directory per (configuration, electricity source), reusing the manuscript trials."""
import os, shutil, sys, re
from lxml import etree
from load import CONFIGS
SRC='/home/claude/mcsin'; DST='/home/claude/work'
NEW_ATTRS=['electricity_source','grid_electricity_EF','renewable_electricity_EF','diesel_generator_efficiency','drilling_fracturing_multiplier']
SCENARIOS=['onsite_waste_gas','grid','renewable','diesel_generator']
def setup(config, scenario, extra=None):
    analysis=CONFIGS[config]
    out=f'{DST}/{config}/{scenario}/mcs'
    if os.path.exists(out): return out
    src=f'{SRC}/{config}/mcs'
    os.makedirs(out)
    for f in ['metadata.json']: shutil.copy(f'{src}/{f}', out)
    for d in os.listdir(src):
        if d.startswith(analysis+'_Y'):
            os.makedirs(f'{out}/{d}'); shutil.copy(f'{src}/{d}/trial_data.csv', f'{out}/{d}/')
    tree=etree.parse(f'{src}/merged_model.xml')
    # merged_model.xml embeds the attribute metadata it was generated with; add the new definitions
    cur=etree.parse('/home/claude/OPGEEv4-GH2/opgee/etc/attributes-h2.xml').getroot()
    root=tree.getroot()
    fca=[e for e in root.iter('ClassAttrs') if e.get('name')=='Field'][0]
    for name in NEW_ATTRS:
        src_def=[e for e in cur.iter('AttrDef') if e.get('name')==name][0]
        for old in fca.findall(f"AttrDef[@name='{name}']"): fca.remove(old)
        fca.append(src_def.__copy__())
    opt=[e for e in cur.iter('Options') if e.get('name')=='electricity_source'][0]
    for old in fca.findall("Options[@name='electricity_source']"): fca.remove(old)
    fca.insert(0, opt.__copy__())
    attrs={'electricity_source':scenario,'drilling_fracturing_multiplier':'1'}
    if extra: attrs.update(extra)
    n=0
    for fld in tree.getroot().iter('Field'):
        if not fld.get('name','').startswith(analysis+'_Y'): continue
        for k,v in attrs.items():
            for old in fld.findall(f"A[@name='{k}']"): fld.remove(old)
            a=etree.Element('A', name=k); a.text=str(v); fld.insert(0,a)
        n+=1
    assert n==30, n
    tree.write(f'{out}/merged_model.xml', pretty_print=True, xml_declaration=True, encoding='utf-8')
    return out
if __name__=='__main__':
    for c in CONFIGS:
        for s in SCENARIOS: print(setup(c,s))
