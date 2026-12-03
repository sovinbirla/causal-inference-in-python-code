"""Recipient-targeted IHDP analysis. Oracle columns enter evaluation only.

Run: python analysis.py --bootstrap 200 --first-bootstrap 500 --jobs 4
All specifications below are fixed, with no selection on oracle performance.
"""
import os
for _key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_key] = "1"
os.environ.setdefault("MPLCONFIGDIR", "/tmp/ihdp-matplotlib")
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import argparse
import hashlib
import importlib.metadata
import json
import platform
import time
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import StratifiedKFold
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
METHODS = ["Unadjusted", "Regression adjustment", "ATT weighting", "Doubly robust"]
SEEDS = [2026, 2027, 2028, 2029, 2030]


@dataclass
class Observed:
    x: np.ndarray
    t: np.ndarray
    y: np.ndarray


def load(rep):
    raw = np.loadtxt(ROOT / "data" / f"ihdp_npci_{rep}.csv", delimiter=",")
    assert raw.shape == (747, 30) and np.isfinite(raw).all()
    x = raw[:, 5:].copy()
    assert set(np.unique(x[:, 13])) == {1, 2}
    x[:, 13] -= 1
    assert all(set(np.unique(x[:, j])) <= {0, 1} for j in range(6, 25))
    assert np.sum(raw[:, 0]) == 139
    # Explicit separation: the fitting interface never accepts oracle values.
    obs = Observed(x, raw[:, 0].astype(int), raw[:, 1])
    oracle = {"tau": raw[:, 4] - raw[:, 3], "mu0": raw[:, 3], "mu1": raw[:, 4], "y_cf": raw[:, 2]}
    return obs, oracle, raw


def folds(t, seed=2026):
    label = np.empty(len(t), dtype=int)
    for k, (_, test) in enumerate(StratifiedKFold(3, shuffle=True, random_state=seed).split(np.zeros(len(t)), t)):
        label[test] = k
    return label


def design(x, quadratic=True):
    return np.column_stack([x, x[:, :6] ** 2]) if quadratic else x


def logit():
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, tol=1e-8))


def boosted():
    return GradientBoostingRegressor(n_estimators=100, learning_rate=0.05, max_depth=2,
                                    min_samples_leaf=20, loss="squared_error", random_state=2026)


def crossfit(obs, labels=None, outcome="quadratic", rich_propensity=False):
    x, t, y = obs.x, obs.t, obs.y
    if labels is None:
        labels = folds(t)
    e, m0 = np.empty(len(t)), np.empty(len(t))
    zx = design(x, outcome == "quadratic")
    px = design(x, rich_propensity)
    for k in range(3):
        tr, te = labels != k, labels == k
        p = logit().fit(px[tr], t[tr])
        e[te] = p.predict_proba(px[te])[:, 1]
        model = boosted() if outcome == "boosted" else make_pipeline(StandardScaler(), LinearRegression())
        model.fit(zx[tr & (t == 0)], y[tr & (t == 0)])
        m0[te] = model.predict(zx[te])
    # Numerical guard only; its activation is counted in audit.json.
    return np.clip(e, 1e-6, 1 - 1e-6), m0


def effects(obs, e, m0, cap=None):
    t, y = obs.t, obs.y
    a, c = t == 1, t == 0
    w = e[c] / (1 - e[c])
    if cap is not None:
        w = np.minimum(w, np.quantile(w, cap))
    return np.array([y[a].mean() - y[c].mean(),
                     (y[a] - m0[a]).mean(),
                     y[a].mean() - np.average(y[c], weights=w),
                     ((y[a] - m0[a]).sum() - np.sum(w * (y[c] - m0[c]))) / a.sum()])


def bootstrap_one(args):
    rep, b, obs, label = args
    rng = np.random.default_rng(880000 + 10000 * rep + b)
    # Original infant's fold is retained for every bootstrap copy.
    idx = np.concatenate([rng.choice(np.flatnonzero(obs.t == arm), size=np.sum(obs.t == arm), replace=True)
                          for arm in (0, 1)])
    sample = Observed(obs.x[idx], obs.t[idx], obs.y[idx])
    e, m0 = crossfit(sample, labels=label[idx])
    return effects(sample, e, m0)


