# LK16-02 原始实证版本核验

核验对象为原论文 2,266 例 AML CR1/CR2 移植患者。**进度为已核实历史队列定义和两组推荐率的算术冲突，本地逐患者版本恢复受阻。** 本轮多次尝试启动 PowerShell 进程和 Node 内核，工作区运行时服务返回 `app runtime provisioning service is unavailable; refusing helper fallback`。查找优先范围为 `D:/最后一版/thesis_quantile_itr` 和同级的历史论文与实证结果目录。远端存有公开数据审计和 4,331 例 Q–Q 部分结果，未提供能核验 2,266 例四方法配对推荐的数据行。

## 1. 证据来源与版本记录

| 证据 | 实际可核验内容 | 尚需追回 |
|---|---|---|
| CIBMTR LK16-02、Bejanyan 等 2021 | 公开登记研究包含 40–65 岁、2009–2015 年首次异基因移植的 AML/MDS 患者。论文原研究 4,387 例，比较 MAC 与 RIC/NMA 的复发、NRM 和 DFS | 原数据与当前论文分析文件的本地哈希、版本及病例绑定 |
| 仓库 `lk16_02_20261124/README.md` 与 `audit.py` | 可读的选择和字段代码。原 4,387 人中 56 人缺首次事件资料，完整队列 4,331 人。其 AML CR1/CR2 有效子队列为 2,266 人，MAC 1,395，RIC/NMA 871，107 中心，低中 DRI 2,045、高极高 DRI 221 | 实际四方法整理脚本是否沿用完全相同的列、筛选及缺失处理 |
| 11 月 18 日论文版本 | 仓库 11 月 24 日方案引用 `main(20261118-112640).pdf`，注明较早论文采用共同时间校准，方案改用固定概率 | 当前 `main.pdf`、LaTeX 中第六章的引用表格和真实运行配置 |
| 2,266 例历史交接 | 交接称 10 次中心五折，提供四法总体及 DRI 推荐率、加权后的 36 月边际结果。总体与分层不能按共同病例还原 | 每次分折、fold 权重、完整逐人推荐、汇总程序、单次失败和回退记录 |
| 历史第六章的 2,266 例十次中心五折 | 保存的历史对话指向 `chapters/chap06_concise.tex` 及 `notes/revision_20261108/thesis_sources.zip`。同配对的 Q–Q 相对总体分位数最优规则有候选集和并列项分解 | 需读回原 TeX、十次分折和逐人处方，确认内参规则和固定概率口径 |
| 历史对话记载的 2,266 例 20 次中心五折 | 曾报告 Q–Q 的 36 月 NRM 21.88%、复发 31.26%、RMET 21.27 月。交接相应数字为 22.52%、33.02%、20.36 月。另一条先导记录引用前 5 次中心五折做复发模型敏感性分析 | 两套历史结果各自的运行标识、分位数与评价定义。先导结果不能代替四方法结果 |
| 4,331 例固定水平公开先导 | 20 次中心五折 Q–Q 部分结果，固定 .50/.10、36 月、3 月。仓库称三种原生对照当时未完成 | 该人群与 2,266 例队列保持独立。无替换原实证人群的结论 |

