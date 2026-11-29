"""Create the manuscript-facing report from the unified experiment CSVs."""
import json
from pathlib import Path

import pandas as pd

LABEL = {"Oracle": "Oracle", "QQ": "本文 Q–Q", "ITR": "itrSurv", "DTR": "dtrSurv", "RSF": "CR-RSF-CIF"}
SIZES = [500, 1000, 2000, 4000, 8000]


def manuscript_report(out: Path):
    stats = pd.read_csv(out / "summary.csv").set_index(["n", "method"])
    rate = json.loads((out / "rate.json").read_text())
    raw = pd.read_csv(out / "replicates.csv")
    completed = int((raw.status != "PENDING").sum())
    failures = int((raw.status == "FAIL").sum())
    n_total = len(raw)
    q = stats.xs("QQ", level="method")
    first, last = (q.loc[n] for n in (500, 8000))
    all_qq = bool((q.OK == 500).all())
    complete = completed == n_total
    out_lines = ["# M1 下个体化治疗规则的联合价值与方法比较", ""]
    if not complete:
        out_lines += [f"阶段结果。当前归档了 {completed:,}/{n_total:,} 条计划记录（包括 Oracle 与拟合失败）。"
                      f"其中 {failures:,} 条拟合失败。比较方法的 500 次重复尚未齐备。"
                      "各图中的对照曲线仅表示当前有效拟合。", ""]
    elif failures:
        out_lines += [f"全部 {n_total:,} 条计划记录均已归档。其中 {failures:,} 条拟合失败。"
                      "主表汇总各方法成功的重复。净收益差使用本文规则与对应对照均成功的同次重复。", ""]
    out_lines += [
        "采用 V8 M1 机制，保留原协变量分布、随机治疗分配和原因别风险，"
        "沿用独立指数删失并将观测删失率校准为 20%。"
        "各样本量计划独立重复 500 次，每次拟合方法共享相同训练资料。"
        "各规则均在同一独立 100,000 人测试样本上，按真实条件分位数逐人取推荐治疗对应结局后求平均。"
        "总体中位数水平为 0.50，重点事件风险阈值为 0.10，评价窗为 36 个月，"
        "总体保护容忍量为 3 个月。",
        "Oracle 在各协变量取值下先排除总体分位数比该患者最佳总体分位数低逾 3 个月的治疗，"
        "在余下治疗中选择真实重点事件分位数最大者，"
        "并列时优先选总体分位数较大的治疗，再并列则选择治疗 0。"
        "本文规则对同一决策准则采用原因别 Cox 模型的估计量。",
        "",
        "表 1. 不同训练样本量下各规则的联合分位数价值，单位为月。"
        "V₀、V₁ 和 R_Q 汇报 Monte Carlo 均值，括号内为重复间标准差。"
        "有效次数为成功次数／500。R_Q 的尾部以各次重复自身的距离计算。",
        "",
        "| n | 规则 | 有效次数 | V₀ | V₁ | R_Q | R_Q 中位数 | R_Q 第90百分位 | R_Q 第95百分位 |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for n in SIZES:
        for m, label in LABEL.items():
            row = stats.loc[n, m]
            complete_group = row.PENDING == 0
            values = (f"{row[f'{k}_mean']:.3f} ({row[f'{k}_sd']:.3f})" if complete_group and row.OK else "—"
                      for k in ("V0", "V1", "RQ"))
            quantiles = (f"{row[f'RQ_{k}']:.3f}" if complete_group and row.OK else "—"
                         for k in ("median", "p90", "p95"))
            out_lines.append(f"| {n:,} | {label} | {int(row.OK)}/500 | " +
                             " | ".join([*values, *quantiles]) + " |")
    out_lines += ["", "## 结果分析", ""]
    if all_qq:
        medians = "、".join(f"{x:.2f}" for x in q.scaled_median)
        tails = "、".join(f"{x:.2f}" for x in q.scaled_p95)
        zero_count = int(q.RQ_zero.sum())
        out_lines += [
            f"联合价值随训练样本量增加而接近 Oracle。从 n=500 到 n=8000，"
            f"平均距离由 {first.RQ_mean:.3f} 月降至 {last.RQ_mean:.3f} 月，"
            f"中位数由 {first.RQ_median:.3f} 月降至 {last.RQ_median:.3f} 月。"
            f"重点事件价值由 {first.V1_mean:.3f} 月升至 {last.V1_mean:.3f} 月，"
            f"总体价值由 {first.V0_mean:.3f} 月降至 {last.V0_mean:.3f} 月。"
            "两个方向的变化表明，学习规则随样本量增加逐步实现 Oracle 的两类结局取舍。"
            "总体价值在较小样本时较高，仍需结合重点价值和联合距离解读。",
            "",
            f"以五档正中位数拟合的经验指数为 {rate['median_loglog_gamma']:.3f}。"
            f"本文规则的逐次距离中有 {zero_count:,} 条为零，"
            f"斜率使用的样本量为 {'、'.join(map(str, rate['usable_sample_sizes']))}。"
            f"按训练样本量递增排列，标准化距离的中位数为 {medians}，第 95 百分位数为 {tails}。",
            "",
        ]
        gamma = rate["median_loglog_gamma"]
        if gamma < .5 and last.scaled_p95 > 1.5 * first.scaled_p95:
            out_lines += ["这一样本量区间内，中位数下降慢于根号 n 参考线，标准化尾部仍在扩大。"
                          "模拟尚未给出标准化经验分布稳定的证据。当前结果不决定更大样本下的渐近阶。", ""]
    last_methods = stats.xs(8000, level="n")
    comparators = ("ITR", "DTR", "RSF")
    objectives = {
        "ITR": "相对 RMET 保护下减少重点 CIF 积分",
        "DTR": "最大化 36 个月限制平均无事件时间",
        "RSF": "最小化 36 个月重点事件 CIF",
    }
    if all(last_methods.loc[m, "PENDING"] == 0 and last_methods.loc[m, "OK"] > 0 for m in comparators):
        comparisons = []
        for m in comparators:
            row = last_methods.loc[m]
            comparisons.append(f"{LABEL[m]}采用{objectives[m]}，与本文相比，"
                               f"其总体和重点分位数价值差分别为 "
                               f"{row.V0_mean - last.V0_mean:+.3f}、{row.V1_mean - last.V1_mean:+.3f} 月，"
                               f"联合距离中位数为 {row.RQ_median:.3f} 月。")
        out_lines += ["在 n=8000 时，" + "".join(comparisons) +
                      "积分或固定时点的准则对风险随时间的变化赋予不同权重，"
                      "即使总体结局相近，重点风险达到 10% 的时间也可能不同。"
                      "本实验中的各规则同时具有不同的拟合程序，无法单独识别决策目标的影响。", ""]
    elif not complete:
        out_lines += ["对照拟合仍在执行，现有重复数不足以评价比较方法的联合价值随样本量变化，"
                      "也不足以将实际差异归因于决策目标。", ""]
    out_lines += [
        "净收益按预设的 0、0.05、…、2.00 权重计算。"
        "w=0 时只计重点分位数收益，权重每增加 1，"
        "平均净收益就减少一个平均总体分位数代价的数值。"
        "两规则的平均收益差决定净收益差的截距，平均代价差的相反数决定其斜率。",
        "",
    ]
    if last.OK == 500:
        oracle = last_methods.loc["Oracle"]
        dc, dg = last.CQ_mean - oracle.CQ_mean, last.GQ_mean - oracle.GQ_mean
        out_lines += [f"在 n=8000 时，本文规则的平均总体分位数代价为 {last.CQ_mean:.3f} 月，"
                      f"重点分位数收益为 {last.GQ_mean:.3f} 月。相较 Oracle，代价差为 {dc:+.3f} 月，"
                      f"收益差为 {dg:+.3f} 月。本文与 Oracle 的净收益差在 w=0、2 "
                      f"处分别为 {dg:+.3f} 月和 {dg - 2*dc:+.3f} 月。净收益差随权重线性变化。", ""]
    paired = out / "qnb_paired_n8000.csv"
    if paired.exists() and all(last_methods.loc[m, "PENDING"] == 0 for m in comparators):
        paired_data = pd.read_csv(paired)
        for m in comparators:
            data = paired_data[paired_data.comparator == m]
            if data.empty:
                continue
            favored = data.loc[data.delta_QNB > 0, "weight"].to_numpy()
            weight_range = f"{favored[0]:.2f} 至 {favored[-1]:.2f}" if len(favored) else "无"
            row = data.iloc[0]
            out_lines += [f"与 {LABEL[m]} 的 {int(row.paired_n)} 个完整配对中，"
                          f"本文平均收益差为 {row.delta_G:+.3f} 月，代价差为 {row.delta_C:+.3f} 月，"
                          f"在 w=0、2 处的平均净收益差分别为 {data.iloc[0].delta_QNB:+.3f}、"
                          f"{data.iloc[-1].delta_QNB:+.3f} 月。"
                          f"在预设网格上本文平均净收益较高的权重范围为 {weight_range}。", ""]
    out_lines += [
        "[图 1. 联合分位数价值距离的双对数曲线](figure1_convergence.pdf) · [SVG](figure1_convergence.svg)",
        "",
        "[图 2. 本文规则的标准化联合分位数价值距离](figure2_standardized.pdf) · [SVG](figure2_standardized.svg)",
        "",
        "[图 3. n=8000 时的分位数净收益](figure3_net_benefit.pdf) · [SVG](figure3_net_benefit.svg)",
        "",
        "逐次拟合状态及错误记录见 [原始结果](replicates.csv.gz)。"
        "所有结果针对这一机制和固定的风险水平、时间窗及容忍量。",
    ]
    (out / "REPORT.md").write_text("\n".join(out_lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    import sys
    manuscript_report(Path(sys.argv[1]))
