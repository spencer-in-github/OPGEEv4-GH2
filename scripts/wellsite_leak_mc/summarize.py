"""Summary tables for the wellsite-leak rerun. usage: summarize.py OUTDIR (holding process_level.py outputs)."""
import sys
import numpy as np, pandas as pd
O = sys.argv[1]
OLD = '/mnt/project-files/Natural Hydrogen/scenarios/corrected_mc/fig3_trials_corrected.csv'
TH = [0.45, 1.0, 1.5, 2.5, 4.0]
GROUP = {'H2_rich_high_P_withGWP': 'H2-rich', 'H2_rich_low_P_withGWP': 'H2-rich',
         'CH4_rich_high_P_withGWP': 'CH4-bearing', 'CH4_rich_low_P_withGWP': 'CH4-bearing',
         'acid_dehyd_withGWP': 'Acid, dehydration + PSA', 'acid_agr_withGWP': 'Acid, amine AGR'}
NUM = {'H2_rich_high_P_withGWP': 1, 'H2_rich_low_P_withGWP': 2, 'CH4_rich_high_P_withGWP': 3,
       'CH4_rich_low_P_withGWP': 4, 'acid_dehyd_withGWP': 5, 'acid_agr_withGWP': 6}
K = ['config', 'source', 'trial']


def stats(ci):
    r = dict(N=len(ci), mean=ci.mean(), p5=ci.quantile(.05), median=ci.median(), p95=ci.quantile(.95))
    r.update({f'P(CI<={t})': (ci <= t).mean() for t in TH})
    return pd.Series(r)


def by_sets(d, col):
    """Stats per configuration, per group, and for all systems."""
    out = []
    for c, s in d.groupby('config'): out.append(stats(s[col]).rename(f'{NUM[c]} {c}'))
    for g, s in d.groupby('group'): out.append(stats(s[col]).rename(g))
    out.append(stats(d[col]).rename('All systems'))
    return pd.DataFrame(out)


lt = pd.read_csv(f'{O}/lifetime_trials.csv'); lt['group'] = lt.config.map(GROUP)
ok = lt[lt.solved]
for name, d in [('all_trials', ok), ('manuscript_trials', ok[ok.source == 'manuscript'])]:
    by_sets(d, 'CI').round(4).to_csv(f'{O}/ci_summary_{name}.csv', index_label='set')

# before/after: corrected_mc (GWP 11.6) vs this rerun, same trials solved in both
old = pd.read_csv(OLD)[K + ['CI']].rename(columns={'CI': 'CI_before'})
m = ok.merge(old, on=K).dropna(subset=['CI_before'])
cmp = pd.DataFrame({'before': m.groupby('config').CI_before.mean(), 'after': m.groupby('config').CI.mean(),
                    'N': m.groupby('config').size()})
cmp.loc['All systems'] = [m.CI_before.mean(), m.CI.mean(), len(m)]
cmp['change'] = cmp.after - cmp.before
cmp.round(4).to_csv(f'{O}/ci_change_vs_corrected_mc.csv', index_label='config')

# process x category breakdown: mean over solved trials (zeros included) by config and by group
pc = pd.read_csv(f'{O}/lifetime_ci_by_process_category.csv').merge(ok[K + ['group']], on=K)
n_cfg = ok.groupby('config').size(); n_grp = ok.groupby('group').size()
bc = pc.groupby(['config', 'process', 'category']).CI.sum().div(n_cfg, level='config', axis=0).rename('mean_CI').reset_index()
bg = pc.groupby(['group', 'process', 'category']).CI.sum().div(n_grp, level='group', axis=0).rename('mean_CI').reset_index()
bc.round(5).to_csv(f'{O}/breakdown_by_config_process_category.csv', index=False)
bg.round(5).to_csv(f'{O}/breakdown_by_group_process_category.csv', index=False)
cat = pc.groupby(['config', 'category']).CI.sum().div(n_cfg, level='config', axis=0).unstack().fillna(0)
cat['total'] = cat.sum(1); cat.round(4).to_csv(f'{O}/breakdown_by_config_category.csv')

# energy shares: mean of per-trial shares, and mean lifetime energy (mmbtu) by process
en = pd.read_csv(f'{O}/lifetime_energy_by_process.csv').merge(ok[K + ['group']], on=K)
es = en.groupby(['config', 'process']).agg(energy_mmbtu=('energy_mmbtu', 'sum'), share=('share', 'sum'))
es = es.div(n_cfg, level='config', axis=0).reset_index()
es.round(5).to_csv(f'{O}/energy_share_by_config_process.csv', index=False)
eg = en.groupby(['group', 'process']).share.sum().div(n_grp, level='group', axis=0).rename('share').reset_index()
eg.round(5).to_csv(f'{O}/energy_share_by_group_process.csv', index=False)

print(by_sets(ok, 'CI').round(3).to_string())
print(cmp.round(3).to_string())
print(cat.round(3).to_string())
