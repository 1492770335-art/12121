# 文献边界与研究缺口

## 第一轮主文献

| 来源与已查范围 | 已经占据的知识边界 |
|---|---|
| Yu Zhou、Lan Wang、Rui Song、Tuoyi Zhao，*Transformation-Invariant Learning of Optimal Individualized Decision Rules with Time-to-Event Outcomes*，JASA 118(544), 2632–2644，2023。2022-06-28 在线。DOI 10.1080/01621459.2022.2068420。已查 §2–3、理论问题及仓库原文审计。 | 最大化规则诱导的总体边际分位数。逆概率权重和增强式以可估的边际生存函数为基础，分析受限指标规则及最优价值；与平均条件分位数不同。先前的年份描述须修正。此条为仓库所称“Zhou 2023”。 [期刊](https://doi.org/10.1080/01621459.2022.2068420) · [作者稿](https://arxiv.org/abs/2204.04052) |
| Christina W. Zhou、Nikki L. B. Freeman、Katharine L. McGinigle、Michael R. Kosorok，*Optimal individualized treatment regimes for survival data with competing risks*，arXiv:2411.08315v1，2024。已查 §3–5、讨论和附录 C/G。 | 已有两层逐患者规则、第一层相对 RMET 容忍、第二层积分 CIF、向量价值及估计一致性。理论依赖总体资格不在阈值堆积。附录 C 从次目标预测误差到处方一致似需次目标唯一性或并列稳定条件。技术分析限预印本。已定位 2026 期刊 DOI 10.1080/01621459.2026.2764375 的书目线索，待核实期刊正文。模拟比较多个目标，保留了单一规则更优的实际情形。 [预印本](https://arxiv.org/html/2411.08315v1) · [Duke 书目](https://scholars.duke.edu/publication/1815249) |
| Jie Zhou 等，*On restricted optimal treatment regime estimation for competing risks data*，Biostatistics 22(2), 217–232，2021，2019 在线，DOI 10.1093/biostatistics/kxz026。 | 已有固定时间的人群平均 CIF 约束及受限最优策略。跨患者的补偿与逐患者总体时间预算不是同一种偏好。作者姓名以期刊为准，另见第二轮逐项校验。 [期刊](https://doi.org/10.1093/biostatistics/kxz026) |
| Min Qian、Susan A. Murphy，*Performance guarantees for individualized treatment rules*，Annals of Statistics 39(2), 1180–1210，2011，DOI 10.1214/10-AOS864。已查 §3.1 与附录 A.1。 | 两阶段预测后取优的一般框架、margin 所起的作用及价值保证已有前例。 [原文](https://doi.org/10.1214/10-AOS864) |
| Lan Wang、Yu Zhou、Rui Song、Ben Sherwood，*Quantile-Optimal Treatment Regimes*，JASA 113(523), 1243–1254，2018，DOI 10.1080/01621459.2017.1330204。 | 边际分位数的受限策略搜索和非标准极限，故需明确人群混合和反演的顺序。 [作者稿](https://pmc.ncbi.nlm.nih.gov/articles/PMC6223317/) |
| Limin Peng、Jason P. Fine，*Competing Risks Quantile Regression*，JASA 104(488), 1440–1453，2009。DOI 10.1198/jasa.2009.tm08228。 | 重点事件 CIF 反演、可达域及估计已有先例。直接分位数估计器需审查输出量纲、不可达及竞争风险相容性。 [期刊](https://doi.org/10.1198/jasa.2009.tm08228) |
| W. Xiao、H. H. Zhang、W. Lu，*Robust Regression for Optimal Individualized Treatment Rules*，Statistics in Medicine 38(11), 2059–2073，2019，DOI 10.1002/sim.8102。已查 §2.2。 | 逐人条件分位数及其人口平均有先例。[期刊](https://doi.org/10.1002/sim.8102) |
| Meng 等，*Near-optimal Individualized Treatment Recommendations*，JMLR 21，2020，§3.1 及 Remark 4。 | 已有逐个体近最优集合以及从相对差构造原尺度绝对差。预算量纲是对偏好的具体选择。 [正文](https://www.jmlr.org/papers/volume21/20-334/20-334.pdf) |
| Lei 与 Qu，*Risk-Aware Quantile Learning for Personalized Dynamic Treatment Regimes*，arXiv:2608.05434v2。已查 §2 及 S16。 | 纵向边际疗效分位数、平均风险约束或组合效用，补充材料还讨论亚组/条件风险。简单组合“分位数与约束”已有先例。 [预印本](https://arxiv.org/html/2608.05434v2) |

## 对比实施边界

- itrSurv 以 Christina W. Zhou 等的原生总体 RMET 与积分重点 CIF、相对 `alpha` 为主。保留其 native 分析与同曲线目标消融两个对照口径。
- 对本项目的单时点基线治疗，dtrSurv 的限制平均生存设置可作为生存目标对照。原论文是动态方案，可优化平均生存或指定时点生存。 [Cho 等](https://doi.org/10.1093/biomet/asac047)
- CR-RSF 提供竞争风险下的 CIF 估计。通过最小化 36 月 CIF 选择治疗是本项目构造的策略。 [Ishwaran 等](https://doi.org/10.1093/biostatistics/kxu010)
- 原生失败、输入哈希与参数可复现性应在同一表展示。Christina W. Zhou 等预印本印出的指数式需要独立按首事件生成式复算 Oracle。此核对只涉及读到的公式，实际代码需另比对。 [原文 §5.1](https://arxiv.org/html/2411.08315v1)

## 已解决与待验证

两层决策、绝对或相对近最优、竞争 CIF 反演、边际或平均条件分位数、基本价值一致性分别有直接文献或常规论证。候选增量是联合尾部支持对两阶段处方可识别性的限制、隐含的同一治疗两分位数依存约束、保护资格和处方选择能否由同一套数据支持。这是定向检索后的研究假设，须继续查部分识别、删失随访支持、策略推断和例外分布的原文。
