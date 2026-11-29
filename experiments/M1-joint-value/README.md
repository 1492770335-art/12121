# M1 下两阶段治疗规则的联合分位数价值

本实验沿用 2026-11-24 V8 冻结 M1，五档训练量为 500、1000、2000、4000、8000，每档 500 次独立训练重复。所有规则按同一份独立抽取的 100,000 人目标协变量在真实 M1 下评价。Cox 规则和三种森林对照共享每个 `(n,rep)` 的同一训练样本。期望值在每位患者反演后计算，两个结局以月为单位。

## 冻结口径

- 事件机制以 V8 原始 `generate.py` 和随附 `model_core.py` 为准。[四方法原始入口](https://github.com/1492770335-art/12121/tree/d9187e0756c931891bc77116b46c872c00cc54e1/pilot/v8_native_five)。V7 M1 的风险系数及基线不同，11 月 28 日理论预实验的常风险 `PH_tradeoff` 也不同。
- V8 独立指数删失原参数为 0.08/年，对应理论观测删失率 13.8983%。在相同的独立指数生成式中取 0.12380400612669167/年，使 $P(C<T)=0.20$。每份有限样本的删失个数自然波动。复用 V8 完整随访拟合，36 个月用于规则目标和真实价值评价。十月稿采用共同风险水平校准和行政截断拟合，其附录 B.7 另讨论更长拟合窗，本次使用更新的固定风险水平和 V8 拟合口径。
- 规则类为 $\mathcal D=$ 全体可测二元规则。真值及估计规则均逐患者保留距总体最优中位数不超过 3 月的治疗，然后最大化重点事件 10% 截断分位数。重点并列先取总体分位数较高者，再固定治疗 0。历史 Oracle 源码仅对总体、重点双并列使用共同随机硬币，固定处理的选择与拟合代码一致。在双并列处两项真值相同，规则价值不依赖最后的标签。$d_0^*$ 按 V8 先取总体分位数最大，若并列取重点分位数最大，再固定治疗 0。
- Cox 为共享原因别基线、治疗与两项协变量主效应和两项治疗交互，Breslow 部分似然和跳跃，按指数递推和首次跳点反演。计算加速经与 V8 逐人决策和基线跳点核对。森林按 V8 设置拟合：itrSurv 以 7% 相对 RMET 容忍和重点 CIF 积分决策，dtrSurv 最大化 RMET，CR-RSF-CIF 最小化 36 月重点 CIF。使用原生拟合和原生终端节点拟合值或分区内同值的原生 CIF 预测。森林训练设置保持原样。
- Yu Zhou 等（JASA 2023）第 3.2 节定理 2 处理边际分位数最优值估计量；Christina Zhou 等（2024 预印本）第 4.1 节定理 1 处理 RMET/CIF 积分联合价值一致性。这两项结论不推出本实验的根号 n 上界。本实验对应本仓库 11 月 28 日联合价值推导。参见 [Yu Zhou 等正文与补充材料](https://arxiv.org/pdf/2204.04052)、[Christina Zhou 等正文与补充材料](https://arxiv.org/pdf/2411.08315)、[本研究联合价值推导](../../research/cox_quantile_decision_theory/20261128_08_joint_quantile_value_asymptotics.md)。

## 复现

使用 Python 3.12、R 4.5.0。依赖版本见 `requirements.txt`；R 侧使用 dtrSurv 1.5、randomForestSRC 3.10.0，以及 itrSurv 0.1.0（`cwzhou/itrSurv@bb1f3755acef82acec06d3324b812a5831cc0788`）。另需 R survival 和 dplyr。itrSurv 的现代 GNU Fortran 构建需允许旧式实参调用和长源码行（`-fallow-argument-mismatch -ffree-line-length-none`）。

```bash
cd experiments/M1-joint-value
python -m pip install -r requirements.txt
(cd src && R CMD SHLIB forest_scores.c)
export M1_SCORE_SO="$PWD/src/forest_scores.so"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python src/study.py --smoke --stop 1 --by-n 500 --out check --scratch check_input
python src/study.py --jobs 4 --out run --scratch run_input
python src/summarize.py --inputs run --out results
```

按 `--by-n`、`--methods`、`--start`、`--stop` 对不重叠任务切分。每任务保留一个原子写入的 JSON，重启自动跳过已有记录（含明确记录的失败）。失败记录与其 R 日志保留，重试时可先归档再移除该条检查点。跑完后可令汇总程序读取来自不同任务目录的同一测试总体数据。缺失项标记 PENDING，调用者必须显式传 `--allow-partial` 才能以未完成状态出图。QNB 的 41 个预设值可由每次重复保留的 CQ、GQ 精确重算。双对数图的 Oracle 零线没有可用对数坐标，图内注明。若某档中位数为 0，则该档不参与对数回归，原始零值完整保留。

论文报告采用一张主表和三幅图。分析权重优势时，配对差按 $\Delta G_Q-w\Delta C_Q$ 计算。小规模检查独立归档，不参与报告数值。

大样本 itrSurv 运行可通过 `src/prepare_itr_scores.py` 省去拟合后未用于均值准则的逐树曲线存档。它保留原生分裂、节点均值和训练总体的森林曲线。对两种构建在同一训练及测试样本的最终推荐执行逐人核对。GitHub Actions 原始运行和恢复运行日志独立保留。

### 从已完成的拟合归档

[拟合运行 46231771419](https://github.com/1492770335-art/12121/actions/runs/46231771419) 的矩阵任务按方法、样本量及重复编号分别上传检查点和日志。拟合运行结束后，可在本实验分支新增或更新 `archive-trigger.txt` 触发归档。归档任务读取该运行的原生输出，通过 12,500 条事先登记记录、统一测试总体及同次训练哈希的检查后生成报告、CSV 和三幅图。它保留拟合失败和日志，仅在完整性检查通过后提交结果。

同一 NumPy 版本在不同 GitHub CPU 上可能选择不同的指数函数实现。核对发现部分训练数组逐位哈希不一致，尽管测试协变量哈希相同。因此，恢复任务以原 Oracle／Q–Q 批次的测试清单和 2,500 份训练哈希为基准，逐批核验。需续算的训练数组经逐一复现哈希后冻结，所有恢复拟合读取这些数组，并沿用原森林种子及原生运行环境。已经匹配的结果直接纳入，替换前的检查点、失败信息和日志随最终日志包保存。