def heterogeneity(obs, label):
    x, t, y = obs.x, obs.t, obs.y
    pred = {name: np.empty(len(t)) for name in ["Interaction OLS", "T-learner", "X-learner"]}
    factual = {name: np.empty(len(t)) for name in ["Interaction OLS", "T-learner"]}
    for k in range(3):
        tr, te = label != k, label == k
        e = logit().fit(x[tr], t[tr]).predict_proba(x[te])[:, 1]
        l0 = make_pipeline(StandardScaler(), LinearRegression()).fit(x[tr & (t == 0)], y[tr & (t == 0)])
        l1 = make_pipeline(StandardScaler(), LinearRegression()).fit(x[tr & (t == 1)], y[tr & (t == 1)])
        a0, a1 = l0.predict(x[te]), l1.predict(x[te])
        pred["Interaction OLS"][te] = a1 - a0
        factual["Interaction OLS"][te] = np.where(t[te] == 1, a1, a0)
        m0 = boosted().fit(x[tr & (t == 0)], y[tr & (t == 0)])
        m1 = boosted().fit(x[tr & (t == 1)], y[tr & (t == 1)])
        a0, a1 = m0.predict(x[te]), m1.predict(x[te])
        pred["T-learner"][te] = a1 - a0
        factual["T-learner"][te] = np.where(t[te] == 1, a1, a0)
        # The opposite-arm predictions used in pseudo-outcomes never train
        # on the held-out outer fold (nor on that infant's own factual y).
        c, a = tr & (t == 0), tr & (t == 1)
        d0 = m1.predict(x[c]) - y[c]
        d1 = y[a] - m0.predict(x[a])
        tau0 = boosted().fit(x[c], d0).predict(x[te])
        tau1 = boosted().fit(x[a], d1).predict(x[te])
        pred["X-learner"][te] = e * tau0 + (1 - e) * tau1
    return pred, factual


