# M1 联合价值收敛与逐次诊断

核验日期 2026 年 11 月 30 日（北京时间）。本轮沿用 V8 M1、五个样本量和每档 500 次计划，删失目标 20%，共同独立测试总体 100,000 人。决策参数为 $p_0=.50,p_1=.10,L=36$ 月、$\delta=3$ 月，评价仍为 $R_Q$ 和分位数净收益 QNB。新增计算只复现六个既有的 $n=8000$ Q–Q 重复及核对已经产出的对照检查点。

**逐次诊断的结论。** 六个典型或右尾重复的训练输入均逐位重建，原生 Python 的 $V_0,V_1,R_Q,C_Q,G_Q$ 与归档逐项完全一致。三个右尾重复中，总体可行集合变化贡献重点价值损失的约 99.7%、99.6%、100%。这为独立审查提出的有限样本资格误排解释提供了逐患者证据。对照已核验和归档 4,962 个成功键，仍缺 2,538 个成功键。

## 1. 正式发布档与本次配对归档

**实验分支的正式发布档。** 冻结提交为 `30fedaf0a554cad85aab0b2d36e3292ac92565c6`。原 `replicates.csv.gz` 的 Git blob 为 `6dd7d4685d5a4c203299d2f00ca620ae1bc3ac3f`。12,500 个唯一计划键中，5,094 条成功、15 条失败、7,391 条待归档。Oracle 和 Q–Q 各 2,500 条成功。发布档中 itrSurv、dtrSurv、CR-RSF-CIF 分别成功 16、55、23 条，失败 9、2、4 条。该档的 5,109 条包含成功与失败。 [冻结实验目录](https://github.com/1492770335-art/12121/tree/30fedaf0a554cad85aab0b2d36e3292ac92565c6/experiments/M1-joint-value)

**本轮保存的检查点快照。** 原拟合运行 `46231771419` 在北京时间 13:45 的补档核验时仍显示执行中。首次独立读取 `46345362391` 的下载步骤遗漏了原 Q–Q 分片。改用分页 REST 后，`46359086747` 成功读取 191 件实验产物，以原 Q–Q 清单和 2,500 个基准训练哈希逐键核对。首批 10,737 个合格键长期保存于 `98cdcc4fa88c2cf98703a80d9782b68fc904ea3b`，包括 9,961 条成功和 776 条失败。本轮已解压 Git 归档并核验唯一键。随后新到达的 `m1-ITR-8000-391` 分片只含四条逐次记录，均通过清单和训练哈希核验，其中 1 条成功、3 条失败。新分片保存在独立补档 `4875a09d911627d27e8fc14cd9fff79f3f7e0b1f`。两个快照按唯一键合计如下。 [原拟合运行](https://github.com/1492770335-art/12121/actions/runs/46231771419) · [分页验证](https://github.com/1492770335-art/12121/actions/runs/46359086747) · [首批长期快照](https://github.com/1492770335-art/12121/tree/98cdcc4fa88c2cf98703a80d9782b68fc904ea3b/m1_verified_snapshot/20261130T052218Z) · [补档](https://github.com/1492770335-art/12121/tree/4875a09d911627d27e8fc14cd9fff79f3f7e0b1f/m1_manifest_review)

| $n$ | dtrSurv 成功／读取 | CR-RSF-CIF 成功／读取 | itrSurv 成功／读取 | 五方法同时成功的重复数 |
|---:|---:|---:|---:|---:|
| 500 | 500／500 | 400／500 | 145／500 | 118 |
| 1,000 | 450／500 | 450／500 | 246／500 | 189 |
| 2,000 | 450／500 | 350／500 | 196／450 | 142 |
| 4,000 | 350／500 | 400／400 | 134／446 | 78 |
| 8,000 | 450／500 | 400／500 | 41／122 | 30 |
| 合计 | 2,200／2,500 | 2,000／2,400 | 762／2,018 | 557 |

共读取 11,918 个唯一计划键，10,741 条纳入归档，其中 9,962 条成功、779 条训练输入匹配但拟合失败。Oracle 和 Q–Q 各 2,500 条成功。对照成功 **4,962／7,500**，剩余的 **2,538** 条成功缺口由 779 条配对失败、1,177 条排除、582 个未读取到的键组成。779 条失败全来自 itrSurv，检查点有 772 条标记 R 退出码 1、7 条标记退出码 −11。退出码描述运行结果，具体模型或资源原因须对应原拟合日志。下载集中另有 253 条失败包含在排除项内，因此已观察到的失败总数为 1,032。Oracle 不使用训练样本，仅按同一清单和计划键核验。

**排除的具体原因。** 再核验 35 个拒收分片，测试协变量哈希、删失率和设计字段均相同。差异字段只有历史删失率 `historical_observed_censoring`（0.138982563327177 与 0.13898256332717704）和 `oracle.CQ`（1.0780351282178684 与 1.0780351282178686）的浮点末位。进一步直接比较每个键的训练哈希，1,177 条排除记录全部与 Q–Q 基准不同，包括 924 条原状态成功和 253 条原状态失败。故只放宽清单的浮点比较不会增加可承认的成对记录。清单通过后无额外的训练哈希不符项。 [分片字段与逐键训练哈希核验](https://github.com/1492770335-art/12121/blob/93248a7764f3405a128682d1af52c63930d160d9/m1_manifest_review/manifest-field-audit.json)

原运行有五个明确在 R 安装阶段停止的作业，拟合步骤均未开始，所对应的 170 个预定键分别为 $n=4{,}000$ 两段 RSF（101–150、451–500）、$n=2{,}000$ 两段 ITR（51–75、76–100）及 $n=4{,}000$ 一段 ITR（361–380）。这是运行层记录。绿色作业仍可能包含逐次拟合失败或不配对输入。此前取消的首轮仅保留 Q–Q 产物，没有可补充的对照记录。恢复继续以原 Oracle／Q–Q 清单和原训练哈希为准。完成相同输入与重复覆盖核验后，才能提交原计划的最终跨方法比较。 [取消的首轮](https://github.com/1492770335-art/12121/actions/runs/46231478785)

## 2. 样本选择、复现方法与证据等级

在任一重新拟合前，按归档 $R_Q$ 从小到大排序，距离并列时以重复号排序。选第 125、250、375 位作为典型重复，第 475、490 和 500 位作为右尾或极端重复。重复号依次为 342、414、314、205、384、149。此选择用于核验归因，并非代表全部右尾的随机样本。

在本地 Windows 运行时不可用后，使用 V8 数值重放。按冻结源码采用种子序列 `[2026112901, 0]` 及 `[2026112901, 1, 8000, rep]`，依据 NumPy 2.3.5 的 SeedSequence、PCG64 和 exponential 取样实现，复现独立测试总体和训练随机流。按原分段指数危险、完整随访拟合、原因别 Cox 偏似然、Breslow 增量、指数 CIF 递推、首次跳点反演和并列规则逐患者计算。两臂的时间以年完成比较，得分换算到月。对单调区间填充逐层抽查直接反演，抽查一致。

- **逐位核验。** 共同测试协变量数组的 SHA-256 为 `5eb77b59c91de886a9eba7e3556e668ee065c0191c444e495e900dc770a930c8`，与发布清单完全相同。
- **数值复现。** 六次重放的观测删失比例均与逐次档相同。其最终 $V_0,V_1,R_Q$ 和原档分别比较，所有差值绝对值小于 $2.3\times10^{-13}$ 月。分解向量回加差不超过 $2.3\times10^{-15}$ 月。真 Oracle 的两项价值同样数值匹配。
- **逐位重建训练输入。** 第一次 V8 重放使用通用指数函数，训练 SHA-256 与原档不同。在 V8 中复现 NumPy 2.3.5 使用的 Intel SVML AVX-512 指数路径后，六份训练 SHA-256 全部与原档相同，数值分解逐项保持一致。 [冻结生成与拟合源码](https://github.com/1492770335-art/12121/tree/30fedaf0a554cad85aab0b2d36e3292ac92565c6/experiments/M1-joint-value/src) · [NumPy 2.3.5](https://github.com/numpy/numpy/tree/v2.3.5/numpy/random) · [SVML 指数实现](https://github.com/numpy/SVML/blob/3a713b13018325451c1b939d3914ceff5ec68e19/linux/avx512/svml_z0_exp_d_ha.s)

Linux x86-64 作业使用原项目 Python 依赖及源码，六份训练与共同测试哈希完全匹配。五项评分按归档完整精度相减均为零。另一原生作业重新构造两臂的估计分位数矩阵，逐人所得推荐与原评分入口完全一致。分解向量、截断人数和零容差敏感性检查与 V8 重放一致。原发布档未提供已保存的逐人预测向量，本次使用哈希匹配训练输入重新拟合。 [六例原生复核](https://github.com/1492770335-art/12121/tree/98cdcc4fa88c2cf98703a80d9782b68fc904ea3b/m1_verified_snapshot/20261130T052218Z/python-replay.json) · [原生逐人分解](https://github.com/1492770335-art/12121/blob/93248a7764f3405a128682d1af52c63930d160d9/m1_manifest_review/native-decomposition.json)

<details>
<summary>六次训练数组哈希与第一次通用指数重放</summary>

| 重复 | 原归档（与最终 V8、原生 Python 相同） | 第一次通用指数重放 |
|---:|---|---|
| 342 | `b3ffaa904d05340f2b725b60f21d1992b6f0b8660d0f740827dee9f51bc5235a` | `fb30528d715691e4d585c028f075c2deb5f2dbeb656fb5083b5c45936cdb3a73` |
| 414 | `1e3f3281d59ba359736b495104ec84988dcf643a14ce56909f1b9107455fdc07` | `0647e64672a37812f8ab6b66920445e4d7df504389be05acdc070a0add11e63c` |
| 314 | `5ffc05317dabd63a7237ff9e9931ca908e6f3641b9eb7207d4c3c3bf5aa074fb` | `0dc201f0ef444845227ddf72fe81b2c6fa532e67350a93733c4b78d43bcfa04e` |
| 205 | `f42b1795173fbe4c7385d2cc3012cda996a427c41f5bcfb823800bff9bb3e60c` | `7f66f3131c1b6c3baf99c0e60f309fdaa72ca6db5dfb4663323d10a624d499ca` |
| 384 | `790fb0bdfa41c6d4d6527e839673a1d38845d2725a8dc717a752967d15247b10` | `1df61cebe24c07989e7392f0080f153a4ecbb6ebe6fa59c79538ee865ae5766d` |
| 149 | `960175639fce185ffc953a8e70b5b43f3345391caaab6fa57e491c6075fbacba` | `6d35f1a954b7e84c2b5495502bfdad84f00584e3dc06be67a8fc1f8ff71b7a79` |

</details>

## 3. 可行集、重点排序、截断与并列的精确加法分解

以下价值统一使用真实条件分位数，在相同 100,000 人测试总体上评价。向量方向同第四章，$\Delta=V_Q(d_\delta^*)-V_Q(\widehat d)$。构造三个中间比较。

1. $d_G$ 在估计可行集合中，用真重点分位数择优，重点并列用真总体分位数及标签。这一步更换候选资格。
2. $d_S$ 在同一个估计可行集合中改用估计重点分位数，并继续使用真总体分位数解决重点并列。这一步更换重点排序。
3. $\widehat d$ 在同一集合中用估计总体分位数替换并列时的真总体分位数。浮点容差和最后固定标签采用原程序约定。

因此精确有

```math
\Delta=\{V_Q(d_\delta^*)-V_Q(d_G)\}+
        \{V_Q(d_G)-V_Q(d_S)\}+
        \{V_Q(d_S)-V_Q(\widehat d)\}.
```

三项是有符号向量，需先加和再取范数。每项按训练规则实际选择逐患者积分。在第一项内检查是否有任一总体估计分位数取 36 月。在第二项内以估计候选中的重点分位数有无取 36 月分层，并同时记录资格正确但仅排序改变的推荐。第三项检查总体优先的并列处理。此外用零容差代替原 `1e-12` 年作数值敏感性检查。此分解依赖明确的干预次序，含多个误差的情形可交互。它回答本次重放中先更换资格、再更换排序的实际价值变化。

| 距离排序 | 重复 | 归档 $R_Q$ | 合计 $(\Delta_0,\Delta_1)$ | 可行集项 | 排序项 | 更换可行集后改判人数 | 治疗 1 的重点估计取 36 月人数 |
|---:|---:|---:|---|---|---|---:|---:|
| 125 | 342 | 0.103430 | (-0.103140, 0.007738) | (-0.103140, 0.007738) | (0.000000, 0.000000) | 4,110 | 4,668 |
| 250 | 414 | 0.215651 | (-0.208431, 0.055334) | (-0.190993, 0.054891) | (-0.017438, 0.000442) | 6,918 | 0 |
| 375 | 314 | 0.351620 | (0.351491, -0.009552) | (0.185230, -0.015325) | (0.166261, 0.005773) | 6,986 | 0 |
| 475 | 205 | 1.285482 | (-0.340602, 1.239538) | (-0.438491, 1.235935) | (0.097889, 0.003603) | 21,770 | 0 |
| 490 | 384 | 1.691330 | (-0.733797, 1.523857) | (-0.861319, 1.518195) | (0.127523, 0.005662) | 39,149 | 0 |
| 500 | 149 | 1.805843 | (-0.965387, 1.526138) | (-0.965387, 1.526138) | (0.000000, 0.000000) | 43,396 | 0 |

六次均未发生总体分位数截断。仅重复 342 的治疗 1 有 4,668 人重点估计取 36 月，该次第二步零人换推荐，因此此截断在上述路径上的排序贡献为零。六次估计总体分位数用于处理重点并列的贡献都是零。原容差与精确比较没有改变任何推荐。三种核验针对实际重放数据，无法由此排除其余 494 次的其他有限样本因素。

### 右尾主要来自资格误排的证据

- **重复 205。** 单换可行集合有 21,770 人改判，全部为 $Z_2=1$ 层内 Oracle 治疗被排除。重点损失 1.235935 月，排序另损失 0.003603 月。总体分位数因排除而提高 0.438491 月，排序回吐 0.097889 月。
- **重复 384。** $Z_2=1$ 的 39,149 名 Oracle 治疗 1 推荐者全部因资格变化换为 0，重点损失 1.518195 月。排序另损失 0.005662 月，且对总体分量的作用与资格误排相反。
- **重复 149。** 单换资格产生 43,396 个改判，39,149 个在 $Z_2=1$，其余 4,247 个在 $Z_2=0$。两层重点损失分别为 1.518195 和 0.007944 月。重点排序没有再造成改判。

$Z_2=1$ 在真实活跃约束根处的重点优势约 0.522 月；上列误排的患者中，真实重点分位数差最高约 12.811 月。三个右尾重复在该层的平均估计 $D$ 相对真实 $D$ 分别增大 0.596、0.912 和 1.337 月，均基于整层积分。误排进入离边界较远且重点优势大的区间，用边界处的小价值差代表整段损失会严重低估右尾。此证据直接连接估计资格、逐患者改判与价值后果。典型重复 314 另显示排序可使总体分量改变 0.166261 月，同时重点影响仅 0.005773 月，符合第四章两分量误差界的不同结构。

## 4. 保留的总体收敛结果

### M1 与第四章假设

冻结机制的两原因治疗危险比分别为 $.6\exp(.65Z_1)$ 与 $2\exp(.25(2Z_2-1))$，两段共用相应治疗危险比。固定维 Cox 设计包含相应交互。$Z_1$ 在 $[-1,1]$ 上均匀，$Z_2$ 分为两层，治疗和指数删失独立，至 36 月的在险概率有正下界。两原因危险在紧支持上有正下界和有限上界，保证窗口内两 CIF 在阈值附近的统一穿越。冻结真曲线的全支持保守下界为 $F_0(36)>0.7018$、$F_1(36)>0.1101$，真分位数均在窗内。总体保护水平集在两层的根约为 $.806015,.556644$，真双可行域内的重点排序根约为 $.793929$。根处相应导数非零，故 $\alpha=\beta=1$，真重点并列加权项 $T_n=0$。完整随访的 Cox 信息可由固定初段给出正下界。第四章上界对应精确比较，本轮六例确认 $10^{-12}$ 年的容差没有改变其推荐。 [根定位与薄带核验](https://github.com/1492770335-art/12121/blob/623866107721098e069c2dc8a05e3f52ee372d5e/RESEARCH_PROGRESS_AND_INDEPENDENT_AUDIT.md#3-m1-的理论假设逐项检查)

| 训练量 | 归档成功 | $R_Q$ 均值（月） | 中位数（月） | $\sqrt n R_Q$ 中位数 | $\sqrt n R_Q$ 第 95 百分位 |
|---:|---:|---:|---:|---:|---:|
| 500 | 500 | .947 | .586 | 13.09 | 58.48 |
| 1,000 | 500 | .745 | .551 | 17.41 | 59.02 |
| 2,000 | 500 | .539 | .343 | 15.34 | 77.01 |
| 4,000 | 500 | .421 | .277 | 17.52 | 105.75 |
| 8,000 | 500 | .314 | .216 | 19.30 | 115.11 |

五档中位数的对数回归指数仍为 **0.387120**。理论曲线中的 $O_p(n^{-1/2})$ 是联合人口价值距离的概率上界。固定测试总体的经验五档距离下降与该上界相容，标准化右尾未表现出分布稳定。既有独立审查按 M1 的局部 Cox 协方差得到一阶参考第 95 百分位约 47.77。该参考与 $n=8000$ 的 115.11 有明显差距。新做的逐次诊断支持其有限样本机制解释，保留原经验指数及尾部结果。

分位数净收益继续按同一总体最优基线和 $G_Q-wC_Q$ 计算。不同目标的对照只有完整配对后才给比较。在同一 DGP 下 $n=8000$ 已归档的 Q–Q 相对于 Oracle 的 QNB 差为 $-.14404+.043995w$ 月，使用原预设的权重范围。

## 5. 复现依据与边界

数值重放各步的最小核查单元为一个固定的 $(8000,\mathrm{rep})$ 和同一个测试数组。训练模拟使用原始连续时间和事件编码，排序采用观测时间从大到小的 Breslow 风险集，估计规则在事件时点阶梯函数上反演。给定从同一拟合取得的真实和估计分位数矩阵，分解可以由以下最小程序重算。数组列依次为治疗 0、1，时间为年。

```python
import numpy as np

def components(q0, q1, h0, h1):
    eps, delta = 1e-12, .25

    def candidates(overall):
        return overall >= overall.max(axis=1, keepdims=True) - delta - eps

    def pick(allowed, priority, overall):
        best = np.max(np.where(allowed, priority, -np.inf), axis=1, keepdims=True)
        tied = allowed & (priority >= best - eps)
        best_overall = np.max(np.where(tied, overall, -np.inf), axis=1, keepdims=True)
        tied &= overall >= best_overall - eps
        return (tied[:, 1] & ~tied[:, 0]).astype(int)

    truth = candidates(q0)
    fitted = candidates(h0)
    on_truth = pick(truth, q1, q0)
    gate_only = pick(fitted, q1, q0)
    gate_and_sort = pick(fitted, h1, q0)
    learned = pick(fitted, h1, h0)
    row = np.arange(len(q0))

    def signed_gap(left, right):
        return 12 * np.stack((q0[row, left] - q0[row, right],
                              q1[row, left] - q1[row, right]), axis=1)

    g = signed_gap(on_truth, gate_only)
    s = signed_gap(gate_only, gate_and_sort)
    t = signed_gap(gate_and_sort, learned)
    np.testing.assert_allclose(g + s + t, signed_gap(on_truth, learned), atol=1e-13)
    gate_capped = np.any(h0 == 3, axis=1)
    sort_capped = np.any(fitted & (h1 == 3), axis=1)
    return {
        "gate": g.mean(axis=0),
        "gate_capped_contribution": np.where(gate_capped[:, None], g, 0).mean(axis=0),
        "sort": s.mean(axis=0),
        "sort_capped_contribution": np.where(sort_capped[:, None], s, 0).mean(axis=0),
        "overall_tiebreak": t.mean(axis=0),
    }
```


利用冻结源码补齐输入矩阵的复核程序如下。它保留原拟合和反演的函数。将上一段与本段放在同一 Python 文件，从 `experiments/M1-joint-value` 运行。提供原检查点的 `train_sha256` 后，接收结果前先验证哈希。本轮原生 Python 已完成这些核验。以下入口可重建两臂分位数、复核原始推荐并计算分解。

```python
import hashlib
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd() / "src"))
import study

def reproduce(rep, expected_train_hash):
    study.initialize(100000)
    assert study.evaluation_manifest(False)["test_sha256"] == (
        "5eb77b59c91de886a9eba7e3556e668ee065c0191c444e495e900dc770a930c8"
    )
    n = 8000
    z, a, x, status = study.make_sample(
        np.random.default_rng(study.seed_for(n, rep, 1)),
        "M1", n, study.CENSOR_RATE
    )
    train = np.column_stack((z, a, x, status))
    observed_hash = hashlib.sha256(train.tobytes()).hexdigest()
    if observed_hash != expected_train_hash:
        raise ValueError(f"Training hash mismatch: {observed_hash}")
    design = study.design(z, a)
    fit = [study.fast_cox(x, status, design, cause) for cause in (1, 2)]
    times = np.unique(np.concatenate([t[t <= study.L] for _, t, _, _ in fit]))
    inc = [
        np.bincount(np.searchsorted(times, t[t <= study.L]),
                    h[t <= study.L], minlength=len(times))
        for _, t, h, _ in fit
    ]
    test = study.TEST
    q0 = np.empty((len(test), 2))
    q1 = np.empty_like(q0)
    for arm in (0, 1):
        design_test = study.design(test, np.full(len(test), arm))
        scales = [np.exp(design_test @ f[0]) for f in fit]
        for level in (0, 1):
            ix = np.flatnonzero(test[:, 1] == level)
            ix = ix[np.argsort(test[ix, 0])]
            q0[ix, arm], q1[ix, arm] = study.invert_all(
                scales[0][ix], scales[1][ix], times, *inc, False
            )
    orig_action = study.qq(z, a, x, status, test)
    np.testing.assert_array_equal(study.two_stage(q0, q1), orig_action)
    return study.score(orig_action), components(study.Q0, study.Q1, q0, q1)
```

分解使用按距离排序选取的六次重复，适用范围见第二、三节。固定测试样本用于近似理论的人群平均。训练和测试身份由原检查点清单、原生重建及逐位哈希核实，本轮未打开本地可能留存的训练数组。
