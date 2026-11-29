"""One paired V8 M1 sample-size experiment, with one fixed independent test sample."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import warnings

import numpy as np
from scipy.optimize import brentq
from scipy.special import roots_legendre
from numba import njit

from v8_model import DELTA, L, TAU1, TAUALL, design, fit_cause, fit_predict_qq, hazards, make_sample, truth

N_VALUES = (500, 1000, 2000, 4000, 8000)
METHODS = ("Oracle", "QQ", "ITR", "DTR", "RSF")
N_TEST = 100_000
SEED = 2026112901
SRC = Path(__file__).resolve().parent
EPS = 1e-12
FROZEN_INPUTS = None


def observed_censoring(rate, order=64):
    """P(C<T), integrating the two exponential hazard segments and Z."""
    x, weights = roots_legendre(order)
    z = np.column_stack((np.tile(x, 2), np.repeat([0, 1], order)))
    early, late = hazards(z, "M1").sum(axis=2).transpose(2, 0, 1) + rate
    survival = np.exp(-early)
    conditional = rate * (-np.expm1(-early) / early + survival / late)
    return np.tile(weights / 4, 2) @ conditional.mean(axis=1)


def two_stage(q0, q1):
    eligible = q0 >= q0.max(axis=1, keepdims=True) - DELTA - EPS
    best = np.max(np.where(eligible, q1, -np.inf), axis=1, keepdims=True)
    tied = eligible & (q1 >= best - EPS)
    best_all = np.max(np.where(tied, q0, -np.inf), axis=1, keepdims=True)
    tied &= q0 >= best_all - EPS
    return (tied[:, 1] & ~tied[:, 0]).astype(np.int8)


def score(action):
    if action.shape != (len(TEST),) or not np.isin(action, [0, 1]).all():
        raise ValueError("Invalid or incomplete patient recommendations")
    v0 = 12 * Q0[IX, action].mean()
    v1 = 12 * Q1[IX, action].mean()
    return dict(V0=v0, V1=v1, RQ=float(np.hypot(v0 - V_ORACLE[0], v1 - V_ORACLE[1])),
                CQ=12 * (Q0.max(axis=1) - Q0[IX, action]).mean(),
                GQ=12 * (Q1[IX, action] - Q1[IX, D0]).mean())


def initialize(test_n):
    global TEST, IX, Q0, Q1, ORACLE, D0, V_ORACLE, CENSOR_RATE
    rng = np.random.default_rng(np.random.SeedSequence([SEED, 0]))
    TEST = np.column_stack((rng.uniform(-1, 1, test_n), rng.binomial(1, .5, test_n)))
    IX = np.arange(len(TEST))
    v = truth(hazards(TEST, "M1"))
    Q0, Q1 = v["qall"], v["q1"]
    ORACLE = two_stage(Q0, Q1)
    # V8 Qall convention: prefer larger q1 when q0 is tied, then treatment 0.
    q0_tie = abs(Q0[:, 1] - Q0[:, 0]) <= EPS
    D0 = ((Q0[:, 1] > Q0[:, 0] + EPS) | (q0_tie & (Q1[:, 1] > Q1[:, 0] + EPS))).astype(int)
    V_ORACLE = (12 * Q0[IX, ORACLE].mean(), 12 * Q1[IX, ORACLE].mean())
    CENSOR_RATE = brentq(lambda rate: observed_censoring(rate) - .20, 0, 1, xtol=1e-15)
    assert abs(observed_censoring(CENSOR_RATE, 96) - .20) < 1e-13


def evaluation_manifest(smoke):
    return dict(seed=SEED, test_n=len(TEST), smoke=smoke,
                test_sha256=hashlib.sha256(TEST.tobytes()).hexdigest(),
                exponential_censor_rate=CENSOR_RATE,
                historical_observed_censoring=observed_censoring(.08),
                V0_oracle=V_ORACLE[0], V1_oracle=V_ORACLE[1],
                oracle=score(ORACLE), baseline=score(D0))


def load_frozen_inputs(path):
    global TEST, IX, Q0, Q1, ORACLE, D0, V_ORACLE, CENSOR_RATE, FROZEN_HASHES
    manifest = json.loads((path / "manifest.json").read_text())
    with np.load(path / "test.npz", allow_pickle=False) as bundle:
        TEST, Q0, Q1, ORACLE, D0 = [bundle[k] for k in ("TEST", "Q0", "Q1", "ORACLE", "D0")]
    if len(TEST) != N_TEST or hashlib.sha256(TEST.tobytes()).hexdigest() != manifest["test_sha256"]:
        raise ValueError("Frozen test population mismatch")
    IX = np.arange(len(TEST))
    V_ORACLE = manifest["V0_oracle"], manifest["V1_oracle"]
    CENSOR_RATE = manifest["exponential_censor_rate"]
    FROZEN_HASHES = json.loads((path / "training-hashes.json").read_text())
    return manifest


@njit(cache=True)
def partial_likelihood(beta, x, counts):
    """Breslow likelihood, score and information, descending distinct times."""
    p = x.shape[1]
    score = np.zeros(p)
    info = np.zeros((p, p))
    risk_x = np.zeros(p)
    risk_xx = np.zeros((p, p))
    risk = 0.
    loglik = 0.
    for i in range(len(x)):
        eta = x[i] @ beta
        w = np.exp(eta)
        risk += w
        for j in range(p):
            risk_x[j] += w * x[i, j]
            for k in range(p):
                risk_xx[j, k] += w * x[i, j] * x[i, k]
        if counts[i]:
            loglik += eta - np.log(risk)
            for j in range(p):
                mean_j = risk_x[j] / risk
                score[j] += x[i, j] - mean_j
                for k in range(p):
                    info[j, k] += risk_xx[j, k] / risk - mean_j * risk_x[k] / risk
    return loglik, score, info


def fast_cox(x, status, covariates, cause):
    # Generated failure/censor times are continuous. Preserve native Breslow
    # handling if the serialized input nevertheless has exact tied times.
    order = np.argsort(-x, kind="stable")
    times = x[order]
    xx = np.ascontiguousarray(covariates[order])
    event = np.ascontiguousarray(status[order] == cause)
    if not event.any() or np.any(times[1:] == times[:-1]):
        return fit_cause(x, status, covariates, cause)
    beta = np.zeros(xx.shape[1])
    for _ in range(30):
        loglik, grad, info = partial_likelihood(beta, xx, event)
        step = np.linalg.solve(info, grad)
        if np.max(np.abs(step)) < 1e-10:
            risk = np.cumsum(np.exp(xx @ beta))
            mask = np.flatnonzero(event)[::-1]
            return beta, times[mask], 1. / risk[mask], loglik
        for k in range(30):
            update = beta + step / 2**k
            trial = partial_likelihood(update, xx, event)[0]
            if np.isfinite(trial) and trial >= loglik - 1e-9:
                beta = update
                break
        else:
            break
    return fit_cause(x, status, covariates, cause)


@njit(cache=True)
def invert_q1(scale1, scale2, inc1, inc2):
    s, f1 = 1., 0.
    for k in range(len(inc1)):
        d1, d2 = inc1[k] * scale1, inc2[k] * scale2
        total = d1 + d2
        if d1 > 0:
            f1 += s * (-np.expm1(-total)) * (d1 / total)
            if f1 >= TAU1:
                return k
        s *= np.exp(-total)
    return len(inc1)


@njit(cache=True)
def fill_monotone(q1, scale1, scale2, inc1, inc2):
    left_stack = np.empty(64, dtype=np.int64)
    right_stack = np.empty(64, dtype=np.int64)
    left_stack[0], right_stack[0] = 0, len(q1) - 1
    depth = 1
    while depth:
        depth -= 1
        left, right = left_stack[depth], right_stack[depth]
        if right - left <= 1:
            continue
        if q1[left] == q1[right]:
            q1[left + 1:right] = q1[left]
            continue
        mid = (left + right) // 2
        q1[mid] = invert_q1(scale1[mid], scale2[mid], inc1, inc2)
        left_stack[depth], right_stack[depth] = left, mid
        left_stack[depth + 1], right_stack[depth + 1] = mid, right
        depth += 2


@njit(cache=True)
def invert_all(scales1, scales2, ts, inc1, inc2, monotone):
    h1, h2 = np.cumsum(inc1), np.cumsum(inc2)
    qa, q1 = np.empty(len(scales1)), np.empty(len(scales1), np.int64)
    for row in range(len(qa)):
        lo, hi = 0, len(ts)
        while lo < hi:
            mid = (lo + hi) // 2
            if -np.expm1(-(h1[mid] * scales1[row] + h2[mid] * scales2[row])) >= TAUALL:
                hi = mid
            else:
                lo = mid + 1
        qa[row] = ts[lo] if lo < len(ts) else L
    if monotone and len(q1):
        # Within one Z2 level, increasing cause 1 risk while decreasing
        # cause 2 risk can only advance the cause 1 hitting time.
        q1[0] = invert_q1(scales1[0], scales2[0], inc1, inc2)
        q1[-1] = invert_q1(scales1[-1], scales2[-1], inc1, inc2)
        fill_monotone(q1, scales1, scales2, inc1, inc2)
    else:
        for row in range(len(q1)):
            q1[row] = invert_q1(scales1[row], scales2[row], inc1, inc2)
    return qa, np.append(ts, L)[q1]


def qq(z, a, x, status, test, validate=False):
    xdesign = design(z, a)
    fits = [fast_cox(x, status, xdesign, j) for j in (1, 2)]
    if validate:
        for j, fit in enumerate(fits, 1):
            old = fit_cause(x, status, xdesign, j)
            np.testing.assert_allclose(fit[0], old[0], rtol=1e-6, atol=1e-8)
            np.testing.assert_array_equal(fit[1], old[1])
            np.testing.assert_allclose(fit[2], old[2], rtol=1e-6, atol=1e-11)
    ts = np.unique(np.concatenate([t[t <= L] for _, t, _, _ in fits]))
    if not len(ts):
        raise ValueError("No failure-time jumps in the prediction window")
    inc = []
    for _, t, h, _ in fits:
        in_window = t <= L
        inc.append(np.bincount(np.searchsorted(ts, t[in_window]), h[in_window], minlength=len(ts)))
    qa, q1 = np.empty((len(test), 2)), np.empty((len(test), 2))
    for arm in (0, 1):
        xt = design(test, np.full(len(test), arm))
        s1, s2 = [np.exp(xt @ fit[0]) for fit in fits]
        slopes = [fit[0][1] + arm * fit[0][3] for fit in fits]
        for level in (0, 1):
            rows = np.flatnonzero(test[:, 1] == level)
            rows = rows[np.argsort(test[rows, 0])]
            qa[rows, arm], q1[rows, arm] = invert_all(
                s1[rows], s2[rows], ts, *inc, slopes[0] * slopes[1] <= 0)
    return two_stage(qa, q1)

def seed_for(n, rep, stream):
    return np.random.SeedSequence([SEED, stream, n, rep])


def r_input(path, z, a, x, status):
    np.savetxt(path, np.column_stack((z, a, x, status, status > 0, status == 1, status == 2)),
               delimiter=",", header="Z1,Z2,Trt,obs_time,status,D.0,D.1,D.2", comments="", fmt="%.17g")


def run_forest(method, z, a, x, status, seed, out, scratch, tag, validate):
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        directory = Path(temp)
        train = directory / "train.csv"
        pred = directory / "action.txt"
        r_input(train, z, a, x, status)
        command = [os.environ.get("M1_RSCRIPT", "Rscript"), str(SRC / "native.R"),
                   method, str(train), str(scratch / "test.csv"), str(pred), str(seed), str(int(validate))]
        log_path = out / "fit_logs" / f"{tag}.log"
        with log_path.open("w") as log:
            p = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        if p.returncode:
            raise RuntimeError(f"R exit {p.returncode}; {log_path.name}")
        output = np.loadtxt(pred, dtype=np.int8)
        # Fit logs retain warnings and any package diagnostic output.
        return output


def task(item):
    n, rep, method, output, scratch, validation = item
    tag = f"{n}-{rep:03d}-{method}"
    started = time.monotonic()
    row = dict(n=n, rep=rep, method=method, status="OK")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            if method == "Oracle":
                action = ORACLE
            else:
                if FROZEN_INPUTS is None:
                    z, a, x, status = make_sample(np.random.default_rng(seed_for(n, rep, 1)), "M1", n, CENSOR_RATE)
                    train = np.column_stack((z, a, x, status))
                else:
                    train = np.load(FROZEN_INPUTS / f"train-{n}-{rep}.npy", allow_pickle=False)
                    if train.shape != (n, 5):
                        raise ValueError(f"Invalid frozen training array for {n}, {rep}")
                    z = train[:, :2]
                    a, x, status = train[:, 2:].T
                row["train_sha256"] = hashlib.sha256(train.tobytes()).hexdigest()
                if FROZEN_INPUTS and row["train_sha256"] != FROZEN_HASHES[f"{n}-{rep}"]:
                    raise ValueError(f"Frozen training hash mismatch for {n}, {rep}")
                row["censor_fraction"] = float(np.mean(status == 0))
                if method == "QQ":
                    action = qq(z, a, x, status, TEST, validation)
                    if validation:
                        s = np.arange(0, len(TEST), max(len(TEST) // 1024, 1))
                        native, _ = fit_predict_qq(z, a, x, status, TEST[s])
                        np.testing.assert_array_equal(action[s], native)
                else:
                    forest_seed = int(seed_for(n, rep, 2).generate_state(1)[0] % (2**31 - 2)) + 1
                    row["forest_seed"] = forest_seed
                    action = run_forest(method, z, a, x, status, forest_seed, output, scratch, tag, validation)
            row.update(score(action))
        except Exception as exc:
            row.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
        row["warnings"] = [str(w.message) for w in caught]
    row["seconds"] = time.monotonic() - started
    save_json(output / "checkpoints" / (tag + ".json"), row)
    return row


def save_json(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf8", delete=False) as f:
        f.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    Path(f.name).replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=METHODS)
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--stop", type=int, default=500)
    parser.add_argument("--by-n", type=int, nargs="+", choices=N_VALUES, default=N_VALUES)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--replicates", type=int, nargs="+")
    parser.add_argument("--frozen-inputs", type=Path)
    args = parser.parse_args()
    if not 1 <= args.start <= args.stop <= 500:
        parser.error("Replicates must be within 1–500")
    repeats = sorted(set(args.replicates)) if args.replicates else range(args.start, args.stop + 1)
    if not all(1 <= rep <= 500 for rep in repeats):
        parser.error("Replicates must be within 1–500")
    out, scratch = args.out.resolve(), args.scratch.resolve()
    global FROZEN_INPUTS
    FROZEN_INPUTS = args.frozen_inputs.resolve() if args.frozen_inputs else None
    if FROZEN_INPUTS:
        if args.smoke or any(m in {"QQ", "Oracle"} for m in args.methods):
            parser.error("Frozen inputs are for resumed native comparator fits")
        manifest = load_frozen_inputs(FROZEN_INPUTS)
    else:
        initialize(1024 if args.smoke else N_TEST)
        manifest = evaluation_manifest(args.smoke)
    for path in (out / "checkpoints", out / "fit_logs", scratch):
        path.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "manifest.json"
    if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
        raise ValueError("Output belongs to another test population or calibration")
    save_json(manifest_path, manifest)
    testfile = scratch / "test.csv"
    if not testfile.exists():
        with tempfile.NamedTemporaryFile(dir=scratch, mode="w", delete=False) as f:
            np.savetxt(f, np.column_stack((IX, TEST)), delimiter=",", header="id,Z1,Z2",
                       comments="", fmt=["%d", "%.17g", "%d"])
        Path(f.name).replace(testfile)
    items = [(n, rep, method, out, scratch, args.smoke)
             for rep in repeats
             for n in args.by_n for method in args.methods
             if not (out / "checkpoints" / f"{n}-{rep:03d}-{method}.json").exists()]
    print(json.dumps(manifest), f"pending={len(items)}", flush=True)
    if "QQ" in args.methods:
        z, a, x, status = make_sample(np.random.default_rng(seed_for(500, 0, 9)), "M1", 500, CENSOR_RATE)
        qq(z, a, x, status, TEST[:24])
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for future in as_completed(pool.submit(task, item) for item in items):
            row = future.result()
            print(f'{row["n"]:4d} {row["rep"]:3d} {row["method"]:6s} {row["status"]:4s}'
                  f' {row["seconds"]:8.2f}s {row.get("error", "")}', flush=True)


if __name__ == "__main__":
    main()
