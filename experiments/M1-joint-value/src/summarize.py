"""Summarize the frozen manifest and regenerate the three manuscript figures."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from report import manuscript_report

METHODS = ("Oracle", "QQ", "ITR", "DTR", "RSF")
LABEL = dict(Oracle="Oracle", QQ="Two-stage Q–Q", ITR="itrSurv",
             DTR="dtrSurv", RSF="CR-RSF-CIF")
COLOR = dict(Oracle="#555555", QQ="#0072B2", ITR="#D55E00",
             DTR="#009E73", RSF="#CC79A7")
MARK = dict(QQ="o", ITR="s", DTR="^", RSF="D")
SIZES = (500, 1000, 2000, 4000, 8000)
WEIGHTS = np.arange(41) / 20


def summarize(in_dirs, out, allow_partial=False):
    manifests = [json.loads((d / "manifest.json").read_text()) for d in in_dirs]
    oracle = manifests[0]
    if any(m != oracle for m in manifests) or oracle["test_n"] < 100_000 or oracle["smoke"]:
        raise ValueError("Checkpoints must come from one full test-population manifest")
    rows = {}
    for folder in in_dirs:
        for path in sorted((folder / "checkpoints").glob("*.json")):
            data = json.loads(path.read_text())
            key = tuple(data[k] for k in ("n", "rep", "method"))
            if data["status"] not in ("OK", "FAIL"):
                raise ValueError(f"Invalid checkpoint status for {key}")
            if data["status"] == "OK" and data["method"] != "Oracle" and not data.get("train_sha256"):
                raise ValueError(f"Successful fit is missing its training hash for {key}")
            if key in rows and data != rows[key]:
                raise ValueError(f"Conflicting checkpoint {key}")
            rows[key] = data
    keys = [(n, rep, m) for n in SIZES for rep in range(1, 501) for m in METHODS]
    if not allow_partial and set(keys) - rows.keys():
        raise ValueError(f"{len(set(keys) - rows.keys())} expected checkpoints missing")
    assert rows.keys() <= set(keys)
    df = pd.DataFrame(rows.get((n, rep, m), dict(n=n, rep=rep, method=m, status="PENDING"))
                      for n, rep, m in keys)
    data_hashes = df.groupby(["n", "rep"]).train_sha256.nunique()
    if (data_hashes > 1).any():
        raise ValueError(f"Different training data for {list(data_hashes[data_hashes > 1].index)[:5]}")
    if not allow_partial and (data_hashes == 0).any():
        raise ValueError("A planned training replicate has no data hash from any fitted method")
    df["sqrt_n_RQ"] = df["RQ"] * np.sqrt(df["n"])
    ok = df[df.status == "OK"].copy()
    np.testing.assert_allclose(ok.CQ, oracle["baseline"]["V0"] - ok.V0, atol=1e-12)
    np.testing.assert_allclose(ok.GQ, ok.V1 - oracle["baseline"]["V1"], atol=1e-12)
    np.testing.assert_allclose(ok.RQ, np.hypot(ok.V0 - oracle["V0_oracle"],
                                             ok.V1 - oracle["V1_oracle"]), atol=1e-12)
    assert (ok.CQ >= -1e-12).all()
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(oracle, indent=2) + "\n")
    df.to_csv(out / "replicates.csv", index=False, float_format="%.15g")
    group = ok.groupby(["n", "method"])
    indicators = group.agg(
        valid=("RQ", "size"), V0_mean=("V0", "mean"), V0_sd=("V0", "std"),
        V1_mean=("V1", "mean"), V1_sd=("V1", "std"), RQ_mean=("RQ", "mean"),
        RQ_sd=("RQ", "std"), RQ_median=("RQ", "median"),
        RQ_p90=("RQ", lambda s: s.quantile(.90)), RQ_p95=("RQ", lambda s: s.quantile(.95)),
        RQ_zero=("RQ", lambda s: (s == 0).sum()),
        scaled_median=("sqrt_n_RQ", "median"), scaled_p90=("sqrt_n_RQ", lambda s: s.quantile(.90)),
        scaled_p95=("sqrt_n_RQ", lambda s: s.quantile(.95)),
        CQ_mean=("CQ", "mean"), GQ_mean=("GQ", "mean"))
    counts = df.groupby(["n", "method", "status"]).size().unstack(fill_value=0)
    indicators = counts.reindex(columns=["OK", "FAIL", "PENDING"], fill_value=0).join(indicators)
    indicators = indicators.reindex(pd.MultiIndex.from_product([SIZES, METHODS], names=["n", "method"]))
    indicators.to_csv(out / "summary.csv", float_format="%.12g")

    qnb = ok[["n", "rep", "method", "CQ", "GQ"]].merge(pd.DataFrame({"weight": WEIGHTS}), how="cross")
    qnb["QNB"] = qnb.GQ - qnb.weight * qnb.CQ
    qnb.groupby(["n", "method", "weight"]).QNB.agg(["size", "mean", "std"]).to_csv(
        out / "qnb_summary.csv", float_format="%.12g")
    values_8000 = ok[ok.n == 8000].pivot(index="rep", columns="method", values=["CQ", "GQ"])
    paired = []
    for m in ("Oracle", "ITR", "DTR", "RSF"):
        if values_8000.empty or not {"QQ", m} <= set(values_8000["CQ"].columns):
            continue
        complete = values_8000.loc[:, pd.IndexSlice[["CQ", "GQ"], ["QQ", m]]].dropna()
        if complete.empty:
            continue
        dc = complete[("CQ", "QQ")] - complete[("CQ", m)]
        dg = complete[("GQ", "QQ")] - complete[("GQ", m)]
        for w in WEIGHTS:
            diff = dg - w * dc
            paired.append(dict(comparator=m, weight=w, paired_n=len(diff), delta_G=dg.mean(),
                               delta_C=dc.mean(), delta_QNB=diff.mean(),
                               mcse=diff.std(ddof=1) / np.sqrt(len(diff))))
    if paired:
        pd.DataFrame(paired).to_csv(out / "qnb_paired_n8000.csv", index=False, float_format="%.12g")
    make_figures(indicators.reset_index(), ok, qnb, out, bool((df.status == "PENDING").any()))
    manuscript_report(out)


def make_figures(summary, ok, qnb, out, partial):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "svg.fonttype": "none", "pdf.fonttype": 42,
                         "axes.labelsize": 9, "legend.frameon": False})

    def finish(fig, basename):
        if partial:
            fig.text(.98, .015, "Incomplete run", ha="right", fontsize=7, color=".45")
        for ext in ("pdf", "svg"):
            fig.savefig(out / f"{basename}.{ext}", bbox_inches="tight")
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.6, 3.55), layout="constrained")
    for m in METHODS[1:]:
        g = summary[summary.method == m].sort_values("n")
        has_zero = (g.RQ_median == 0).any()
        positive = g.RQ_median.where(g.RQ_median > 0)
        if positive.notna().any():
            ax.plot(g.n, positive, color=COLOR[m], marker=MARK[m], linewidth=1.5,
                    markersize=5, label=LABEL[m] + (" (zero omitted)" if has_zero else ""))
    qq = summary[summary.method == "QQ"].sort_values("n")
    positive = qq.loc[qq.RQ_median > 0]
    gamma = None
    if len(positive) >= 2:
        gamma = -float(np.polyfit(np.log(positive.n), np.log(positive.RQ_median), 1)[0])
        anchor = positive.iloc[0]
        ax.plot(SIZES, anchor.RQ_median * (anchor.n / np.array(SIZES))**.5, linestyle="--",
                linewidth=1.05, color=".33", label=r"$n^{-1/2}$ reference")
    ax.set(xscale="log", yscale="log", xlabel="Training sample size", ylabel=r"Median $R_Q$ (months)")
    ax.set_xticks(SIZES, [f"{n:,}" for n in SIZES])
    ax.grid(axis="y", alpha=.18)
    ax.legend(ncols=2)
    ax.text(.02, .02, r"Oracle: $R_Q=0$ (outside log scale)", transform=ax.transAxes, fontsize=7)
    finish(fig, "figure1_convergence")

    fig, ax = plt.subplots(figsize=(5.6, 3.55), layout="constrained")
    series = [ok.loc[(ok.method == "QQ") & (ok.n == n), "sqrt_n_RQ"].to_numpy() for n in SIZES]
    available = [(i + 1, x) for i, x in enumerate(series) if len(x)]
    if available:
        positions, values = zip(*available)
        ax.boxplot(values, positions=positions, widths=.58, patch_artist=True,
                         boxprops={"facecolor": "#D9EAF5", "edgecolor": COLOR["QQ"]},
                         medianprops={"color": "#00395D", "linewidth": 1.55},
                         flierprops={"marker": ".", "markersize": 3, "alpha": .45})
        ax.scatter(positions, [np.quantile(x, .95) for x in values],
                   marker="D", s=16, color="#D55E00", label="95th percentile", zorder=3)
        ax.legend()
    ax.set(xticks=np.arange(1, 6), xticklabels=[f"{n:,}" for n in SIZES],
           xlabel="Training sample size", ylabel=r"$\sqrt{n}\,R_Q$ (months)")
    ax.grid(axis="y", alpha=.18)
    finish(fig, "figure2_standardized")

    fig, ax = plt.subplots(figsize=(5.6, 3.55), layout="constrained")
    for m in METHODS:
        curve = qnb.loc[(qnb.method == m) & (qnb.n == 8000)].groupby("weight").QNB.mean()
        if len(curve):
            ax.plot(curve.index, curve.values, color=COLOR[m], label=LABEL[m],
                    linestyle="--" if m == "Oracle" else "-", linewidth=1.55)
    ax.axhline(0, color=".65", linewidth=.75, zorder=0)
    ax.set(xlim=(0, 2), xlabel=r"Overall quantile cost weight $w$", ylabel=r"Mean $\mathrm{QNB}_w$ (months)")
    ax.legend(ncols=2)
    finish(fig, "figure3_net_benefit")
    (out / "rate.json").write_text(json.dumps({"median_loglog_gamma": gamma,
                                               "usable_sample_sizes": positive.n.tolist(),
                                               "zero_median_sample_sizes": qq.loc[qq.RQ_median == 0, "n"].tolist(),
                                               "partial": partial}, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    summarize(args.inputs, args.out, args.allow_partial)
