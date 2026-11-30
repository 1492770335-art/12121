# 第四章　最优个体化治疗规则的统计学性质

> 定稿状态。可作为第四章供论文整合的替换稿，未写入本地论文。Markdown 与 TeX 正文来自同一份内容；TeX 作为第四章内的输入片段，假设母文档提供中文排版、amsmath 与 amssymb。本轮未能启动本地编译环境，也未核对校方模板的正文计数。理论证明以给定模型及所列条件为前提。

## 4.1 决策目标与记号

设训练资料 $\mathcal O_n=\{(X_i,\Delta_i,J_i,Z_i,A_i):i=1,\ldots,n\}$ 独立同分布，其中 $X=\min(T,C)$，$\Delta=1(T\le C)$，$J\in\{1,2\}$ 表示已观察到的首次事件类型，$A\in\{0,1\}$。令 $F_j(t\mid z,a)=P(T\le t,J=j\mid Z=z,A=a)$，$j=1,2$，以及 $F_0=F_1+F_2$。若满足治疗一致性、给定治疗前 $Z$ 的条件可交换性、治疗正值性及相应删失条件，$F_j$ 可解释为治疗 $a$ 下的条件首次事件分布。以下决策界以识别后的 $F_j$ 为对象。

固定 $0<p_0,p_1<1$、$L>0$、$0<\delta<L$。应用设 $p_0=0.50$、$p_1=0.10$、$L=36$ 个月、$\delta=3$ 个月。对 $j=0,1$ 定义

```math
q_j(z,a)=\inf\{t\in[0,L]:F_j(t\mid z,a)\ge p_j\},
\qquad \inf\varnothing=L.
```

$q_0$ 是截断的总体首次事件分位数，$q_1$ 是重点事件 CIF 的阈值时间。真实值和估计值均取在 $[0,L]$。实际数据分析另保存 $1\{F_j(L\mid z,a)<p_j\}$，以辨别未达与恰在 $L$ 达标。

记 $M(z)=\max_a q_0(z,a)$、$c(z,a)=M(z)-q_0(z,a)$，并令 $\mathcal A_\delta(z)=\{a:c(z,a)\le\delta\}$。定义 $d_\delta^*(z)$ 为 $\mathcal A_\delta(z)$ 中 $q_1(z,a)$ 最大的治疗。重点并列时取 $q_0(z,a)$ 较大者，仍并列时取治疗 0。估计规则 $\widehat d$ 对 $\widehat q_0,\widehat q_1$ 使用同一比较顺序，得到 $\widehat M,\widehat c,\widehat{\mathcal A}_\delta$ 与 $\widehat d$。两个比较发生于同一次治疗选择。

对一个规则 $d$ 定义

```math
V_j(d)=E_Z[q_j(Z,d(Z))],\quad V_Q(d)=(V_0(d),V_1(d))^\top,\quad
R_Q(d)=\|V_Q(d)-V_Q(d_\delta^*)\|_2.
```

对训练后规则，$E_Z$ 和 $P_Z$ 都是给定 $\mathcal O_n$、对独立目标患者的期望与概率。分位数先在条件分布中反演，再对 $Z$ 平均。治疗集合有限且分位数可测，故含并列约定的规则可测。每个患者至少有总体分位数最优的治疗可行。任一真可行规则 $d$ 满足 $q_1(z,d(z))\le q_1(z,d_\delta^*(z))$ 几乎处处，积分得到

```math
d_\delta^*\in\arg\max_{d:\,c(Z,d(Z))\le\delta\ \mathrm{a.s.}} V_1(d).
```

这里的规则类为全体可测二元规则。$R_Q$ 衡量学习规则达到该目标所对应的两项真实人群价值。观察到的估计曲线、训练时选中的预测分位数以及边际策略分位数分别对应不同的函数。

## 4.2 联合价值一致性与一般速率

设 $e_j=\max_{a\in\{0,1\}}\sup_{z\in\mathcal Z}|\widehat q_j(z,a)-q_j(z,a)|$，其中 $\mathcal Z$ 是目标支持。令

```math
D(z)=|q_0(z,1)-q_0(z,0)|,\qquad S_1(z)=q_1(z,1)-q_1(z,0),
\qquad B_n=\{|D(Z)-\delta|\le2e_0\}.
```

