---
title: AI 操作网页：导航只是前半程
slug: web-automation-interaction-graph
date: 2026-11-30T11:40:00+08:00
lastmod: 2026-12-11
tags: ["网页抓取", "数据核验"]
categories: ["工具"]
cover:
  image: /images/covers/zh/web-automation-interaction-graph.png
  hidden: true
  alt: ""
  caption: ""
summary: 把网页 agent 的失败拆成导航与执行两段后，文献与本地工程记录指向同一结论：找页面已有确定性解法，填对、存住仍没有。本文给出形式化定义、29 篇文献的结构化扫描、6 类招聘门户的 8 类失败映射，以及五条可执行判据。
---

> **摘要**：本文把「AI 操作网页」拆成导航与执行两段，并给出可检验的形式化：状态 `s_t`、观测 `o_t`、动作 `a_t`；导航错误是到达了错误状态，执行错误是到达了正确状态却没有满足后置条件 `ψ`。写操作被定义为带前置条件、作用域与回读验证 `v` 的事务。方法上做两件事：对 2022–2026 年 29 篇文献做结构化扫描（8 组检索式，184 条去重、166 条初筛、29 篇纳入），并以 2026-10 至 11 月 6 类招聘门户的工程记录为案例，编码出 8 类执行失败。结果与 WebNavigator 的失败分解（检索 12.4%、执行 58.7%）及过程级评测一致：导航层已有检索—寻路解法，执行层仍缺基准与事务语义。本文不报告成功率——案例未统一埋点，只报告失败类型与机制映射。
>
> **关键词**：网页智能体；执行失败；交互图；回读验证；表单自动化

## 1 引言

让程序操作网页，是这两年被大模型重新点燃的问题。讨论常停在「模型够不够聪明」，但工程现场反复出现另一类失败：元素明明在屏幕上，脚本点的是隐藏副本；页面提示保存成功，刷新后内容没变；读到的输入框是空的，写进去却覆盖了原文。

这些失败不是「推理不够」，而是**观测不完整、元素身份不稳定、写操作没有事务语义**。本文把问题拆成导航与执行两段，用文献与本地工程记录交叉验证，目标不是提出新模型，而是给出可检查的判据。

**本文的贡献**：

1. 用状态—动作—后置条件的形式化区分导航错误与执行错误，并把写操作定义为带前置条件、作用域和回读验证的事务；
2. 对 29 篇文献做可复现的结构化扫描，把「执行层是主导瓶颈」从单一论文的观测提升为多组独立证据；
3. 以 6 类招聘门户的工程记录为案例，编码出 8 类执行失败，逐条映射到文献机制与工程守卫，并明确说明本文不能给出失败率。

## 2 问题定义与术语

把网页环境写成部分可观测过程：真实状态 `s_t` 包含 URL、DOM、渲染像素与无障碍树；agent 实际拿到的是观测 `o_t = O(s_t)`，可能滞后、缺失或被遮挡。动作 `a_t` 取自有限集合（点击、输入、滚动、返回、跳转、提交等），环境按 `s_{t+1} ~ T(s_t, a_t)` 转移，转移是异步的。

给定任务目标 `g`，用终局后置条件 `Φ(s_T)` 判定成功，目标状态集合记为 `S_g`；每个动作另有局部后置条件 `ψ_a(s_{t+1})`（点击后目标状态出现、写入后字段等于期望）。策略 `π(a_t | o_{≤t}, g)` 决定下一步动作。**导航错误**指 `s_t ∉ S_g`；**执行错误**指 `s_t` 正确，但动作的局部后置条件 `ψ_a(s_{t+1})` 不成立。

两个工程谓词把「执行」落到实处：

- **就绪判据** `ρ(o_t, a)`：执行 `a` 之前必须成立的观测条件，例如「目标元素存在、尺寸大于 0、无可见遮罩」。用固定 `sleep` 代替 `ρ` 是把时间当成状态。
- **回读验证** `v(o_{t+1}, ψ)`：写动作的局部后置条件 `ψ`（`ψ ⊆ Φ` 的必要条件：记录已落库、字段值等于期望）必须由重新读取来确认。**没有 `v` 的写动作不构成事务，只是一次可能被忽略的点击。**

