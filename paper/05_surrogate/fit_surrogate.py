"""Fit the R5 CI surrogate on corrected-model Monte Carlo trials and validate it.
usage: python fit_surrogate.py [PER_TRIAL_CSV OUTDIR] (defaults: data/power/per_trial_ci_by_power_source.csv, outputs/surrogate)"""
import sys, os, json
import numpy as np, pandas as pd, joblib
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import KFold
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from features import features, targets, combine, TARGETS, FLOOR, EF
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import POWER, OUT as OUTDIR, FIG
SUR = OUTDIR / 'surrogate'

ARG = sys.argv[1:] or [str(POWER / 'per_trial_ci_by_power_source.csv'), str(SUR)]
d = pd.read_csv(ARG[0]); O = ARG[1]; os.makedirs(O, exist_ok=True)
d = d.dropna(subset=['onsite', 'ext_noelec', 'kWh_per_kg']).reset_index(drop=True)
X = features(d); Yt = targets(d)
assert (Yt.onsite_other > 0).all() and (Yt.imported_other > 0).all(), Yt.min()
L = np.log10(Yt.clip(lower=FLOOR))
PAR = dict(max_iter=800, learning_rate=0.08, max_leaf_nodes=31, min_samples_leaf=10, l2_regularization=1.0,
           early_stopping=True, validation_fraction=0.1, n_iter_no_change=50, random_state=0)


def fit(Xtr, Ltr):
    return {k: HistGradientBoostingRegressor(**PAR).fit(Xtr, Ltr[k]) for k in TARGETS}


def predict(models, Xp):
    return pd.DataFrame({k: 10 ** m.predict(Xp) for k, m in models.items()}, index=Xp.index)


rng = np.random.default_rng(0); test = rng.random(len(d)) < 0.2
models = fit(X[~test], L[~test]); P = predict(models, X[test])
TH = [0.45, 0.6, 2.0, 2.4, 3.38, 4.0]
rows, preds = [], []
for basis in ['regulatory', 'climate']:
    for s in ['onsite', 'renewable', 'grid', 'diesel']:
        true = combine(Yt[test], s, basis=basis); pr = combine(P, s, basis=basis)
        lt, lp = np.log10(true), np.log10(pr); err = pr / true - 1
        r = dict(basis=basis, power=s, n=int(test.sum()), r2_log=1 - ((lt - lp) ** 2).sum() / ((lt - lt.mean()) ** 2).sum(),
                 median_abs_err=err.abs().median(), within_25pct=(err.abs() <= .25).mean())
        r.update({f'agree_{t}': ((true <= t) == (pr <= t)).mean() for t in TH})
        rows.append(r)
        preds.append(pd.DataFrame(dict(config=d.config[test], source=d.source[test], trial=d.trial[test], basis=basis,
                                       power=s, opgee=true, surrogate=pr)))
V = pd.DataFrame(rows)
# per-regime agreement (regulatory)
reg_rows = []
for g, idx in d[test].groupby('regime').groups.items():
    for s in ['onsite', 'renewable', 'grid', 'diesel']:
        true = combine(Yt.loc[idx], s); pr = combine(P.loc[idx], s); err = pr / true - 1
        reg_rows.append(dict(regime=g, power=s, n=len(idx), median_abs_err=err.abs().median(),
                             agree_0_45=((true <= .45) == (pr <= .45)).mean(), agree_4_0=((true <= 4) == (pr <= 4)).mean()))
VR = pd.DataFrame(reg_rows)
# 5-fold CV on onsite regulatory log CI
cv = []
for tr, te in KFold(5, shuffle=True, random_state=1).split(X):
    m = fit(X.iloc[tr], L.iloc[tr]); p = predict(m, X.iloc[te])
    t = np.log10(combine(Yt.iloc[te], 'onsite')); q = np.log10(combine(p, 'onsite'))
    cv.append(1 - ((t - q) ** 2).sum() / ((t - t.mean()) ** 2).sum())
final = fit(X, L)
joblib.dump(dict(models=final, features=list(X.columns), ranges=X.describe().T[['min', 'max']].to_dict('index'),
                 note='corrected OPGEEv4-GH2 (jt3siv), manuscript MCS ranges, regulatory parts at H2 GWP-independent split'),
            f'{O}/ci_surrogate_gbm.joblib')
V.to_csv(f'{O}/validation_by_power_source.csv', index=False); VR.to_csv(f'{O}/validation_by_regime.csv', index=False)
pd.concat(preds).to_csv(f'{O}/test_predictions.csv', index=False)
json.dump(dict(n_train=int((~test).sum()), n_test=int(test.sum()), cv5_r2_log_onsite_regulatory=cv), open(f'{O}/validation_summary.json', 'w'), indent=2)
pd.set_option('display.width', 250); print(V.round(3).to_string()); print(VR.round(3).to_string()); print('CV', np.round(cv, 4))