联合价值差记作 $\Delta_{n,j}=V_j(d_\delta^*)-V_j(\widehat d)$。定义真双可行重点并列时的加权差异

```math
T_n=E_Z[D(Z)1\{D(Z)\le\delta,\ S_1(Z)=0,\ \widehat d(Z)\ne d_\delta^*(Z)\}].
```

$T_n$ 对两项价值都相同的并列赋零权。一般的充分条件如下。

**A1（估计误差）** $e_0,e_1=o_p(1)$。用于速率时，$e_j=O_p(r_{j,n})$，其中 $r_{j,n}>0$ 为趋零的确定性序列。

**A2（总体保护阈值）** 一致性要求 $P_Z(D=\delta)=0$。用于速率时，存在 $\beta>0,C_0<\infty$，对充分小的 $t>0$，有

```math
 P_Z(|D-\delta|\le t)\le C_0 t^\beta.
```


**A3（重点排序间隔）** 用于速率时，存在 $\alpha>0,C_1<\infty$，对充分小的 $t>0$，有

```math
 P_Z(D\le\delta,\ 0<|S_1|\le t)\le C_1 t^\alpha .
```

严格间隔排除真并列。对一致性，概率量在 $t\downarrow0$ 时本身趋零，因而无需幂条件。

**A4（并列稳定性）** 一致性要求 $T_n=o_p(1)$。用于速率时，要求 $T_n=O_p(r_{0,n}^{\beta}+r_{1,n}^{\alpha})$。若 $P_Z(0<D\le\delta,S_1=0)=0$，则 $T_n=0$。下文给出允许正质量截断并列的充分条件。

### 定理 4.1　联合价值界、一致性与一般速率

在 $2e_0<\delta$ 的事件上，

```math
\begin{aligned}
 |\Delta_{n,0}|&\le L P_Z(B_n)+\delta P_Z(D\le\delta,\ 0<|S_1|\le2e_1)+T_n,\\
 |\Delta_{n,1}|&\le L P_Z(B_n)+2e_1P_Z(D\le\delta,\ 0<|S_1|\le2e_1).
\end{aligned}
```

在 A1、A2 的一致性条件及 A4 的一致性条件下，$R_Q(\widehat d)\to_p0$。若 A1 至 A4 的速率条件成立，则

```math
\begin{aligned}
 |\Delta_{n,0}|&=O_p(r_{0,n}^\beta+r_{1,n}^\alpha),\\
 |\Delta_{n,1}|&=O_p(r_{0,n}^\beta+r_{1,n}^{1+\alpha}),\\
 R_Q(\widehat d)&=O_p(r_{0,n}^\beta+r_{1,n}^\alpha).
\end{aligned}
```


**证明。** 最大值算子满足 $|\widehat M-M|\le e_0$，所以 $|\widehat c-c|\le2e_0$。若治疗 $a$ 的候选资格改变，必有 $|c(z,a)-\delta|\le2e_0$。二元情形的两项真实代价为 $0,D(z)$，在 $2e_0<\delta$ 下资格改动只可能发生于 $B_n$。$B_n$ 上任意治疗之间的两项真分位数差各至多 $L$。$B_n^c$ 上候选集相同，若是单例，推荐相同。

在 $B_n^c$ 的双候选区，若 $S_1\ne0$ 且推荐不同，由估计重点分位数的最大化有

```math
0<q_1(z,d_\delta^*)-q_1(z,\widehat d)
  \le [q_1(z,d_\delta^*)-\widehat q_1(z,d_\delta^*)]
      +[\widehat q_1(z,\widehat d)-q_1(z,\widehat d)]\le2e_1.
```

因此此处只有 $0<|S_1|\le2e_1$ 能产生两分量的差，且总体分量的绝对差至多 $D(z)\le\delta$。当 $S_1=0$ 时重点分量相等，换推荐的总体绝对差为 $D(z)$。对逐点绝对差积分并上界人群有符号差，便得到两个不等式。

在 A1 下，$2e_0<\delta$ 的概率趋于 1。由无原子条件，任给 $\varepsilon>0$ 可以选择确定性 $t>0$ 使 $P_Z(|D-\delta|\le t)<\varepsilon$；当 $2e_0\le t$ 时同样控制 $P_Z(B_n)$。对严格排序间隔同理，因为 $\{0<|S_1|\le t,D\le\delta\}$ 随 $t\downarrow0$ 递减至空集。结合 A4 及 $\|\Delta_n\|_2\le|\Delta_{n,0}|+|\Delta_{n,1}|$ 可得一致性。对于速率，在带宽足够小的高概率事件上分别以 $C_0(2e_0)^\beta,C_1(2e_1)^\alpha$ 控制两个概率，代入 $e_j=O_p(r_{j,n})$ 和 A4 即得。证毕。