一个写事务因此可写成五元组 `w = (a, σ, ρ, ψ, v)`：动作 `a`、作用域 `σ`（item/section/global）、就绪判据 `ρ`、局部后置条件 `ψ`、回读验证 `v`。

由此得到本文的核心判据：

> 动作可执行 ⇔ `ρ` 成立；写操作成功 ⇔ `ψ` 成立且 `v` 返回真。

## 3 研究问题

**表 1　本文要回答的四个问题**

| # | 问题 | 判据 | 节 |
|:--|:--|:--|:--|
| RQ1 | 失败在导航还是执行？ | 失败分解与过程评测 | §5–§6 |
| RQ2 | 有哪些导航路线，代价如何？ | 三条路线对比 | §5 |
| RQ3 | 表单暴露哪些执行失败？ | 6 类门户编码 | §7 |
| RQ4 | 哪些规则可迁移？ | 证据映射与效度 | §8–§10 |

## 4 方法与材料

### 4.1 文献扫描

检索在 arXiv API 执行，限定 2022-01-01 之后，使用 8 组检索式：

```text
all:"web agent" AND all:navigation
all:"web navigation" AND all:"large language model"
all:"GUI agent" AND all:benchmark
all:"form filling" AND all:agent
all:"enterprise" AND all:"web agent"
all:"interaction graph" AND all:web
all:"web traversal"
all:"web agent" AND all:benchmark
```

每组最多取 40 条，去重后 184 条；标题与摘要初筛保留 166 条；按主题相关性与代表性复核后纳入 29 篇；另补 3 篇扫描后发现的近作（FormFactory、ClawBench、WebFovea），全文共引用 20 篇。所有条目用 arXiv 元数据接口核对题名、作者、日期与编号；会议/期刊信息以 arXiv comment 或种子文献的正式著录为准。

这是一次**结构化扫描，不是系统综述**：只覆盖 arXiv，未检索 ACM DL、IEEE Xplore 与 CNKI；单评审人筛选，未做双人盲筛与 PRISMA 流程；2026 年部分条目为预印本，结论可能更新。这些限制在 §10 统一讨论。

### 4.2 本地案例

案例时间范围为 2026-10 至 2026-11，覆盖 6 类招聘门户：歌尔 hotjob、长川 Redsea、比亚迪、北森 zhiye（多家租户）、51job、猎聘。证据包括：现场截图、字段全集审计输出、接口回读记录、平台坑位笔记，以及 `site_graph` 模板（节点=页面状态与就绪判据，边=动作、作用域、前置条件、验证方式）。

编码过程：每个事件先记「症状」，再归因到机制（可见性、作用域、观测时序、元素身份、frame 边界、状态污染、不可逆性、语义歧义），最后映射到文献概念。**本文不计算失败率**：各平台未统一埋点，会话长度与任务数不可比；只报告失败类型的出现与机制，不把案例计数当比例。

### 4.3 数据与伦理

案例记录含个人投递信息与单位名称，不公开原始日志与截图；可复现的是方法与判据，不是数据。文中出现的平台名仅用于说明界面机制，不评价其产品质量。

## 5 相关工作

### 5.1 评测：从静态站点到真实网络

早期评测依赖静态快照或自建站点。WebArena 用五个可复现站点与 812 个任务成为事实标准（Zhou 等, 2024）；Mind2Web 以 137 个真实网站、2000 余任务把通用性作为目标（Deng 等, 2023）；WorkArena 把场景换成企业软件（Drouin 等, 2024）；WebVoyager 走向真实网站的端到端评测（He 等, 2024）。

