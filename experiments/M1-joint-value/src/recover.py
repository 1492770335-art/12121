"""Validate cross-run shard inputs and recover only mismatched or missing fits."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import shutil

SIZES = (500, 1000, 2000, 4000, 8000)
METHODS = ("Oracle", "QQ", "DTR", "RSF", "ITR")
REPEATS = range(1, 501)
ITR_WIDTH = {500: 100, 1000: 50, 2000: 25, 4000: 8, 8000: 2}


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def rows(parts):
    found = {}
    for folder in sorted(parts.glob("m1-*")):
        manifest = read(folder / "manifest.json")
        for path in sorted((folder / "checkpoints").glob("*.json")):
            row = read(path)
            key = (row["n"], row["rep"], row["method"])
            if key in found:
                raise ValueError(f"Duplicate checkpoint {key}")
            found[key] = row, manifest, path
    return found


def plan(parts, out):
    original = rows(parts)
    expected = [(n, r, m) for n in SIZES for r in REPEATS for m in METHODS]
    if set(original) - set(expected):
        raise ValueError("Unexpected checkpoints in original fitting")
    canonical = read(parts / "m1-qq" / "manifest.json")
    if canonical["test_n"] != 100000 or canonical["smoke"]:
        raise ValueError("The reference shard must use the full frozen test cohort")
    hashes = {}
    for n in SIZES:
        for r in REPEATS:
            for m in ("QQ", "Oracle"):
                row, manifest, _ = original[n, r, m]
                if row["status"] != "OK" or manifest != canonical:
                    raise ValueError(f"Reference fit is missing or invalid for {(n, r, m)}")
            hashes[f"{n}-{r}"] = original[n, r, "QQ"][0]["train_sha256"]
    retry = {}
    grouped = defaultdict(list)
    for n, r, m in (key for key in expected if key[2] not in ("Oracle", "QQ")):
        key = (n, r, m)
        record = original.get(key)
        reason = None
        if record is None:
            reason = "missing checkpoint"
        else:
            row, manifest, checkpoint = record
            if manifest != canonical or row.get("train_sha256") != hashes[f"{n}-{r}"]:
                reason = "input manifest or training hash differs"
            elif row["status"] == "FAIL":
                log_path = checkpoint.parents[1] / "fit_logs" / checkpoint.with_suffix(".log").name
                log = log_path.read_text(errors="replace").lower() if log_path.is_file() else ""
                if "r exit -9" in row.get("error", "").lower():
                    reason = "native process was killed"
                elif any(message in log for message in ("cannot allocate memory", "memory allocation failed",
                                                        "cannot allocate vector", "std::bad_alloc")):
                    reason = "native process exhausted runner memory"
        if reason:
            retry["-".join(map(str, key))] = reason
            grouped[n, m].append(r)
    jobs = []
    # Leave as much of the six-hour runner limit as possible to each large
    # fit. Only enlarge the largest batches when required by the matrix cap.
    largest = (8000, "ITR")
    other_jobs = 0
    for (n, m), ids in grouped.items():
        if (n, m) != largest:
            width = ITR_WIDTH[n] if m == "ITR" else 50
            other_jobs += (len(ids) + width - 1) // width
    remaining_jobs = 256 - other_jobs
    for (n, m), ids in grouped.items():
        width = ITR_WIDTH[n] if m == "ITR" else 50
        if (n, m) == largest and remaining_jobs > 0:
            width = max(width, (len(ids) + remaining_jobs - 1) // remaining_jobs)
        for pos in range(0, len(ids), width):
            batch = ids[pos:pos + width]
            jobs.append(dict(n=n, method=m, replicates=" ".join(map(str, batch)),
                             id=f"{m}-{n}-{batch[0]}"))
    if len(jobs) > 256:
        raise ValueError("Recovery plan exceeds GitHub Actions matrix capacity")
    out.mkdir(parents=True, exist_ok=True)
    write(out / "manifest.json", canonical)
    write(out / "training-hashes.json", hashes)
    write(out / "retry.json", retry)
    write(out / "matrix.json", {"include": jobs})
    print(f"Read {len(original)} checkpoints; {len(retry)} repairs among {len(expected)} expected")


def freeze(plan_dir, out):
    import numpy as np
    import study

    data = read(plan_dir / "manifest.json")
    expected = read(plan_dir / "training-hashes.json")
    retry = read(plan_dir / "retry.json")
    study.initialize(data["test_n"])
    if study.evaluation_manifest(False) != data:
        print("This runner does not recreate the reference evaluation numerics.")
        return 2
    needed = dict.fromkeys(tuple(map(int, key.split("-")[:2])) for key in retry)
    out.mkdir(parents=True, exist_ok=True)
    for n, r in needed:
        rng = np.random.default_rng(study.seed_for(n, r, 1))
        train = np.column_stack(study.make_sample(rng, "M1", n, data["exponential_censor_rate"]))
        digest = hashlib.sha256(train.tobytes()).hexdigest()
        if digest != expected[f"{n}-{r}"]:
            print(f"This runner cannot reproduce the byte hash for n={n}, replicate={r}.")
            return 2
        np.save(out / f"train-{n}-{r}.npy", train, allow_pickle=False)
    np.savez_compressed(out / "test.npz", TEST=study.TEST, Q0=study.Q0, Q1=study.Q1, ORACLE=study.ORACLE, D0=study.D0)
    shutil.copy2(plan_dir / "manifest.json", out / "manifest.json")
    shutil.copy2(plan_dir / "training-hashes.json", out / "training-hashes.json")
    print(f"Froze {len(needed)} training samples with verified reference hashes.")
    return 0


def collect(parts, repaired, plan_dir, out):
    original = rows(parts)
    updates = rows(repaired)
    canonical = read(plan_dir / "manifest.json")
    expected_hashes = read(plan_dir / "training-hashes.json")
    retry = read(plan_dir / "retry.json")
    keys = set()
    for tag in retry:
        n, r, m = tag.split("-")
        keys.add((int(n), int(r), m))
    if set(updates) != keys:
        raise ValueError(f"Repair key coverage differs: {len(keys - set(updates))} missing, "
                         f"{len(set(updates) - keys)} extra")
    retained = out / "m1-verified"
    preserved = out / "superseded"
    for p in (retained / "checkpoints", retained / "fit_logs", preserved):
        p.mkdir(parents=True, exist_ok=True)
    write(retained / "manifest.json", canonical)
    write(preserved / "retry.json", retry)
    for key, (row, manifest, path) in (original | updates).items():
        n, r, m = key
        if manifest != canonical or (m != "Oracle" and row.get("train_sha256") != expected_hashes[f"{n}-{r}"]):
            raise ValueError(f"Invalid input data in retained fit {key}")
        shutil.copy2(path, retained / "checkpoints" / path.name)
        log = path.parents[1] / "fit_logs" / path.with_suffix(".log").name
        if log.is_file():
            shutil.copy2(log, retained / "fit_logs" / log.name)
        if key in updates and key in original:
            _, _, old_path = original[key]
            shutil.copy2(old_path, preserved / old_path.name)
            old_log = old_path.parents[1] / "fit_logs" / old_path.with_suffix(".log").name
            if old_log.is_file():
                shutil.copy2(old_log, preserved / old_log.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    required = {"plan": ("parts", "out"), "freeze": ("plan-dir", "out"),
                "collect": ("parts", "repaired", "plan-dir", "out")}
    for command, names in required.items():
        method = sub.add_parser(command)
        for name in names:
            method.add_argument("--" + name, type=Path, required=True)
    a = parser.parse_args()
    if a.command == "plan":
        plan(a.parts, a.out)
    elif a.command == "freeze":
        raise SystemExit(freeze(a.plan_dir, a.out))
    else:
        collect(a.parts, a.repaired, a.plan_dir, a.out)


if __name__ == "__main__":
    main()