历史线索还包括 `thesis_quantile_itr/main.pdf`、原 LaTeX 第六章及表格输入、`results/itrsurv_rerun_20261113/clinical_evaluation/observed_scores_split_descriptive.csv`、`reports/lk1602_relapse_rp_pilot_20261118.md`。后一 csv 在历史对话作为相关临床评价文件被引用，现未验证它是否也包含 LK16-02 行。RP 先导报告用于定位代码和旧分折来源。另一条历史记录指向工作区的 `LK数据与实际治疗推荐对比_20261119/LK数据与实际治疗推荐对比说明.md`，可查覆盖人数和原始文件索引。早期实证任务曾计划同时整理全 2,266 例与 itrSurv 成功折，提示应优先核对方法特定成功折与统一病例集。这一线索尚不能证明哪张冲突表采用了哪一个分母。以上是可追踪路径和历史摘要，本轮未直接读取这些本地文件。 [仓库公开 LK16-02 核验目录](https://github.com/1492770335-art/12121/tree/56fbdd39ca4f9dbf0670e09343227755eae17e92/literature/quantile_treatment_rules/lk16_02_20261124) · [CIBMTR 项目页](https://cibmtr.org/Study/a0JE000000s2hjbMAA/LK16-02) · [原临床论文](https://doi.org/10.1016/j.bbmt.2020.09.026)

## 2. 队列、治疗、风险和评分的逐项验收

1. **本地队列**。公开审计代码使用 `disease == 10`、`amstatprgp in {2,3}` 与非缺失的首次事件记录，复核 `rel + trm == dfs`。恢复后应以原输入的受试者标识检验 2,266 个唯一病例，确认复发或 NRM 的首次事件时间为 `intxrel`，用月度单位，$J=1$ 为 NRM、$J=2$ 为复发。未直接核实运行期额外删除或截断。
2. **治疗与风险**。公开核对中 `strataf` 取 1–4，1、2 对应 MAC，3、4 对应 RIC/NMA，2、4 为高或极高 DRI。应核验每个拟合器输出的标签及 `as.integer` 等转换，特别检查整体表以 1 为 RIC/NMA 的约定。治疗和风险分拆后，原组合变量不能作为协变量再次输入。未核对历史原始脚本列序。
3. **分折与重复**。从显式折编号核验中心整群划分、每次全队列恰好被留出一次、四法共用折与病例、固定种子和患者顺序、是否曾跳过或重跑失败折。历次文档中的 5、10、20 分别可能属于不同目的，必须以最后写表程序的实际输入为准。
4. **决策参数**。读取训练折的数值分位水平、窗口和容忍量。若旧表使用共同校准风险或每折变化的阈值，就按旧定义标记；新版固定采用 $(p_0,p_1,L,\delta)=(.50,.10,36,3)$，仅在同一输出集上评价新版。其他方法保留旧代码实际算法和预先规定的容忍设置，勿从 M1 的 7% 推定临床 itrSurv 也使用 7%。
5. **加权评价**。查清使用的是匹配规则推荐的 IPW Aalen–Johansen、附加依赖删失权重，还是分组/条件曲线加权。记录折内估计的倾向、删失模型、截尾、权重归一化、匹配状态和方法失败后的处理。受试者推荐比例、加权推荐比例及政策边际风险要有各自分母。以 $\sum_j\widehat F_j(t)+\widehat S(t)=1$ 检查报告概率口径，RMET 是 $[0,36]$ 的估计生存曲线积分。恢复前无法确认这些在旧报告中的实现。
6. **原处方记录**。至少需要 `run, repeat, fold, patient_id, center, DRI, A, method, action, status`，及可选备选治疗的两项分位数、到达标记与保护候选。原始个体表留在本地权限内，公开文件仅列聚合证据和保留结构。

## 3. 已确证的分母不相容

同一队列、共同病例、相同重复范围，且总体与分层均按人次等权时，必有

```math
p_{\rm all}=\frac{2045p_{\rm low}+221p_{\rm high}}{2266}.
```

若每次重复的分母始终相同，把各次比例等权平均也满足该恒等式。若尝试用一个不同但对各方法共同的高风险权重 $u$ 解释，总体率还须满足 $p_{\rm all}=p_{\rm low}+u(p_{\rm high}-p_{\rm low})$。

| 方法 | 交接总体 % | 低中 % | 高极高 % | 按分层还原 % | 还原值减交接值（百分点） | 反推高风险权重 % |
|---|---:|---:|---:|---:|---:|---:|
| Q–Q | 13.59 | 11.54 | 37.10 | 14.0328 | 0.4428 | 8.02 |
| itrSurv | 31.82 | 30.90 | 38.46 | 31.6373 | -0.1827 | 12.17 |
| dtrSurv | 27.01 | 25.70 | 33.94 | 26.5036 | -0.5064 | 15.90 |
| CR-RSF-CIF | 76.65 | 75.44 | 85.07 | 76.3792 | -0.2708 | 12.56 |

队列高风险占比约 9.75%。四种方法反推权重分别约 8.02%、12.17%、15.90%、12.56%，既不等于实际队列占比，也彼此不相容。即使考虑三列各保留两位小数引入的误差，也无法把差异解释为四舍五入。上表证明交接的两个汇总没有同时使用一套共同病例权重与分母口径。它无法独立区分不同运行、方法特定缺失或回退、分折加权、患者过滤、录入抄写等来源。**具体根因仍未定位到原文件或程序行。** 计算所得的还原值只用于查错，不能改写原表作实验结果。

## 4. 从同一原始处方重新汇总

本地恢复后，先对原文件和代码取哈希并做只读副本，建立“原始输入 → 运行种子和折 → 各法原处方 → 实证表”索引。对所有候选旧版本，追溯产表调用，保留其真实参数和失败状态。对同批原始记录分别复算总体 2266 人等权、按 DRI 等权、各折比例等权、政策权重后的比例，并逐一对照历史值；只有一个版本、公式和分母可同时重现才予采用。若存在多重运行，按数据、折、方法、参数和版本区分，不能拼接出一个总体表。

重新生成正式表时须锁定同一批原处方。下面是可以用于统一长表的核心汇总检查。它只接收最终决策状态明确、每患者每次每方法一行的记录。失败若经方案预先定义为回退，需在长表中另列标志并单报，不把回退当作原生方法的成功输出。本轮没有用真实 2,266 例运行该代码。

```python
import numpy as np
import pandas as pd

def summarize_predictions(data):
    keys = ["repeat", "patient_id"]
    methods = ["QQ", "ITR", "DTR", "RSF"]
    needed = keys + ["fold", "center", "DRI", "A", "method", "action"]
    tab = data.loc[data["method"].isin(methods), needed].copy()
    if tab[needed].isna().any().any() or tab.duplicated(keys + ["method"]).any():
        raise ValueError("Missing or duplicated original recommendations")
    if not tab["action"].isin([0, 1]).all():
        raise ValueError("Treatment coding has not been harmonized")
    meta = tab.drop(columns=["method", "action"]).drop_duplicates()
    if meta.duplicated(keys).any():
        raise ValueError("Methods do not share patient/fold/center/DRI metadata")
    for _, one in meta.groupby("repeat", sort=False):
        if (one["patient_id"].nunique() != 2266 or
                one["DRI"].value_counts().to_dict() != {"L": 2045, "H": 221} or
                one["A"].value_counts().to_dict() != {0: 1395, 1: 871} or
                one["center"].nunique() != 107 or one["fold"].nunique() != 5 or
                one.groupby("center")["fold"].nunique().max() != 1):
            raise ValueError("Original cohort or center fold map differs")
    cohort = meta.groupby("patient_id")[["center", "DRI", "A"]].nunique()
    if (cohort > 1).any().any() or len(cohort) != 2266:
        raise ValueError("Patient identification changed across repeats")
    paired = tab.pivot(index=keys, columns="method", values="action").reindex(columns=methods)
    wide = meta.set_index(keys).join(paired, validate="one_to_one")
    if paired.isna().any().any() or len(wide) != len(paired):
        raise ValueError("Incomplete four-method matched table")
    subgroup = wide.groupby("DRI")[methods].mean()
    total = wide[methods].mean()
    np.testing.assert_allclose(subgroup.loc["L"] * 2045 / 2266 +
                               subgroup.loc["H"] * 221 / 2266, total, atol=1e-14)
    discordance = {}
    for m in methods[1:]:
        discordance[m] = wide.groupby(["DRI", "QQ", m]).size().rename("n")
    return total, subgroup, discordance
```

## 5. 患者差异与统计解释的完成边界

历史分层率提示 Q–Q 在低中 DRI 中分别较 itrSurv、dtrSurv、CR-RSF-CIF 少推荐 RIC/NMA 19.36、14.16、63.90 个百分点，高极高 DRI 相应有符号差为 −1.36、+3.16、−47.97 个百分点。这些是边际率差，来自尚未闭合的旧版本。即使率来自同一批患者，也只能提供逐患者改判比例的下界，高极高组的净差小仍可同时存在两向改判。当前无法确认相同患者是否换推荐，也无法实证区分总体保护与重点排序。4,331 例 Q–Q 先导结果不提供三对照的配对证据。

原论文早期十次中心五折的历史摘要称，与本方法同拟合的总体分位数最优参照相比，每次有 268–299 人由 MAC 改荐 RIC/NMA。历史逐项计数中，每次平均 272.6 人由 3 月保护放宽候选集而改荐，另有 10.2 人在总体分位数并列时由重点排序改变。历史摘要描述的是**同模型内部参照**。引入固定概率前的论文版本可能使用共同风险水平，恢复历史代码和原始逐人处方之前，这些数字只用于定位原第六章的产表入口。它们也无法分解 Q–Q 与三个外部方法之间的改判。

取得同一运行后，主表先列按 DRI 与预设年龄档的两向改判和配对分母。对不一致者保存 $q_0(z,1)-q_0(z,0)$、$q_1(z,1)-q_1(z,0)$、期末是否达标、Q–Q 候选与 RMET 候选。共用一套折外条件曲线重放候选集和重点准则的替换，仅用于分辨目标差异；原生方法的对比仍使用原生训练输出。交接所见较高的 36 月 NRM 保留并与复发、无事件、RMET 同报。固定时点边际风险与平均条件分位数可排序不同，是否因真实队列中的曲线交叉仍需按实际预测与独立评价检验。

**当前可写入论文的范围。** 首次事件定义、目标队列条件与评价原则可以定稿。分母冲突、旧版本差异及本地读取阻塞可以记录为未闭合事项。原队列四方法比较、改判归因和临床价值主张需要同一批原处方与加权评价。此次未改表、未替换队列、未上传受试者级数据。