随后出现对评测本身的反思：Online-Mind2Web 在 136 个真实站点上发现离线分数系统性高估在线表现，称之为「进步幻觉」（Xue 等, 2025）；Odysseys 用 200 条长时程跨站任务指出二元成功率掩盖过程质量（Jang 等, 2026）。表单方向，FormFactory 用交互式基准报告了更尖锐的结果：字段较多时点击成功率低于 10%，端到端表单完成率低于 2%（Li 等, 2025）；ClawBench 把 153 个日常任务放到 144 个平台上，并用「最后一个提交请求」做安全拦截（Y. Zhang 等, 2026a）。

### 5.2 导航：在线搜索与结构固化

一条路线是**在线搜索**：ReAct 确立推理—行动交替的基线（Yao 等, 2023），LATS 引入 MCTS 与反思（Zhou 等, 2023），ExACT 把反思式搜索经验内化（Yu 等, 2025），WebPilot 用多 agent 做战略探索（Y. Zhang 等, 2025）。

另一条路线是**结构固化**：WebWalker 用 explore-critic 在多层子页间遍历（Wu 等, 2025）；WebNavigator 走得更远，离线把站点建成交互图，在线做检索—选择—寻路（X. Zhang 等, 2026）。

**表 2　三条技术路线的取舍**

| 路线（代表工作） | 解决什么 | 代价 / 局限 |
|:--|:--|:--|
| 在线搜索（MCTS、反思） | 适应没见过的站点 | 慢；离线分高估 |
| 结构固化（WebWalker、WebNavigator） | 导航变检索 | 建图 2–317 分钟；改版要补图 |
| 过程评测（三层规划、WebStep） | 定位执行瓶颈 | 只诊断，不给策略 |

### 5.3 执行与表单：最接近工程现场的一组

Aghzal 等把 web agent 拆成高层规划、低层执行、重规划三层做过程评测，结论是低层执行主导失败（Aghzal 等, 2026）；WebStep 用语义 MDP 在 1800 个任务上显示，终局成功率相同的方法在过程质量上差异巨大（Chung 等, 2026）。这与 WebNavigator 自报的执行失败占比互为印证。

表单方向仍薄：CRAFT 研究表格填单的模板感知、槽位接地与局部修复（Gu 等, 2026）；FormBharo 把 LLM 与确定性校验结合（Dalmia 等, 2026）；FormFactory 给出了交互式基准与低完成率（Li 等, 2025）。但「多页表单 + 附件上传 + 提交即冻结」的任务，以及「保存后回读」「不可逆动作人工闸门」这类事务语义，公开文献仍基本空白。

### 5.4 安全与不可逆动作

DUDE 研究欺骗性界面导致的误点（Y. Zhang 等, 2026b），ClawBench 用终端请求拦截避免真实提交（Y. Zhang 等, 2026a）。工程上的对应物很直接：危险动作在探索阶段排除，执行阶段人工确认。

## 6 结果一：文献层面的失败结构

WebNavigator 在 WebArena 多站任务上报告 72.9% 成功率，并把失败拆成四类（X. Zhang 等, 2026）：

**表 3　WebNavigator 的失败结构与关键指标**

| 指标 | 数值 | 含义 |
|:--|--:|:--|
| 多站任务成功率 | 72.9% | Gemini-2.5-Pro 基座 |
| 检索/导航失败 | 12.4% | 没找到正确页面 |
| 执行失败 | 58.7% | 页面对了，局部操作错 |
| 步数耗尽 | 9.1% | 预算用完 |
| 标注/环境错误 | 19.8% | 非 agent 可控 |
| Recall@30 | >95% | 候选里有正确答案 |
| Top-1 准确率 | 22.97–63.83% | 直接取第一名很不可靠 |
| 选择器准确率 | 75.82–96.72% | 从候选里选，明显更稳 |
| 建图成本 | 2.1–316.8 分钟/站点 | 一次性投入，可复用 |