def validate_estimators():
    # A known-effect, confounded simulation verifies effect direction and formulas.
    rng = np.random.default_rng(420)
    x = rng.normal(size=(6000, 6))
    p = 1 / (1 + np.exp(-0.6 * x[:, 0]))
    t = rng.binomial(1, p)
    m0 = 2 + x[:, 0] + 0.3 * x[:, 1] ** 2
    obs = Observed(x, t, m0 + 2.5 * t + rng.normal(size=len(t)))
    est = effects(obs, *crossfit(obs))
    assert np.all(np.abs(est[1:] - 2.5) < 0.15), est
    # DR invariance: an exactly known untreated mean and zero residuals
    # yields the known effect for any supplied propensity vector.
    perfect = Observed(x, t, m0 + 2.5 * t)
    assert np.isclose(effects(perfect, np.full(len(t), 0.4), m0)[3], 2.5)
    return dict(zip(METHODS, est.tolist()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bootstrap", type=int, default=200)
    ap.add_argument("--first-bootstrap", type=int, default=500)
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    assert args.bootstrap >= 2 and args.first_bootstrap >= args.bootstrap
    start = time.time()
    RESULTS.mkdir(exist_ok=True)
    checks = validate_estimators()
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    for f in manifest["files"]:
        assert hashlib.sha256((ROOT / "data" / f["file"]).read_bytes()).hexdigest() == f["sha256"]
    rows, sensitivity, split_rows, hetero_rows, group_rows, predictions, bootstrap_rows = [], [], [], [], [], [], []
    first_x, first_t = None, None
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for rep in range(1, 11):
            obs, oracle, raw = load(rep)
            x, t, y = obs.x, obs.t, obs.y
            a, c = t == 1, t == 0
            label = folds(t)
            if first_x is None:
                first_x, first_t = x.copy(), t.copy()
            else:
                assert np.array_equal(x, first_x) and np.array_equal(t, first_t)
            e, m0 = crossfit(obs, label)
            est = effects(obs, e, m0)
            truth = oracle["tau"][a].mean()
            B = args.first_bootstrap if rep == 1 else args.bootstrap
            boot = np.asarray(list(pool.map(bootstrap_one, [(rep, b, obs, label) for b in range(B)], chunksize=10)))
            for b, vals in enumerate(boot):
                bootstrap_rows.append({"replication": rep, "draw": b + 1, **dict(zip(METHODS, vals))})
            for j, name in enumerate(METHODS):
                lo, hi = np.quantile(boot[:, j], [0.025, 0.975])
                lo200, hi200 = np.quantile(boot[:args.bootstrap, j], [0.025, 0.975])
                rows.append(dict(replication=rep, method=name, estimate=est[j], oracle_att=truth,
                                 error=est[j]-truth, absolute_error=abs(est[j]-truth), ci_low=lo, ci_high=hi,
                                 ci_low_200=lo200, ci_high_200=hi200, width=hi-lo, oracle_in_interval=bool(lo <= truth <= hi), B=B))
            for seed in SEEDS:
                es, ms = crossfit(obs, folds(t, seed))
                split_rows.extend(dict(replication=rep, seed=seed, method=name, estimate=v)
                                  for name, v in zip(METHODS, effects(obs, es, ms)))
            # Fixed alternatives; all are reported, not selected on the oracle.
            variants = [("Linear outcome", Observed(x, t, y), "linear", False),
                        ("Boosted outcome", Observed(x, t, y), "boosted", False),
                        ("Richer propensity", Observed(x, t, y), "quadratic", True),
                        ("Omit x1-x6", Observed(x[:, 6:], t, y), "linear", False),
                        ("Omit x7-x25", Observed(x[:, :6], t, y), "quadratic", False),
                        ("Add 5 noise covariates", Observed(np.column_stack([x, np.random.default_rng(72).normal(size=(len(t), 5))]), t, y), "quadratic", False)]
            variants_est = [("Primary", est)]
            for name, sample, outcome, rich in variants:
                ee, mm = crossfit(sample, label, outcome=outcome, rich_propensity=rich)
                variants_est.append((name, effects(sample, ee, mm)))
            variants_est.extend([(f"Cap at {int(q*100)}th percentile", effects(obs, e, m0, cap=q)) for q in (0.95, 0.99)])
            for variant, vals in variants_est:
                sensitivity.extend(dict(replication=rep, variant=variant, method=name, estimate=v,
                                        oracle_att=truth, error=v-truth, absolute_error=abs(v-truth))
                                   for name, v in zip(METHODS[1:], vals[1:]))
            pred, factual = heterogeneity(obs, label)
            out = pd.DataFrame({"replication": rep, "infant": np.arange(len(t)), "t": t, "fold": label,
                                "propensity": e, "m0": m0, "oracle_tau": oracle["tau"], **pred})
            predictions.append(out)
            for name, tauhat in pred.items():
                hetero_rows.append(dict(replication=rep, method=name, predicted_att=tauhat[a].mean(), oracle_att=truth,
                                       recipient_cate_rmse=np.sqrt(np.mean((tauhat[a]-oracle["tau"][a])**2)),
                                       recipient_rank_correlation=spearmanr(tauhat[a], oracle["tau"][a]).statistic,
                                       factual_rmse=np.sqrt(np.mean((factual[name]-y)**2)) if name in factual else np.nan))
                ranked = np.flatnonzero(a)[np.argsort(tauhat[a], kind="stable")]
                for g, ids in enumerate(np.array_split(ranked, 3), 1):
                    group_rows.append(dict(replication=rep, method=name, group=g, n=len(ids),
                                           predicted_effect=tauhat[ids].mean(), oracle_effect=oracle["tau"][ids].mean()))
            if rep == 1:
                w = e[c] / (1-e[c])
                sd = x[a].std(axis=0, ddof=1)
                diff0 = x[a].mean(axis=0)-x[c].mean(axis=0)
                diffw = x[a].mean(axis=0)-np.average(x[c], axis=0, weights=w)
                smd0, smdw = np.full(25, np.nan), np.full(25, np.nan)
                np.divide(diff0, sd, out=smd0, where=sd>1e-12)
                np.divide(diffw, sd, out=smdw, where=sd>1e-12)
                pd.DataFrame({"covariate": [f"x{j+1}" for j in range(25)], "treated_mean": x[a].mean(axis=0),
                              "control_mean": x[c].mean(axis=0), "control_sd": x[c].std(axis=0, ddof=1),
                              "treated_sd": sd, "weighted_control_mean": np.average(x[c], axis=0, weights=w),
                              "raw_difference": diff0, "weighted_difference": diffw,
                              "smd_unweighted": smd0, "smd_weighted": smdw}).to_csv(RESULTS / "balance.csv", index=False)
                pd.DataFrame({"group": np.where(a,"Treated","Control"),"y":y}).groupby("group").y.describe().to_csv(RESULTS / "outcomes_rep1.csv")
                audit = dict(n=len(t), treated=int(a.sum()), controls=int(c.sum()), p=25,
                             missing=int(np.isnan(raw).sum()), duplicate_full_rows=int(pd.DataFrame(raw).duplicated().sum()),
                             duplicate_covariate_treatment_rows=int(pd.DataFrame(np.column_stack([t,x])).duplicated().sum()),
                             zero_treated_sd=[f"x{j+1}" for j in np.flatnonzero(sd<1e-12)],
                             zero_control_sd=[f"x{j+1}" for j in np.flatnonzero(x[c].std(axis=0)<1e-12)],
                             control_ess=float(w.sum()**2/np.sum(w*w)), control_weight_sum=float(w.sum()),
                             control_weight_quantiles=dict(zip(["min","p50","p90","p95","p99","max"], np.quantile(w,[0,.5,.9,.95,.99,1]).tolist())),
                             treated_propensity_quantiles=np.quantile(e[a],[0,.25,.5,.75,1]).tolist(),
                             control_propensity_quantiles=np.quantile(e[c],[0,.25,.5,.75,1]).tolist(),
                             numerical_clip_count=int(np.sum((e<=1e-6)|(e>=1-1e-6))),
                             treated_outside_control_propensity_range=int(np.sum((e[a]<e[c].min())|(e[a]>e[c].max()))),
                             max_smd_before=float(np.nanmax(abs(smd0))), max_smd_after=float(np.nanmax(abs(smdw))),
                             balanced_before=int(np.sum(abs(smd0)<.1)), balanced_after=int(np.sum(abs(smdw)<.1)),
                             realized_potential_outcome_att=float(np.mean(np.where(a,y,oracle["y_cf"])[a] - np.where(a,oracle["y_cf"],y)[a])))
                (RESULTS / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
            print(f"Replication {rep}/10 done ({B} bootstrap draws), elapsed {time.time()-start:.1f}s", flush=True)
    result = pd.DataFrame(rows)
    result.to_csv(RESULTS / "att_results.csv", index=False)
    pd.DataFrame(bootstrap_rows).to_csv(RESULTS / "bootstrap_draws.csv", index=False)
    pd.DataFrame(sensitivity).to_csv(RESULTS / "sensitivity.csv", index=False)
    pd.DataFrame(split_rows).to_csv(RESULTS / "split_sensitivity.csv", index=False)
    pd.DataFrame(hetero_rows).to_csv(RESULTS / "heterogeneity.csv", index=False)
    pd.DataFrame(group_rows).to_csv(RESULTS / "effect_groups.csv", index=False)
    pd.concat(predictions).to_csv(RESULTS / "oof_predictions.csv", index=False)
    pd.DataFrame({"infant": np.arange(747), "t": first_t, "fold": folds(first_t)}).to_csv(RESULTS / "fold_assignments.csv", index=False)
    summary = result.groupby("method", sort=False).agg(mean_estimate=("estimate","mean"), mean_error=("error","mean"),
                mae=("absolute_error","mean"), rmse=("error",lambda v: np.sqrt(np.mean(v*v))),
                mean_ci_width=("width","mean"), oracle_containment=("oracle_in_interval","sum"))
    summary.to_csv(RESULTS / "method_summary.csv")
    paired = []
    errors = result.pivot(index="replication", columns="method", values="absolute_error")
    for a in METHODS[1:]:
        for b in METHODS[1:]:
            if METHODS.index(a)<METHODS.index(b):
                paired.append(dict(method_a=a, method_b=b, mean_absolute_error_difference=float((errors[a]-errors[b]).mean()),
                                   a_lower_error_count=int((errors[a]<errors[b]).sum())))
    pd.DataFrame(paired).to_csv(RESULTS / "paired_comparisons.csv", index=False)
    packages = {p:importlib.metadata.version(p) for p in ["numpy","pandas","scipy","scikit-learn","matplotlib","reportlab","pypdf"]}
    (RESULTS / "run_metadata.json").write_text(json.dumps({"python":platform.python_version(), "packages":packages,
                "bootstrap":vars(args), "fold_seeds":SEEDS, "data_revision":manifest["revision"],
                "all_replications_share_X_T":True, "known_effect_validation":checks,
                "runtime_seconds":time.time()-start}, indent=2) + "\n")
    print(summary.to_string(), flush=True)


if __name__ == "__main__":
    main()