估计选择满足 $\widehat c(z,\widehat d(z))\le\delta$，故真超额 $[c(z,\widehat d(z))-\delta]_+\le2e_0$，且在 $2e_0<\delta$ 时，真违反概率至多 $P_Z(B_n)$。这说明有限样本的估计可行与真实可行须分别陈述。估计规则能够误纳真实不可行且重点值较大的治疗，因此有符号的 $\Delta_{n,1}$ 可以为负。

### 正质量截断并列下的稳定性

令 $\mathcal T=\{0<D\le\delta,S_1=0\}$。若在 $\mathcal T$ 上几乎处处两臂都严格未达 $p_1$，设

```math
g(Z)=\min_a[p_1-F_1(L\mid Z,a)]>0,\qquad
\eta_{1,n}=\max_a\sup_{z,t\le L}|\widehat F_1(t\mid z,a)-F_1(t\mid z,a)|.
```

当 $Z\in\mathcal T\setminus B_n$ 且 $g(Z)>\eta_{1,n}$ 时，估计的重点分位数仍同时等于 $L$，候选集一致，两规则按各自总体分位数排序。若推荐不同，则真实总体差 $D\le2e_0$。因此

```math
 T_n\le L P_Z(B_n\cap\mathcal T)+L P_Z(\mathcal T,\ g\le\eta_{1,n})+2e_0 .
```

若 $\eta_{1,n}=o_p(1)$，加权截断并列的缺口严格为正即可支持一致性。若缺口有统一正下界，或 $P_Z(\mathcal T,g\le t)=O(t)$，在 $\eta_{1,n},e_0=O_p(n^{-1/2})$ 且保护窗口概率为 $O_p(n^{-1/2})$ 时有 $T_n=O_p(n^{-1/2})$。当某臂在 $L$ 恰好达到 $p_1$，或 $S_1=0$ 来自内部的精确并列，需要另给稳定性论证。此条件用于保持固定代表规则的联合价值。

## 4.3 Cox 插入法与根号 $n$ 上界

### 概率模型与曲线估计

对原因 $k=1,2$，令 $\lambda_k(t\mid z,a)=\lambda_{k0}(t)\exp(\theta_k^\top W(z,a))$，设计 $W$ 包含治疗、基线协变量及预设交互。设模型正确、受试者独立、固定维 $W$ 在目标支持上有界，基线累计危险连续且在 $[0,L]$ 有界。删失条件保证各原因计数过程在 $(Z,A)$ 条件下具有观察强度 $Y_i(t)\exp(\theta_k^\top W_i)\,d\Lambda_{k0}(t)$。设 $P(X\ge L)>0$，且拟合窗口包含 $[0,L]$ 及一段风险集非退化、原因别极限偏似然信息正定的固定区间。可直接取该正定区间为 $[0,L]$。当实际拟合使用完整随访时，固定早段信息下界也可用于速率，附加的偏似然信息为半正定。每人至多有一个首次事件且事件时点无并列。以下面向未惩罚的 Cox–Breslow 估计。

记 $Y_i(t)=1(X_i\ge t)$，$N_{ik}(t)=1\{X_i\le t,\Delta_i=1,J_i=k\}$，$M_{ik}(t)=N_{ik}(t)-\int_0^tY_i(u)\exp(\theta_k^\top W_i)\,d\Lambda_{k0}(u)$。设 $\bar N_k=n^{-1}\sum_iN_{ik}$，$S^{(r)}_{n,k}(\theta,t)=n^{-1}\sum_iY_i(t)\exp(\theta^\top W_i)W_i^{\otimes r}$，其中 $W_i^{\otimes0}=1$。在真值处归一化分数为

```math
 n^{-1}U_k(\theta_k)
 =n^{-1}\sum_i\int\!\left[W_i-\frac{S^{(1)}_{n,k}(\theta_k,u)}
 {S^{(0)}_{n,k}(\theta_k,u)}\right]\,dM_{ik}(u).
```