<figure>
<img src="/images/posts/web-automation-interaction-graph/zh/fig1-failure-decomposition.png" alt="WebNavigator 失败任务的四类来源占比">
<figcaption>图 1　WebNavigator 失败任务的来源分解（X. Zhang 等, 2026）
<p>执行失败占 58.7%，检索/导航失败 12.4%，标注/环境错误 19.8%（非 agent 可控），步数耗尽 9.1%。同批指标见表 3。</p>
</figcaption>
<!-- fig-values: 12.4,58.7,9.1,19.8 -->
</figure>

两个读数值得强调。第一，**导航已经不是主要矛盾**：检索失败只占 12.4%，而建图把导航变成确定性问题。第二，**执行失败的绝对占比接近六成**，且与独立的过程级评测一致（Aghzal 等, 2026; Chung 等, 2026）——这不是单一团队的偶然观测。

## 7 结果二：本地案例的八类执行失败

把 6 类门户的事件按机制编码后，得到 8 类失败。它们不是互斥的统计类别，而是工程上需要不同守卫的机制：

**表 4　本地执行失败的机制映射**

| # | 现象 | 机制与文献 | 守卫 |
|--:|:--|:--|:--|
| 1 | 点中 `display:none` 里的同名「保存」 | 可见性/接地错误（X. Zhang 等, 2026） | 候选须可见且绑定容器 |
| 2 | 条目已存、整页没存，或反之 | 作用域/前置条件缺失（X. Zhang 等, 2026） | 写动作声明层级与顺序 |
| 3 | 长文本框读到 0 字，写入后覆盖原文 | 观测早于异步回填（X. Zhang 等, 2026; Han, 2026） | 就绪判据；读空即中止 |
| 4 | 表单加一行后，所有「第 n 个」定位失效 | 元素身份漂移（X. Zhang 等, 2026） | 每次动作前重算结构键 |
| 5 | 元素在 iframe 里，主文档查不到 | 状态空间被 frame 分割（X. Zhang 等, 2026） | 节点 id 含 frame 路径 |
| 6 | 残留确认框把保存静默拦掉 | 未知状态污染（X. Zhang 等, 2026） | 保存前无可见 modal |
| 7 | 投递后快照冻结，改简历不影响已投记录 | 不可逆/事务边界（Y. Zhang 等, 2026a） | 提交前定稿 + 人工确认 |
| 8 | 「方向」既可指培养方案也可指课题 | 语义接地（Li 等, 2025; Gu 等, 2026） | 候选枚举 + 人工确认 |

三类案例最能说明问题：

**隐藏副本。** 同一表单里有两套「保存」按钮，一套可见，一套在 `display:none` 的模板里。选择器取第一个，十有八九命中隐藏副本，结果是「保存成功、记录重复、内容没变」。这不是模型不会推理，而是候选集里混入了不可见元素——正是「召回后必须按可见性选择」的工程版本。

**三层保存。** 表单是「条目 → 板块 → 整页」三层，条目保存只提交这一条，整页保存才提交全部。顺序反了，页面提示成功，条目却没写进去。映射到图上，每条边必须写清作用域与前置条件；只写「点击保存」的图，路径合法但语义错误。

**读到空值。** 点开长文本框，脚本读到 0 个字——不是空，是异步回填未完成。此时若按「追加」逻辑写入，就会用新文本覆盖原文。论文自己承认观测可能在页面完全加载前被捕获（X. Zhang 等, 2026）；WebFovea 的工程结论也是「动作必须回报实际结果，而不是假设成功」（Han, 2026）。这类失败只能靠就绪判据与中止策略解决，换更大的模型无济于事。

## 8 讨论

### 8.1 三类瓶颈，模型规模只影响其中一类

- **拓扑盲**：看不到全局站点结构，靠试错找路。离线建图把它变成检索与最短路。
- **接地错误**：看到了目标，但选错元素或读错状态。可见性、身份与容器约束是工程解。
- **事务缺失**：动作执行了，但无法确认后置条件，或不可逆动作已经生效。回读、作用域与人工闸门是工程解。

模型规模能改善局部推理，却改变不了观测是否完整、元素身份是否稳定、提交是否可回滚。**把执行失败归因于「模型不够大」，是把可观测性问题误当成推理问题。**

