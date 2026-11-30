"""Summarize only the aggregate per-repeat records produced by study.py."""
import argparse
import json
from pathlib import Path
from statistics import fmean, stdev

METHODS = ["QQ", "ITR", "DTR", "RSF"]
GROUPS = ["all", "0_1", "0_2", "0_3", "1_1", "1_2", "1_3"]


def average(values):
    return {"mean": fmean(values), "split_sd": stdev(values) if len(values) > 1 else None}


def collect(root, first, last):
    required = set(range(first, last + 1))
    expected = "f7814a1128bff250bd8890a09d0dfeb80557803dfc6b04b32794d4b830e91d3c"
    records = [json.loads(p.read_text(encoding="utf8")) for p in sorted(root.rglob("repeat-*.json"))]
    keys = [r["repeat"] for r in records]
    if len(set(keys)) != len(keys) or not set(keys).issubset(required):
        raise ValueError("Conflicting assigned repeat indices")
    if any(r["source_sha256"] != expected for r in records):
        raise ValueError("Conflicting CIBMTR release")
    ok = [r for r in records if r["ok"]]
    fail = [{"repeat": r["repeat"], "folds": r["failures"]} for r in records if not r["ok"]]
    result = {"intended": len(required), "complete": len(ok), "source_sha256": expected,
              "failed": fail, "missing": sorted(required - set(keys)),
              "completed_repeats": sorted(r["repeat"] for r in ok)}
    if not ok:
        return result
    signatures = [r["fold_signature"] for r in ok]
    if len(set(signatures)) != len(signatures) or any(sum(r["fold_sizes"]) != 2266 for r in ok):
        raise ValueError("Degenerate partition repetition or incomplete fold coverage")
    if any([a["method"] for a in r["overall"]] != METHODS for r in ok):
        raise ValueError("Unmatched method coverage")

    result["overall"] = {}
    for i, m in enumerate(METHODS):
        keys = [k for k in ok[0]["overall"][i] if k != "method"]
        result["overall"][m] = {k: average([r["overall"][i][k] for r in ok]) for k in keys}
    result["groups"] = []
    group_size = {}
    for i, m in enumerate(METHODS[1:]):
        for j, group in enumerate(GROUPS):
            rows = [r["groups"][len(GROUPS) * i + j] for r in ok]
            n = rows[0]["n"]
            if any(x["group"] != group or x["method"] != m or x["n"] != n or
                   x["different"] != x["up"] + x["down"] for x in rows):
                raise ValueError("Inconsistent paired subgroup cells")
            if group_size.setdefault(group, n) != n:
                raise ValueError("Inconsistent common subgroup denominator")
            delta = []
            for dirn in range(3):
                used = [x["differences"][dirn] for x in rows if x["differences"][dirn] is not None]
                delta.append({"eligible_repeats": len(used),
                              "q0_q1_rmet_cif1": [fmean(c) for c in zip(*used)] if used else None})
            counts = {k: average([x[k] / n for x in rows])
                      for k in ("up", "down", "different", "qq_inside_other_outside")}
            result["groups"].append({"method": m, "group": group, "n": n, **counts, "differences": delta})
    if group_size["all"] != 2266 or sum(group_size[g] for g in GROUPS[1:]) != 2266:
        raise ValueError("Incomplete subgroup partition")
    result["max_probability_error"] = max(r["mass_error"] for r in ok)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--first", type=int, required=True)
    p.add_argument("--last", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    out = collect(a.input, a.first, a.last)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n", encoding="utf8")
    print(json.dumps({k: v for k, v in out.items() if k != "groups"}, allow_nan=False))


if __name__ == "__main__":
    main()