分母在没有风险成员时可将括号中的比值置零，相关积分无事件贡献。风险集均值有界。以鞅等距计，分数的方差为 $O(n^{-1})$，因为每人原因别补偿过程的期望不超过 1，个体计数过程不会同时失效。在固定非退化区间上，风险集的经验矩对有界参数邻域与时间作一致大数律。具体可用 $1(X_i\ge t)$ 的阈值类与参数有限网。将矩比替换为其一致极限后，固定时间区间内每人的计数过程至多跳一次，对真矩比的样本积分应用大数律，得到归一化负 Hessian 的信息极限。在 $\theta_k$ 的小邻域内，连续性及信息正定保证归一化负 Hessian 有正下界，完整拟合窗口的额外积分为半正定。对归一化偏对数似然在真值处展开，半径 $M/\sqrt n$ 的球面上，线性项的上界为 $M O_p(1)/n$，二次项至多为 $-cM^2/(2n)$。取足够大的 $M$，以任意高概率球面上的函数值低于中心。凹性使最大点落在球内，得到 $\|\widehat\theta_k-\theta_k\|=O_p(n^{-1/2})$。

写 $\widehat\Lambda_{k0}(t;\theta)=\int_0^t d\bar N_k(u)/S^{(0)}_{n,k}(\theta,u)$。因 $P(X\ge L)>0$ 且 $W$ 有界，$S^{(0)}_{n,k}$ 在 $[0,L]$ 和参数邻域内有正的高概率下界。真参数下，Breslow 与真累计基线危险之差为 $\int_0^t d\bar M_k(u)/S^{(0)}_{n,k}(\theta_k,u)$，其中 $\bar M_k=n^{-1}\sum_i M_{ik}$。对分母太小处作停止或截断，再由鞅等距及最大不等式，得其上确界为 $O_p(n^{-1/2})$。在同一个下界事件上，倒数分母对参数一致 Lipschitz，且 $\bar N_k(L)\le1$，故将真参数替换为 $\widehat\theta_k$ 造成的统一误差也为 $O_p(n^{-1/2})$。于是

```math
 \sup_{t\le L}|\widehat\Lambda_{k0}(t)-\Lambda_{k0}(t)|
 =O_p(n^{-1/2}).
```

此论证用到标准 Cox 计数过程表示。应用中如有集群依赖、失效时点离散或权重估计，则需分别核对适用条件。

令 $H_k=\Lambda_{k0}\exp(\theta_k^\top W)$、$H_\cdot=H_1+H_2$，$\mathcal S=\exp(-H_\cdot)$。记估计量加帽。由有界性和指数函数的局部 Lipschitz 性，$\widehat H_k-H_k$ 及 $\widehat{\mathcal S}-\mathcal S$ 在 $(t,z,a)$ 上具有统一根号 $n$ 率。总体 $F_0=1-\mathcal S$。对原因 $k$，$F_k=\int\mathcal S\,dH_k$。以左端点积分 $\widetilde F_k=\int\widehat{\mathcal S}_-\,d\widehat H_k$ 作比较，有

```math
 \widetilde F_k-F_k=\int(\widehat{\mathcal S}_--\mathcal S)\,d\widehat H_k
                  +\int\mathcal S\,d(\widehat H_k-H_k).
```

第一项由统一生存误差和 $\widehat H_k(L)=O_p(1)$ 控制。第二项按 Stieltjes 分部积分，以 $\|\widehat H_k-H_k\|_\infty (\|\mathcal S\|_\infty+\operatorname{TV}(\mathcal S))$ 控制。真实累计危险连续，因而 $\max_u\Delta\widehat H_\cdot(u)\le2\|\widehat H_\cdot-H_\cdot\|_\infty$。指数增量递推在每个跳点把 $\widehat{\mathcal S}_-(1-e^{-h})$ 按 $\Delta\widehat H_k/h$ 分给各原因，其中 $h=\Delta\widehat H_\cdot$，$h=0$ 时增量置零。由 $0\le h-(1-e^{-h})\le h^2/2$，两种构造的最大差至多 $\widehat H_k(L)\max h/2$。因此实际使用的递推保持概率守恒并有

```math
 \eta_{j,n}:=\max_a\sup_{z,t\le L}|\widehat F_j(t\mid z,a)-F_j(t\mid z,a)|=O_p(n^{-1/2}),
 \qquad j=0,1 .
```