### 8.2 验证不对称：从生成改成选择

WebNavigator 的数据给出一个可迁移的结构：候选召回超过 95%，直接取第一名只有 23–64%，而从候选里选择可到 76–97%；8B 选择器接近 GPT-4o（X. Zhang 等, 2026）。这说明「验证比生成容易」——把开放生成改成有限候选上的判别，是提升可靠性的低成本路径。

工程上的对应做法是「先宽召回、再按可见性与容器选择」，以及「写后回读」：回读是一个判别问题，不是生成问题。

### 8.3 基准缺口：表单与事务仍无公认度量

FormFactory 报告字段较多时点击成功率低于 10%、端到端完成率低于 2%（Li 等, 2025）；ClawBench 把评测搬到真实平台并拦截最终提交（Y. Zhang 等, 2026a）。但公开基准仍缺少「多页表单 + 附件 + 提交冻结」的完整任务，也没有系统度量「保存是否落库、快照是否一致、错误能否回滚」。这正是本文案例能补充、但不能替代基准的部分。

## 9 工程判据

**表 5　五条规则、机制与证据**

| 规则 | 针对机制 | 证据 |
|:--|:--|:--|
| 就绪判据用 DOM 事实，不用 sleep | 观测不完整、异步回填 | 论文自认 harness 局限（X. Zhang 等, 2026）；WebFovea 的动作回报（Han, 2026） |
| 召回与选择分离 | 接地错误、隐藏副本 | Recall@30 >95% vs Top-1 23–64%（X. Zhang 等, 2026） |
| 写动作带作用域、前置条件、回读 | 作用域错误、静默失败 | 执行层主导失败（Aghzal 等, 2026; Chung 等, 2026） |
| 危险动作黑名单 + 人工确认 | 不可逆提交、欺骗界面 | block list（X. Zhang 等, 2026）；ClawBench 终端拦截（Y. Zhang 等, 2026a） |
| 建图一次、复用多次 | 拓扑盲、重复探索 | 建图 2–317 分钟、零 token（X. Zhang 等, 2026） |

一句话：**先定义状态，再谈动作；没有回读的保存不算保存。**

## 10 效度威胁与边界

1. **构念效度**：本文用「失败类型」而不是「失败率」。案例未统一埋点，会话长度与任务数不可比，任何百分比都会制造虚假精度。
2. **内部效度**：没有对照组，也没有随机化；规则与改进是工程迭代的产物，不能把「改完之后变好」单独归因于某一条规则。
3. **外部效度**：案例集中在中国招聘门户与桌面浏览器，界面框架涉及 Ant Design、Element Plus、Phoenix、layui 等；换行业、换框架、换移动端未必成立。
4. **结论效度**：编码为单评审人，证据来自事后笔记与截图，存在回忆偏差；平台改版会让旧结论失效，需要重新验证。
5. **文献效度**：只检索 arXiv、单评审人、部分为预印本；未覆盖 ACM/IEEE/CNKI，可能遗漏工业界报告。
6. **方法边界**：canvas 渲染的页面没有可解析结构；交互图解决「点哪里」，不解决「填什么」；建图成本对低频任务不划算。

## 11 结论

网页智能体的研究重心正在从「能不能找到页面」转向「到了页面能不能做对」。导航层已经出现确定性解法：离线结构 + 检索 + 寻路；执行层仍停留在提示工程与经验规则，缺少基准、缺少事务语义。对工程实践而言，可靠路线是：**把环境知识外部化成可检查的结构，把每个写操作变成可回读验证的事务，把不可逆动作交还给人。** 本文的案例与文献扫描支持这一路线，但不能替代受控基准——后者仍是开放问题。

## 参考文献

