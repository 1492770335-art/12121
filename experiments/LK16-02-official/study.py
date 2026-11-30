"""Repeated center-fold evaluation of the official CIBMTR P-5370 cohort."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import zipfile

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.model_selection import StratifiedGroupKFold

L = 36.0
DELTA = 3.0
RHO = 1e-4
EPS = 1e-10
METHODS = ("QQ", "ITR", "DTR", "RSF")
SOURCE_SHA = "f7814a1128bff250bd8890a09d0dfeb80557803dfc6b04b32794d4b830e91d3c"
SRC = Path(__file__).resolve().parent


def load_cohort(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != SOURCE_SHA:
        raise ValueError("The official source checksum differs from the audited release")
    with zipfile.ZipFile(path) as archive:
        sas = [name for name in archive.namelist() if name.lower().endswith(".sas7bdat")]
        if len(sas) != 1:
            raise ValueError("Expected one SAS data file")
        data = pd.read_sas(BytesIO(archive.read(sas[0])), format="sas7bdat")
    data.columns = data.columns.str.lower()
    complete = data.dropna(subset=["intxrel", "rel", "trm", "dfs"])
    data = complete.loc[(complete.disease == 10) & complete.amstatprgp.isin([2, 3])]
    data = data.sort_values("dummycrid", kind="stable").reset_index(drop=True)
    if len(data) != 2266 or len(complete) != 4331 or data.dummycrid.nunique() != 2266:
        raise ValueError("Unexpected count under the frozen cohort definition")
    if data.dummyccn.isna().any() or data.dummyccn.nunique() != 107:
        raise ValueError("Unexpected center coverage")
    if not (data.rel.add(data.trm).eq(data.dfs) & data.dfs.isin([0, 1])).all():
        raise ValueError("Invalid competing event indicators")
    if not (data.intxrel.gt(0) & data.intxrel.le(data.intxsurv + 1e-8)).all():
        raise ValueError("Invalid event/censoring duration")
    if not (data.strataf.isin([1, 2, 3, 4]) & data.agegpff.isin([1, 2, 3])).all():
        raise ValueError("Invalid therapy, disease risk, or age coding")
    data["A"] = (data.strataf >= 3).astype(int)
    data["DRI"] = data.strataf.isin([2, 4]).astype(int)
    data["J"] = (data.trm + 2 * data.rel).astype(int)
    if int(data.A.sum()) != 871 or int(data.DRI.sum()) != 221:
        raise ValueError("Therapy or DRI totals differ from the verified release")
    return data


def covariates(data, train, test):
    hct = data.hctcigpc.replace({4: 3, 5: 3})
    graft = pd.Series(np.where(data.graftype.eq(1), 1, 0), index=data.index)
    graft = graft.mask(~data.graftype.isin([1, 22, 23]), 99)
    inputs = [
        ("age", data.agegpff, [1, 2, 3]), ("DRI", data.DRI, [0, 1]),
        ("hct", hct, [0, 1, 2, 3]), ("sex", data.sex, [1, 2]),
        ("kps", data.kps, [0, 1]), ("CR", data.amstatprgp, [2, 3]),
        ("donor", data.donorgp_final, [1, 2, 3, 4, 5]),
        ("graft_BM", graft, [0, 1]), ("cmv", data.drcmvprf, [1, 2, 3]),
    ]
    cols = {}
    for name, values, levels in inputs:
        for level in levels[1:]:
            cols[f"{name}_{level}"] = values.eq(level).to_numpy(dtype=float)
        cols[f"{name}_missing"] = (~values.isin(levels)).to_numpy(dtype=float)
    year = data.yeartx.where(data.yeartx.between(2009, 2015))
    center_year = year.iloc[train].median()
    if not np.isfinite(center_year):
        raise ValueError("Transplant year missing in the training set")
    year_filled = year.fillna(center_year).to_numpy(dtype=float)
    spread = year_filled[train].std()
    cols["year"] = (year_filled - year_filled[train].mean()) / (spread if spread else 1)
    cols["year_missing"] = year.isna().to_numpy(dtype=float)
    design = np.column_stack(list(cols.values()))

    # Remove constants and exact linear combinations using the training rows.
    n = len(train)
    basis = [np.ones(n) / np.sqrt(n)]
    keep = []
    for i in range(design.shape[1]):
        v = design[train, i].copy()
        for u in basis:
            v -= u * (u @ v)
        length = np.linalg.norm(v)
        if length > 1e-9 * np.sqrt(n):
            keep.append(i)
            basis.append(v / length)
    names = [list(cols)[i] for i in keep]
    interaction = [i for i, name in enumerate(names) if name in {"age_2", "age_3", "hct_3", "DRI_1"}]
    return design[np.ix_(train, keep)], design[np.ix_(test, keep)], interaction


def with_treatment(z, a, interact):
    a = np.broadcast_to(a, (len(z),))
    return np.column_stack((a, z, z[:, interact] * a[:, None]))


def fit_cause(t, status, x, cause):
    order = np.argsort(-t, kind="stable")
    t, status, x = t[order], status[order], x[order]
    last = np.flatnonzero(np.r_[t[:-1] != t[1:], True])
    first = np.r_[0, last[:-1] + 1]
    event = status == cause
    counts = np.add.reduceat(event.astype(int), first)
    hits = counts > 0
    risk_ids = last[hits]
    weights = counts[hits]
    if not len(risk_ids):
        raise ValueError("No training events of the required cause")
    event_xsum = x[event].sum(axis=0)

    def risk_set(beta):
        eta = x @ beta
        shift = eta.max()
        exp_eta = np.exp(eta - shift)
        return shift, exp_eta, np.cumsum(exp_eta)[risk_ids]

    def objective(beta):
        shift, exp_eta, risk = risk_set(beta)
        if np.any(risk <= 0):
            return np.inf, np.zeros_like(beta)
        sums = np.cumsum(exp_eta[:, None] * x, axis=0)[risk_ids]
        loss = weights @ np.log(risk) + weights.sum() * shift - event_xsum @ beta
        loss += 0.5 * RHO * (beta @ beta)
        grad = weights @ (sums / risk[:, None]) - event_xsum + RHO * beta
        return loss, grad

    fit = minimize(objective, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B",
                   options={"maxiter": 700, "maxls": 50, "gtol": 1e-9, "ftol": 1e-14})
    if np.max(np.abs(fit.jac)) > 1e-4:
        fit = minimize(objective, fit.x, jac=True, method="BFGS",
                       options={"maxiter": 500, "gtol": 1e-7})
    if not np.isfinite(fit.fun) or not np.all(np.isfinite(fit.x)) or np.max(np.abs(fit.jac)) > 2e-4:
        raise ValueError("Breslow fit did not reach the declared gradient tolerance")
    shift, _, risk = risk_set(fit.x)
    at = t[risk_ids]
    window = at <= L
    return fit.x, at[window][::-1], np.exp(np.log(weights[window]) - np.log(risk[window]) - shift)[::-1]


def predict_values(fits, x):
    points = np.union1d(fits[0][1], fits[1][1])
    increments = np.zeros((2, len(points)))
    scale = []
    for i, (beta, times, jump) in enumerate(fits):
        increments[i, np.searchsorted(points, times)] = jump
        scale.append(np.exp(x @ beta))
    n = len(x)
    s, f1, f2, rmet = np.ones(n), np.zeros(n), np.zeros(n), np.zeros(n)
    q = np.full((n, 2), L)
    reached = np.zeros((n, 2), dtype=bool)
    last = 0.0
    for t, dh in zip(points, increments.T):
        rmet += (t - last) * s
        a, b = scale[0] * dh[0], scale[1] * dh[1]
        jump = a + b
        mass = -s * np.expm1(-jump)
        frac = np.divide(a, jump, out=np.zeros_like(a), where=jump > 0)
        f1 += mass * frac
        f2 += mass * (1 - frac)
        s *= np.exp(-jump)
        crossings = np.column_stack((s <= 0.50, f1 >= 0.10))
        q[crossings & ~reached] = t
        reached |= crossings
        last = t
    rmet += (L - last) * s
    error = np.max(np.abs(s + f1 + f2 - 1))
    arr = np.column_stack((q, rmet, f1, reached))
    if not np.all(np.isfinite(arr)) or error > 1e-10 or (arr[:, :3] < 0).any():
        raise ValueError("Invalid fitted competing risk probability or integral")
    return arr, error


def policy(values, delta):
    q0, q1 = values[:, :, 0], values[:, :, 1]
    eligible = q0 >= q0.max(axis=1, keepdims=True) - delta - EPS
    high_q = np.max(np.where(eligible, q1, -np.inf), axis=1, keepdims=True)
    tied = eligible & (q1 >= high_q - EPS)
    high_q0 = np.max(np.where(tied, q0, -np.inf), axis=1, keepdims=True)
    tied &= q0 >= high_q0 - EPS
    return (tied[:, 1] & ~tied[:, 0]).astype(np.uint8)


def check_math():
    t = np.array([1., 1., 2., 3.])
    status = np.array([1, 2, 0, 0])
    x = np.zeros((4, 1))
    fits = [fit_cause(t, status, x, cause) for cause in (1, 2)]
    np.testing.assert_allclose([f[2][0] for f in fits], [.25, .25], atol=1e-13)
    truth, _ = predict_values(fits, x[:1])
    np.testing.assert_allclose(truth[0, :4],
        [36., 1., 1. + 35. * np.exp(-.5), .5 * (1. - np.exp(-.5))], atol=1e-13)
    v = np.zeros((3, 2, 4))
    v[:, :, :2] = [[[12, 2], [9, 4]], [[12, 2], [8.9, 4]], [[12, 2], [12, 2]]]
    np.testing.assert_array_equal(policy(v, DELTA), [1, 0, 0])
    np.testing.assert_array_equal(policy(v, 0), [0, 0, 0])


def native_input(ztrain, ztest, t, status, a):
    names = [f"z{i + 1:02d}" for i in range(ztrain.shape[1])]
    train = pd.DataFrame(ztrain, columns=names)
    test = pd.DataFrame(ztest, columns=names)
    train = train.assign(role=0, obs_time=t, status=status, Trt=a,
                         **{"D.0": (status > 0).astype(int), "D.1": (status == 1).astype(int)})
    test = test.assign(role=1, obs_time=0, status=0, Trt=0, **{"D.0": 0, "D.1": 0})
    return pd.concat([train, test], ignore_index=True).to_csv(index=False, float_format="%.17g")


def run_native(method, seed, input_csv, n):
    try:
        result = subprocess.run(["Rscript", str(SRC / "native.R"), method, str(seed)],
                                text=True, input=input_csv, capture_output=True, timeout=1200)
    except subprocess.TimeoutExpired:
        return None, "timeout"
    ok = re.findall(rf"(?m)^LK16_OK\|{method}\|([01]+)$", result.stdout)
    if result.returncode == 0 and len(ok) == 1 and len(ok[0]) == n:
        return np.frombuffer(ok[0].encode("ascii"), dtype=np.uint8) - ord("0"), None
    fail = re.findall(rf"(?m)^LK16_FAIL\|{method}\|([a-z_]+)$", result.stdout)
    return None, fail[-1] if fail else f"exit_{result.returncode}"


def fold_result(data, train, test, repeat, fold):
    ctr = data.dummyccn.to_numpy()
    if np.intersect1d(ctr[train], ctr[test]).size:
        raise ValueError("Center leakage")
    z0, z1, interaction = covariates(data, train, test)
    t, j, a = (data[col].to_numpy()[train] for col in ("intxrel", "J", "A"))
    if set(a) != {0, 1} or set(j) != {0, 1, 2}:
        raise ValueError("Treatment or event coverage failure")
    x = with_treatment(z0, a, interaction)
    fits = [fit_cause(t, j, x, k) for k in (1, 2)]
    fitted = [predict_values(fits, with_treatment(z1, arm, interaction)) for arm in (0, 1)]
    qq = policy(np.stack([v[0] for v in fitted], axis=1), DELTA)
    reference = []
    for arm in (0, 1):
        w = a == arm
        evaluator = [fit_cause(t[w], j[w], z0[w], k) for k in (1, 2)]
        reference.append(predict_values(evaluator, z1))
    values = np.stack([v[0] for v in reference], axis=1)
    template = native_input(z0, z1, t, j, a)
    decisions, errors = {"QQ": qq}, {}
    for slot, method in enumerate(METHODS[1:], start=1):
        seed = 110303 + 400 * repeat + 10 * fold + slot
        action, error = run_native(method, seed, template, len(test))
        if error:
            errors[method] = error
        else:
            decisions[method] = action
        print(f"repeat={repeat} fold={fold} {method} {'OK' if not error else error}", flush=True)
    mass_error = max(v[1] for v in fitted + reference)
    return test, values, decisions, errors, mass_error


def select(values, a):
    return values[np.arange(len(a)), a]


def group_summaries(data, values, decisions, ref, baseline):
    qq = decisions["QQ"]
    best = values[:, :, 0].max(axis=1)
    d0 = select(values, baseline)
    r = select(values, ref)
    selected = {m: select(values, a) for m, a in decisions.items()}
    overall = []
    for m, scores in selected.items():
        v = scores[:, :4].mean(axis=0)
        gain = (scores[:, 1] - d0[:, 1]).mean()
        cost = (best - scores[:, 0]).mean()
        overall.append({"method": m, "q0": v[0], "q1": v[1], "rmet": v[2], "cif1": v[3],
                        "rq": np.linalg.norm(v[:2] - r[:, :2].mean(axis=0)),
                        "cq": cost, "gq": gain, "qnb": gain - cost,
                        "agreement_ref": float(np.mean(decisions[m] == ref)),
                        "recommend_1": float(np.mean(decisions[m] == 1)),
                        "q0_unreached": float(np.mean(scores[:, 4] == 0)),
                        "q1_unreached": float(np.mean(scores[:, 5] == 0))})
    dri, age = data.DRI.to_numpy(), data.agegpff.to_numpy()
    strata = {"all": np.ones(len(data), dtype=bool)}
    strata.update({f"{r}_{a}": (dri == r) & (age == a) for r in (0, 1) for a in (1, 2, 3)})
    groups = []
    for m in METHODS[1:]:
        other = decisions[m]
        diff = selected["QQ"][:, :4] - selected[m][:, :4]
        outside = best - selected[m][:, 0] > DELTA + EPS
        qq_inside = best - selected["QQ"][:, 0] <= DELTA + EPS
        for key, keep in strata.items():
            n = int(keep.sum())
            up = keep & (other == 0) & (qq == 1)
            down = keep & (other == 1) & (qq == 0)
            changed = up | down
            groups.append({"group": key, "method": m, "n": n, "up": int(up.sum()),
                           "down": int(down.sum()), "different": int(changed.sum()),
                           "qq_inside_other_outside": int((changed & qq_inside & outside).sum()),
                           "differences": [diff[k].mean(axis=0).tolist() if int(k.sum()) >= 10 else None
                                           for k in (changed, up, down)]})
    return overall, groups


def run_repeat(data, repeat, workers):
    y = data.A.to_numpy() * 3 + data.J.to_numpy()
    split = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=202611300 + repeat)
    groups = pd.factorize(data.dummyccn, sort=True)[0]
    chunks = list(split.split(np.zeros(len(data)), y, groups=groups))
    if not np.all(np.bincount(np.concatenate([x[1] for x in chunks]), minlength=len(data)) == 1):
        raise ValueError("Invalid common held-out cohort coverage")
    values = np.full((len(data), 2, 6), np.nan)
    decisions = {k: np.full(len(data), -1, dtype=np.int8) for k in METHODS}
    failures = []
    mass = 0.0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(fold_result, data, train, test, repeat, fold)
                   for fold, (train, test) in enumerate(chunks, start=1)]
        for fold, future in enumerate(futures, start=1):
            try:
                rows, v, d, errors, err = future.result()
            except Exception as e:
                print(f"repeat={repeat} fold={fold} Python {type(e).__name__}", flush=True)
                failures.append({"fold": fold, "python": type(e).__name__})
                continue
            values[rows] = v
            mass = max(mass, err)
            for method, action in d.items():
                decisions[method][rows] = action
            if errors:
                failures.append({"fold": fold, **errors})
    if failures or any(not np.isin(a, [0,1]).all() for a in decisions.values()):
        return {"repeat": repeat, "ok": False, "failures": failures}
    if not np.isfinite(values).all():
        raise ValueError("Incomplete evaluation curves in a paired repeat")
    reference = policy(values, DELTA)
    baseline = policy(values, 0)
    overall, groups = group_summaries(data, values, decisions, reference, baseline)
    fold_sizes = [len(x[1]) for x in chunks]
    signature = hashlib.sha256()
    for fold in sorted(tuple(sorted(x[1].tolist())) for x in chunks):
        signature.update(np.array([len(fold), *fold], dtype="<u4").tobytes())
    return {"repeat": repeat, "ok": True, "fold_sizes": fold_sizes, "fold_signature": signature.hexdigest(), "mass_error": mass,
            "overall": overall, "groups": groups}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--first", type=int, required=True)
    p.add_argument("--last", type=int, required=True)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if not 1 <= args.first <= args.last <= 50 or args.workers < 1:
        p.error("Use repeat indices 1–50 and at least one worker")
    check_math()
    data = load_cohort(args.source)
    args.out.mkdir(parents=True, exist_ok=True)
    for rep in range(args.first, args.last + 1):
        result = run_repeat(data, rep, args.workers)
        result["source_sha256"] = SOURCE_SHA
        path = args.out / f"repeat-{rep:02d}.json"
        path.write_text(json.dumps(result, allow_nan=False) + "\n", encoding="utf8")
        print(f"Paired repeat {rep}: {'OK' if result['ok'] else 'FAILED'}", flush=True)


if __name__ == "__main__":
    main()