### 截断反演条件与速率

设 $F_j$ 连续非降、$\widehat F_j$ 右连续非降，存在 $m_j>0,h_j>0$，对每一 $(z,a)$ 及 $0<h\le h_j$，在 $q=q_j(z,a)$ 处满足

```math
 \begin{cases}
 p_j-F_j(q-h\mid z,a)\ge m_jh,&q-h\ge0,\\
 F_j(q+h\mid z,a)-p_j\ge m_jh,&q+h<L.
 \end{cases}
```

靠端点的一侧由截断区间界控制。若 $\eta_{j,n}>0$，取 $h=2\eta_{j,n}/m_j$。在 $h\le h_j$ 时，左侧可用则 $\widehat F_j(q-h)<p_j$，右侧可用则 $\widehat F_j(q+h)>p_j$。单调性和截断区间给 $q-h\le\widehat q_j\le q+h$。若 $\eta_{j,n}=0$ 两个反演相同。故 $e_j=O_p(n^{-1/2})$。分位数在 $L$ 时只用左侧条件，严格未达与恰好达到均可受该速率控制。若阈值附近存在平台或时间穿越斜率缺乏统一下界，需要改用适当的反演速率。跨过有限危险率变点仍可能有统一速率，函数型线性极限需要额外光滑性。

### 推论 4.1　联合价值的根号 $n$ 上界

在上述 Cox 及反演条件、A2 与 A3 取 $\alpha=\beta=1$、$T_n=O_p(n^{-1/2})$ 时，

```math
 R_Q(\widehat d)=O_p(n^{-1/2}).
```

**证明。** 由 Cox 与反演结果代入定理 4.1。证毕。该结论是人口价值差的概率上界。精确阶以及根号 $n$ 标准化后的分布，需要额外的非退化与局部过程条件。


## 4.4 可计算的最优重点价值估计量

令 $m_\delta(z)=\max_{a\in\mathcal A_\delta(z)}q_1(z,a)$、$V_{\mathrm{opt},\delta}=P_Zm_\delta=V_1(d_\delta^*)$。记 $P_n$ 为训练样本协变量的经验平均，定义

```math
 \widehat m_\delta(z)=\max_{a\in\widehat{\mathcal A}_\delta(z)}\widehat q_1(z,a),
 \qquad \widehat V_{\mathrm{opt},\delta}=P_n\widehat m_\delta
 =n^{-1}\sum_{i=1}^n\widehat q_1(Z_i,\widehat d(Z_i)).
```

该量估计规则类能够达到的最优重点价值。它和 $V_1(\widehat d)$ 使用的分位数及取平均的总体均有区别。

### 定理 4.2　最优价值估计量的收敛速度

在 A1 的速率条件及 A2 的幂条件下，

```math
 \widehat V_{\mathrm{opt},\delta}-V_{\mathrm{opt},\delta}
   =O_p(n^{-1/2}+r_{1,n}+r_{0,n}^{\beta}).
```

若仅有 $e_0,e_1=o_p(1)$ 及 $P_Z(D=\delta)=0$，则估计量相合。Cox 与反演使 $r_{j,n}=n^{-1/2}$ 时，若 $\beta\ge1$，该估计量具有 $O_p(n^{-1/2})$ 上界。无需 A3 或 A4。

**证明。** 精确分解为

```math
 \widehat V_{\mathrm{opt},\delta}-V_{\mathrm{opt},\delta}
 =(P_n-P_Z)m_\delta+P_n(\widehat m_\delta-m_\delta).
```

被积函数 $m_\delta$ 固定且有界，第一项为 $O_p(n^{-1/2})$。在 $2e_0<\delta$ 时，$B_n^c$ 上候选相同，两个最大值的差绝对值至多 $e_1$，$B_n$ 上差至多 $L$。于是第二项的绝对值至多 $e_1+LP_n(B_n)$。因为 $P_n$ 与估计量来自同一样本，要控制随机带宽下的经验概率。令 $U=|D(Z)-\delta|$。对独立同分布 $U_i$ 的经验分布函数应用 Dvoretzky–Kiefer–Wolfowitz 不等式，得到

```math
 \sup_{t\ge0}|P_n(U\le t)-P_Z(U\le t)|=O_p(n^{-1/2}).
```

