"""Supplementary Note 7: hydrogen leak-rate and GWP sensitivity, rescaled from the
Monte Carlo results without rerunning OPGEE.

Per realization (onsite tail-gas power by default), hydrogen emitted per kg of product is
e = (CI_climate - CI_regulatory) / 11.6. With G = 1 + e the hydrogen handled per kg product,
a = CI_regulatory / G is the non-hydrogen CO2eq per kg of hydrogen handled, and a site-wide
leak rate L gives CI(L, GWP) = (a + GWP * L) / (1 - L); the largest L meeting threshold T is
L* = (T - a) / (GWP + T).
"""
from pathlib import Path
import numpy as np
import pandas as pd

import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import OUT as OUTROOT
DATA = OUTROOT / "power"; OUT = OUTROOT / "h2_leakage"; OUT.mkdir(parents=True, exist_ok=True)
GWP0 = 11.6
THRESH = [0.45, 2.4, 4.0]
CONFIGS = {
    "H2_rich_high_P_withGWP": "(1) H₂-rich, high P",
    "H2_rich_low_P_withGWP": "(2) H₂-rich, low P",
    "CH4_rich_high_P_withGWP": "(3) CH₄-bearing, high P",
    "CH4_rich_low_P_withGWP": "(4) CH₄-bearing, low P",
    "acid_agr_withGWP": "(5) Acid, amine AGR",
    "acid_dehyd_withGWP": "(6) Acid, dehydration–PSA",
}


def load(power="onsite"):
    d = pd.read_csv(DATA / "per_trial_r3r4.csv")
    d["label"] = d.config.map(CONFIGS)
    e = (d[power] - d[power + "_reg"]) / GWP0
    d["G"] = 1 + e
    d["L0"] = e / d.G
    d["a"] = d[power + "_reg"] / d.G
    d["reg"] = d[power + "_reg"]
    d["cc"] = d[power]
    return d


def ci(a, L, gwp):
    return (a + gwp * L) / (1 - L)


def main(power="onsite", seed=0):
    d = load(power)
    rng = np.random.default_rng(seed)
    n = len(d)
    # Monte Carlo prior: L lognormal (median 1%, 5th-95th 0.2-5%), GWP100 triangular(6, 11.6, 18)
    sig = np.log(5) / 1.645
    L = np.minimum(np.exp(rng.normal(np.log(0.01), sig, (n, 20))), 0.5)
    G = rng.triangular(6, 11.6, 18, (n, 20))
    ci_prior = ci(d.a.values[:, None], L, G)
    # GWP only, model leak rate: GWP100 11.6 +/- 2.8, GWP20 37.3 +/- 15.1, truncated at zero
    g100 = np.clip(rng.normal(11.6, 2.8, (n, 50)), 0, None)
    g20 = np.clip(rng.normal(37.3, 15.1, (n, 50)), 0, None)
    e = (d.L0 * d.G).values[:, None]
    ci100 = d.reg.values[:, None] + g100 * e
    ci20 = d.reg.values[:, None] + g20 * e

    rows = []
    groups = [(lab, d.label == lab) for lab in CONFIGS.values()] + [("All", np.ones(n, bool))]
    for lab, m in groups:
        m = np.asarray(m)
        r = {"group": lab, "N": int(m.sum()),
             "modelled_leak_median_pct": 100 * np.median(d.L0[m]),
             "modelled_leak_p5_pct": 100 * np.percentile(d.L0[m], 5),
             "modelled_leak_p95_pct": 100 * np.percentile(d.L0[m], 95)}
        for T in THRESH:
            Ls = (T - d.a[m]) / (GWP0 + T)
            r[f"Lstar_median_pct_T{T}"] = 100 * np.median(Ls)
            r[f"Lstar_p25_pct_T{T}"] = 100 * np.percentile(Ls, 25)
            r[f"Lstar_p75_pct_T{T}"] = 100 * np.percentile(Ls, 75)
            r[f"share_reg_T{T}"] = 100 * np.mean(d.reg[m] <= T)
            r[f"share_cc_T{T}"] = 100 * np.mean(d.cc[m] <= T)
            r[f"share_prior_T{T}"] = 100 * np.mean(ci_prior[m] <= T)
            r[f"share_gwp100_T{T}"] = 100 * np.mean(ci100[m] <= T)
            r[f"share_gwp20_T{T}"] = 100 * np.mean(ci20[m] <= T)
        r["mean_reg"] = d.reg[m].mean()
        r["mean_cc"] = d.cc[m].mean()
        r["mean_prior"] = ci_prior[m].mean()
        r["mean_gwp20"] = ci20[m].mean()
        rows.append(r)
    s = pd.DataFrame(rows)
    s.to_csv(OUT / f"note7_h2_leakage_summary_{power}.csv", index=False, float_format="%.4g")

    sweep = np.linspace(0, 0.10, 101)
    curves = []
    for lab, m in groups:
        a = d.a[np.asarray(m)].values[:, None]
        for gwp in (6, GWP0, 18):
            c = ci(a, sweep[None, :], gwp)
            for j, Lv in enumerate(sweep):
                curves.append({"group": lab, "gwp": gwp, "L": Lv, "mean_ci": c[:, j].mean(),
                               "median_ci": np.median(c[:, j]),
                               "share_le_0.45": np.mean(c[:, j] <= 0.45),
                               "share_le_2.4": np.mean(c[:, j] <= 2.4),
                               "share_le_4.0": np.mean(c[:, j] <= 4.0)})
    pd.DataFrame(curves).to_csv(OUT / f"note7_h2_leakage_sweep_{power}.csv", index=False, float_format="%.5g")

    # GWP sweep with each development's own modelled leak rate: CI = CI_regulatory + GWP * e
    gsweep = np.linspace(0, 40, 81)
    curves = []
    for lab, m in groups:
        m = np.asarray(m)
        c = d.reg.values[m][:, None] + gsweep[None, :] * (d.L0 * d.G).values[m][:, None]
        for j, gv in enumerate(gsweep):
            curves.append({"group": lab, "gwp": gv, "mean_ci": c[:, j].mean(), "median_ci": np.median(c[:, j]),
                           "share_le_0.45": np.mean(c[:, j] <= 0.45),
                           "share_le_2.4": np.mean(c[:, j] <= 2.4),
                           "share_le_4.0": np.mean(c[:, j] <= 4.0)})
    pd.DataFrame(curves).to_csv(OUT / f"note7_gwp_sweep_{power}.csv", index=False, float_format="%.5g")
    return s


if __name__ == "__main__":
    for p in ("onsite", "renewable"):
        s = main(p)
        pd.set_option("display.width", 250)
        print(p)
        print(s.round(2).T.to_string())