- Aghzal, M., Stein, G. J., & Yao, Z. (2026). *Why do LLM-based web agents fail? A hierarchical planning perspective*. ACL 2026. https://arxiv.org/abs/2603.14248
- Chung, J., Byun, J., Vineet, V., & Kim, S. J. (2026). *Where did it go wrong? Process-level evaluation of web agents with semantic state tracking*. COLM 2026. https://arxiv.org/abs/2606.15673
- Dalmia, A., Midha, S., & Doshi, J. (2026). *FormBharo: Designing and evaluating a voice agent for conversational form filling in rural India*. arXiv. https://arxiv.org/abs/2608.06027
- Deng, X., Gu, Y., Zheng, B., et al. (2023). *Mind2Web: Towards a generalist agent for the web*. NeurIPS 2023 Datasets and Benchmarks. https://arxiv.org/abs/2306.06070
- Drouin, A., Gasse, M., Caccia, M., et al. (2024). *WorkArena: How capable are web agents at solving common knowledge work tasks?* ICML 2024. https://arxiv.org/abs/2403.07718
- Gu, L., Xiong, Y., Tang, Z., et al. (2026). *CRAFT: An agentic spreadsheet form filling system with template awareness*. arXiv. https://arxiv.org/abs/2610.04437
- Han, J. (2026). *WebFovea: When the model is right but the click is wrong — Reliable round trips for vision-based web agents on live websites* (Technical report). arXiv. https://arxiv.org/abs/2610.03036
- He, H., Yao, W., Ma, K., et al. (2024). *WebVoyager: Building an end-to-end web agent with large multimodal models*. ACL 2024. https://arxiv.org/abs/2401.13919
- Jang, L. K., Koh, J. Y., Fried, D., et al. (2026). *Odysseys: Benchmarking web agents on realistic long horizon tasks*. arXiv. https://arxiv.org/abs/2604.24964
- Li, B., Wang, Y., Fei, H., et al. (2025). *FormFactory: An interactive benchmarking suite for multimodal form-filling agents*. In Proceedings of the 33rd ACM International Conference on Multimedia (MM '25). https://doi.org/10.1145/3746027.3758285
- Wu, J., Yin, W., Jiang, Y., et al. (2025). *WebWalker: Benchmarking LLMs in web traversal*. ACL 2025. https://arxiv.org/abs/2501.07572
- Xue, T., Qi, W., Shi, T., et al. (2025). *An illusion of progress? Assessing the current state of web agents*. COLM 2025. https://arxiv.org/abs/2504.01382
- Yao, S., Zhao, J., Yu, D., et al. (2023). *ReAct: Synergizing reasoning and acting in language models*. ICLR 2023. https://arxiv.org/abs/2210.03629
- Yu, X., Peng, B., Vajipey, V., et al. (2025). *ExACT: Teaching AI agents to explore with reflective-MCTS and exploratory learning*. ICLR 2025. https://arxiv.org/abs/2410.02052
- Zhang, X., Han, Y., Qi, J., et al. (2026). *WebNavigator: Global web navigation via interaction graph retrieval*. NeurIPS 2026. https://arxiv.org/abs/2603.20366
- Zhang, Y., Ma, Z., Ma, Y., et al. (2025). *WebPilot: A versatile and autonomous multi-agent system for web task execution with strategic exploration*. AAAI 2025. https://arxiv.org/abs/2408.15978
- Zhang, Y., Wang, Y., Zhu, Y., et al. (2026a). *ClawBench: Can AI agents complete everyday online tasks?* arXiv. https://arxiv.org/abs/2604.08523
- Zhang, Y., Hua, Y., Wei, C., et al. (2026b). *Don't click that: Teaching web agents to resist deceptive interfaces*. ACL 2026. https://arxiv.org/abs/2605.09497
- Zhou, A., Yan, K., Shlapentokh-Rothman, M., et al. (2023). *Language agent tree search unifies reasoning, acting, and planning in language models*. arXiv. https://arxiv.org/abs/2310.04406
- Zhou, S., Xu, F. F., Zhu, H., et al. (2024). *WebArena: A realistic web environment for building autonomous agents*. ICLR 2024. https://arxiv.org/abs/2307.13854