该上界对所有 $t$ 成立，可代入随机阈值 $2e_0$。因此 $P_n(B_n)\le P_Z(B_n)+O_p(n^{-1/2})$。幂条件下 $P_Z(B_n)=O_p(r_{0,n}^{\beta})$，仅无原子时它为 $o_p(1)$。代入即得两个结论。证毕。

余项中 $r_{1,n}$ 来自直接估计重点分位数。故该定理估计量的误差不能用定理 4.1 中更快的第二阶段重点排序损失直接替代。Yu Zhou 等（2023）定理 2 关注同类最优值估计问题，其目标由策略边际生存分位数定义。本章定理以条件重点分位数平均及逐人保护约束为基础。

## 4.5 无条件一致性的两个反例

两例都取 $Z$ 为常量，随机独立分配治疗，行政删失于 $L=36$ 月。每个治疗 $a$ 的两原因危险率均为常数，总危险为 $\mu_a$，重点原因占比为 $\pi_a$，因此 $F_1(t\mid a)=\pi_a(1-e^{-\mu_a t})$，符合原因别比例风险模型。均取 $p_0=.50,p_1=.10,\delta=3$。

### 反例 4.1　保护阈值处具有概率质量

设 $\mu_0=\log(2)/12$、$\mu_1=\log(2)/9$、$\pi_0=.5,\pi_1=.2$。总体分位数为 12 和 9 月。重点分位数分别为 $12\log(1.25)/\log2\approx3.863$ 和 9 月。治疗 1 恰好满足总体保护且重点分位数更大，故 $d_\delta^*=1$。

考虑正确的指数比例风险子模型，其中仅治疗 1 的总危险倍率 $e^\vartheta$ 未知、$\vartheta=0$ 为真值，两原因相对占比固定。对观察三元组 $(X,\Delta,J)$ 写似然，治疗 1 的对数似然中含 $\vartheta$ 的项为 $\sum_i A_i[\Delta_i\vartheta-\mu_1 e^\vartheta X_i]$。只要两和为正，其极大似然估计为 $\widehat\vartheta=\log\{\sum_i A_i\Delta_i/\sum_i A_i\mu_1X_i\}$，该事件概率趋于 1。真值处分数 $A(\Delta-\mu_1 X)$ 均值零、方差正且有界，归一化二阶项趋于 $-E(A\mu_1 X)<0$。因此 $\sqrt n\,\widehat\vartheta$ 具有中心非退化正态极限。估计的治疗 1 总体和重点分位数在真值邻域均为 $9e^{-\widehat\vartheta}$，统一误差具有根号 $n$ 率。若 $\widehat\vartheta>0$，估计总体损失超过 3 月，治疗 1 被排除。若 $\widehat\vartheta\le0$ 且足够接近零，估计规则仍选治疗 1。故以趋于 $1/2$ 的概率，$R_Q(\widehat d)$ 等于

```math
 \left[3^2+\{9-12\log(1.25)/\log2\}^2\right]^{1/2}>0 .
```

真实两臂均可行，失败来自错误排除有益的治疗。

### 反例 4.2　重点分位数在截断端点的真并列

设 $\mu_0=\log(2)/12,\ \mu_1=\log(2)/10$，以及

```math
 \pi_0=.10/\{1-\exp(-36\mu_0)\},\qquad \pi_1=.05 .
```

总体分位数 12 和 10 月，两臂可行。因 $F_1(L\mid0)=.10$、$F_1(L\mid1)<.10$，两臂真实截断 $q_1$ 均为 36 月。按总体优先的并列约定 $d_\delta^*=0$。

在正确的指数子模型中仅 $\pi_0$ 未知。用治疗 0 且在 $L$ 前失效的受试者中重点原因的比例估计 $\pi_0$。观察到失效给定治疗时，原因比例为 $\pi_0$，与失效时间独立。分母为正的概率趋于 1，分子分母是有界独立同分布观测之和，中心极限定理与比率展开给 $\sqrt n(\widehat\pi_0-\pi_0)$ 中心非退化正态极限。截断反演在此处局部 Lipschitz，故分位数估计具有根号 $n$ 率。若 $\widehat\pi_0>\pi_0$，估计 $q_1(0)<L=\widehat q_1(1)$，规则选 1。若 $\widehat\pi_0\le\pi_0$，两臂估计仍在 $L$ 并列，规则选 0。在分母为正的事件上，

