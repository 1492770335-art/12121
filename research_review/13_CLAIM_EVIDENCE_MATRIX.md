# 主张与证据

| 主张 | 可核查证据 | 等级及裁决 |
|---|---|---|
| 有约束的总体保护与重点阈值是明确定义的基线决策 | [原定义](03_STATISTICAL_METHOD.md)；[Christina W. Zhou 等 §3.2](https://arxiv.org/html/2411.08315v1) | 核实。近邻已有两层和向量价值。绝对预算与分位数替代属于决策量定义。 |
| 分位数准则可以改变内点处方 | [EXP-02](https://github.com/1492770335-art/12121/blob/56fbdd39ca4f9dbf0670e09343227755eae17e92/experiments/EXP-02/REPORT.md) 与 N1 的终点同源比较 | 仿真证实可不同。全人群收益小，可伴不利原因 CIF。 |
| 仅有前缀时两分位数的锐范围与开端点 | [引理与证明](04_THEORETICAL_RESULTS.tex)、[反例](07_COUNTEREXAMPLES.md) | 非参数二元模型下证明；需前缀端点支持及任意尾部。 |
| 同臂联合约束收窄可能最优标签 | [角点证明](05_COMPLETE_PROOFS.tex)、[枚举](simulation/enumeration_results.json) | 二元规则下否定。开下端点仍可改变标签。三臂不能直接推广。 |
| 联合约束可以收紧保护机会代价锐上界 | [机会代价定理](04_THEORETICAL_RESULTS.tex)、[9 对 24 月反例](07_COUNTEREXAMPLES.md) | 模型内严格成立。将共用质量作为可识别信息。真实患者的相关性未证实。 |
| 短随访两种观察等价的尾律不可能被强制输出法区分 | [推论](04_THEORETICAL_RESULTS.tex)、[配对模拟](09_SIMULATION_RESULTS.md) | 构造证实。完全观察仍可能有平台估计不连续，两个机制已分开。 |
| 有限层行政删失下 DKW 置信输出同时覆盖标签并内包保护 | [覆盖证明](05_COMPLETE_PROOFS.tex)、[完整原始记录](simulation/README.md) | 有限样本下至少 95%，经验未见失败，保留大量双标签。普通右删失与连续协变量未获同样保证。 |
| 保护机会代价可由经验前缀稳定估计 | [二项非正则反例](07_COUNTEREXAMPLES.md) | 在 \(F_2(h)=.40\) 的例子被否定。诚实上限遇局部相容变化不能收缩到尖锐值。 |
| 旧联合距离可有根号 \(n\) 的上界 | [既有条件命题](https://github.com/1492770335-art/12121/blob/141490a4442623db4634c57e4f4fe985f7076ed7/FINAL_THEORY.md)、[M1](https://github.com/1492770335-art/12121/blob/141490a4442623db4634c57e4f4fe985f7076ed7/M1_CONVERGENCE_DIAGNOSTICS.md) | 条件性保障。不可用一般性、经验精确阶或优越性叙述。 |
| M1 原生算法具有统一优劣排名 | [M1 核验](https://github.com/1492770335-art/12121/tree/4875a09d911627d27e8fc14cd9fff79f3f7e0b1f/m1_manifest_review)、[实验结果说明](09_SIMULATION_RESULTS.md) | 未获支持。方法目标、有效配对、失败情况、训练哈希与运行版本各自可追。 |
| LK16-02 支持有意义的复发与 NRM 权衡 | [原文](https://doi.org/10.1016/j.bbmt.2020.09.026)、[聚合分析](10_REAL_DATA_ANALYSIS.md) | 描述性支持。人工窗口只说明可判定性；真实结构性缺口、条件保护及因果获益未验证。 |
| LK16-02 2,266 例四法历史表可作比较 | [舍入与版本核查](10_REAL_DATA_ANALYSIS.md) | 共同分母不相容。不能由公开材料定位根因。4,331 人结果系另外队列。 |