```math
 R_Q(\widehat d)=2\,1\{\widehat\pi_0>\pi_0\},
 \qquad \Pr(\widehat\pi_0>\pi_0)\longrightarrow1/2.
```

本例 $D=2,S_1=0$，保护与严格排序的幂条件均成立，重点真价值始终相同。失效的是固定代表的联合价值，并列项 $T_n$ 不能由前两个概率间隔推出。

两例使用精确不等式。正式渐近理论对应精确比较。有限精度程序若在资格比较使用容差 $\tau_g$，资格误判的区间宽度可改为 $2e_0+\tau_g$。若重点选择允许较估计最大值差 $\tau_1$，严格排序间隔上界则为 $2e_1+\tau_1$，并相应控制并列项。验证精确参照的渐近性质时需使容差可忽略。数值端点和行政删失的时间处理须按各数据的实际定义核对。

## 附录安排

### 非负惩罚遗憾的辅助推论

令 $K>L$ 固定，设 $v_K(z,a)=q_1(z,a)-K1\{c(z,a)>\delta\}$ 及 $R_K(\widehat d)=E_Z[v_K(Z,d_\delta^*(Z))-v_K(Z,\widehat d(Z))]$。任一不可行治疗效用小于零，可行治疗效用非负，故效用最大化的治疗集合与原约束问题相同，$R_K\ge0$。在 $2e_0<\delta$ 的事件上，$B_n$ 上逐人损失至多 $K+L$。在 $B_n^c$ 上候选相同，只有双可行的严格误排才有正损失，其值至多 $2e_1$。因此

```math
 R_K(\widehat d)\le (K+L)P_Z(B_n)+2e_1P_Z(D\le\delta,\ 0<|S_1|\le2e_1)
 =O_p(r_{0,n}^{\beta}+r_{1,n}^{1+\alpha}).
```

本推论不要求 A4。若定义 $v=P_Z(c(Z,\widehat d(Z))>\delta)$，$U=E_Z[(q_1(Z,d_\delta^*(Z))-q_1(Z,\widehat d(Z)))_+]$，$O=E_Z[(q_1(Z,\widehat d(Z))-q_1(Z,d_\delta^*(Z)))_+]$，有 $O\le Lv$ 与 $R_K=U-O+Kv$。因而 $U+(K-L)v\le R_K\le U+Kv$。$K$ 只用于数学表征。

### 其他技术结果的放置

联合价值极限和 Cox 影响函数仅在增列局部正则水平集、联合过程收敛、反演光滑与适当并列控制时作为技术附录。其结论为 $\sqrt n\,\Delta_n\Rightarrow Z_Q$，若 $Z_Q\sim N_2(0,\Sigma)$，则 $\sqrt nR_Q\Rightarrow\|Z_Q\|_2$ 以及 $nR_Q^2\Rightarrow\sum_{i=1}^2\lambda_iU_i^2$，其中 $U_i$ 为独立标准正态，$\lambda_i$ 为 $\Sigma$ 的特征值。一般不宣称普通正态极限或现成的置信区间。06 的两点下界只针对带惩罚的局部子模型。14 的最优价值估计极限需要额外的全域过程，正文保留速率。技术来源为既有 05–08、11–12 及 14，均按各自条件使用。

## 来源与适用范围

本章使用既有 14 份理论文档的统一记号，核心证明对应 01、02、05、08、12、13。Cox 计数过程表示沿用 Andersen 与 Gill（1982），最优值的文献对照为 Yu Zhou 等（2023）§3.2 定理 2。旧 PH_tradeoff 的最优值预实验，以及冻结 M1 的规则真实价值模拟，分别评估不同统计量。数值结果与原始数据来源见本分支的实验和实证核验文件。 [14 份理论文档](https://github.com/1492770335-art/12121/tree/56fbdd39ca4f9dbf0670e09343227755eae17e92/research/cox_quantile_decision_theory) · [独立审查](https://github.com/1492770335-art/12121/blob/623866107721098e069c2dc8a05e3f52ee372d5e/RESEARCH_PROGRESS_AND_INDEPENDENT_AUDIT.md) · [Andersen–Gill](https://doi.org/10.1214/aos/1176345976) · [Yu Zhou 等](https://arxiv.org/pdf/2204.04052)
