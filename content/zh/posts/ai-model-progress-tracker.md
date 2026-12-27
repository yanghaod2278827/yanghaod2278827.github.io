---
title: AI 模型进展怎么读：七家厂商 2025–2026 前沿能力与版本轨迹（持续更新）
slug: ai-model-progress-tracker
date: 2026-12-15T15:45:00+08:00
lastmod: 2026-12-27T15:45:13.703804
tags: ["数据核验", "工具"]
categories: ["工具"]
cover:
  image: /images/covers/zh/ai-model-progress-tracker.png
  hidden: true
  alt: ""
  caption: ""
summary: 2026 年 AI 模型版本更新密集，命名与口碑噪音很大。本文用 Artificial Analysis Progress Index v1（统一能力标尺）追踪 OpenAI、Anthropic、Google、DeepSeek、MiniMax、Kimi、智谱七家：截至 2026-12-27，共 156 个收录模型、72 次前沿刷新；给出最新前沿、逐家版本轨迹、四条读榜判据，以及本文后续持续更新的方法。
---

> **摘要**：社交平台上的模型版本梗图能传递情绪，却回答不了“谁在什么时候领先、领先多少”。本文使用 Artificial Analysis Progress Index v1（覆盖 2022 年以来模型的统一能力量表）对七家厂商做同尺横比：取每家当时已发布模型中的最高分，重建 2025-01 至 2026-12 的前沿阶梯。截至 2026-12-27，七家前沿依次为 OpenAI 368.9、Anthropic 366.8、Google 358.9、MiniMax 337.9、Kimi 336.8、DeepSeek 332.9、智谱 328.8；2026 年内七家共刷新前沿 45 次，Google 中位刷新间隔 28 天最快，Kimi 68 天最慢。文章同时说明两套 AA 指数不可混用、开源落后约三个月的读法，以及本文的更新机制。
>
> **关键词**：AI 模型进展；Artificial Analysis；统一标尺；版本轨迹；持续更新

## 1 引言

2026 年的模型发布节奏很难用“半年一代”概括：OpenAI 的 GPT-6 在一年内走到 6.3，版本名在 Astra、Sol、Terra、Luna 之间交替；Anthropic 在 Opus 之外又立起 Fable 高端线；Google 的 Gemini 4 用 Argon、Carbon、Hydrogen、Neon 四个元素名连发；DeepSeek、MiniMax、Kimi、智谱则在 V4.1、M4、K3.1 Pro、GLM-5.4 上持续加码。版本越出越快，社交平台上的评价也越走越两极化：一张“模型版本表情包”能刷屏，但表情代替不了数字。

本文想回答一个具体问题：**如果把七家厂商放到同一把尺子上，2025 到 2026 年它们各自前进了多少，谁在领先，读者该怎么读这些数字？** 数据来自 Artificial Analysis 的 Progress Index v1，抓取于 2026-12-27；它是一套覆盖 2022 年以来模型、标定后跨时间可比的统一能力量表（Artificial Analysis, 2026a）。在七家里，2025-01-01 至 2026-12-27 共收录 156 个模型，其中 72 次刷新了各自的“厂内纪录”。

本文不是一次性快照，而是**持续更新**的实验：数据、图 1、图 2 与表 2 都能由快照重新生成，更新流程与更新记录见第 9 节。

## 2 先把问题拆成四个

一篇覆盖七家、跨两年的综述容易写成版本流水账。先把要回答的东西拆开：

**表 1　本文要回答的四个问题**

| 问题 | 判据 | 结论 |
|:--|:--|:--|
| Q1：用哪套指标横向比才公平？ | 同一量表、同口径、写明快照日 | 用 AA Progress Index v1，不混用 v5（§3） |
| Q2：七家各自走到了哪、涨了多少？ | 每家当时已发布模型的最高分 | 前三 358.9–368.9；其余 328.8–337.9（§4） |
| Q3：刷新节奏和社区口碑怎么读？ | 前沿刷新间隔、分数与评价的对照 | 分数 ≠ 体感；开放权重落后约 3 个月（§5–§6） |
| Q4：这篇怎么一直更新、边界在哪？ | 快照可再生、更新留痕、局限写清 | 见 §7–§9 |

## 3 口径：为什么用 Progress Index v1

**3.1 指标定义。** Artificial Analysis Progress Index v1 把 2022 年以来发布的语言模型放在同一能力标尺上，用项目反应理论（IRT）估计难度与能力参数，分数跨年份可比（Artificial Analysis, 2026a）。按其官方口径，“实验室曲线”展示该实验室在各时间点可用的模型中得分最高者，并且每个模型取在不同 effort 设置下得分最高的变体。本文沿用同一规则：只取 `creatorSlug` 为 openai、anthropic、google、deepseek、minimax、kimi、zai 的七组模型，按发布日期排成阶梯，某厂商在某日期之后的当前分数，等于该日期前所有已发布模型中的最高分。

**3.2 为什么不混用 AA Intelligence Index v5。** AA 还有一套更常被新闻引用的综合指数 Intelligence Index。v5 于 2026-10-27 发布，把 9 项评测按四个等权类别合成；不同大版本之间的分数**不可比**（Artificial Analysis, 2026b；Zhou, 2026）。两套尺子给出的快照并不一致：按 2026-12-09 的 v5 榜单，Claude Fable 5.2（max）以 65.0 分居首，GPT-6.2 Astra 62.0 分、Gemini 4 Neon 62.0 分紧随（Zhou, 2026）；而按 2026-12-15 的 Progress Index v1，GPT-6.3 Astra 以 368.5 分排在 Claude Fable 5.2（366.3）之前。差异的一部分来自时间：GPT-6.3 Astra 于 12-11 发布，12-09 的 v5 快照还没收录它。把两套榜单上的数字直接放一起比较，或者把不同日期的快照混在一张表里，都是误读的来源。

**3.3 数据与细节。** 快照来自 Progress Index 页面内嵌的模型表，页面共列出 533 条带 `progressIndex` 的模型记录；本文七家、2025-01-01 之后共 156 条，之前用于确定起点基线的记录另计入。发布日期取 AA 记录的 `releaseDate`；同一模型若有多个 effort 条目，取分数最高者；模型名后缀 `(max)`、`(xhigh)`、`(high)` 表示 AA 实测所用档位。上一版（2026-12-15）里 DeepSeek V4.1-Flash-1214 尚未被 AA 收录；本版快照已把它计入（332.9，12-14），DeepSeek 前沿随之进入第二梯队下沿。

## 4 2025–2026 全景：七家前沿曲线

截至 2026-12-27 的前沿快照见图 1：OpenAI、Anthropic、Google 三家把持第一梯队，彼此只差 10.0 分；MiniMax、Kimi、DeepSeek、智谱构成第二梯队，彼此相差 9.1 分。

<figure>
<img src="/images/posts/ai-model-progress-tracker/zh/fig1-latest-frontier.png" alt="七家厂商截至 2026-12-27 的 AA Progress Index v1 前沿分数柱状图">
<figcaption>图 1　七家厂商的最新前沿模型分数（AA Progress Index v1，截至 2026-12-27）
<p>口径：每家取 AA 已收录模型中的最高 `progressIndex`，数值为第三方实测，非厂商自报。</p>
</figcaption>
<!-- fig-values: 368.9,366.8,358.9,337.9,336.8,332.9,328.8 -->
</figure>

**图 1 的读法。** 柱高差就是前沿差：OpenAI（368.9）、Anthropic（366.8）、Google（358.9）非常接近；第三名与第四名之间出现 21.0 分的台阶，之后四家落在 328.8–337.9 分区间。需要注意柱状图以 0 为基线，视觉差距被压缩；精确数值见表 2。

<!-- AUTO-TABLE-START -->
**表 2　截至 2026-12-27 的七家前沿模型**

| 厂商 | 前沿模型 | 分数 | 发布日期 |
|:--|:--|--:|:--|
| OpenAI | GPT-6.3 Astra（max） | 368.9 | 2026-12-11 |
| Anthropic | Claude Opus 5.6（max） | 366.8 | 2026-12-21 |
| Google | Gemini 4 Neon（xhigh） | 358.9 | 2026-11-18 |
| MiniMax | MiniMax-M4（max） | 337.9 | 2026-12-03 |
| Kimi | Kimi K3.1 Pro（max） | 336.8 | 2026-10-23 |
| DeepSeek | DeepSeek V4.1 Flash 1214（max） | 332.9 | 2026-12-14 |
| 智谱 | GLM-5.4（max） | 328.8 | 2026-12-02 |
<!-- AUTO-TABLE-END -->

把时间轴展开，就是图 2：上半部分是七家的前沿阶梯线，下半部分把七家各拆成一条“版本横带”，淡点是 AA 收录的每一个模型，粗点与阶梯线是刷新厂内纪录的前沿版本，点名只在关键时刻出现。

<figure>
<img src="/images/posts/ai-model-progress-tracker/zh/fig2-frontier-versions.png" alt="七家厂商 2025–2026 前沿能力阶梯曲线与各厂商版本轨迹">
<figcaption>图 2　七家厂商的前沿曲线与 2025–2026 版本轨迹（AA Progress Index v1）
<p>上半：阶梯线 = 截至当日各厂最高分，右侧为 2026-12-27 的最终标签。下半：每条横带对应一家厂商，淡点 = AA 收录的每个模型（取最佳 effort 档），粗点 = 刷新纪录的版本，行尾数字为当前最高分。数据抓取自 artificialanalysis.ai，2026-12-27。</p>
</figcaption>
</figure>

**图 2 的读法。** 三条信息值得先看：第一，2026 年三家美国厂商的阶梯最密，尤其是 9–12 月，Anthropic 与 OpenAI 在 350 分上方交替领先；第二，Google 在 2025-03 有一次全场最陡的单步跳升（+54.9 分），但 2025 下半年几乎横盘，直到 2026-09 的 Gemini 4 Argon 才再次大跳；第三，四家中国厂商的线在 2026 年普遍更平，但 MiniMax 与 Kimi 在 10–12 月先后站上 336–338，是第二梯队里最靠前的两家。

把起点与当前并列，可以看两年的净变化（表 3）。需要说明：MiniMax、Kimi、智谱在 AA 的收录起点晚于 2025-01，其“起点”是它们在榜单上首次出现的模型，不是年初值。

**表 3　七家从起点到 2026-12 前沿的跃迁**

| 厂商 | 起点（分数） | 2026-12 前沿（分数） | 净增 |
|:--|:--|:--|--:|
| OpenAI | o1 227.9（2024-12-05） | GPT-6.3 Astra 368.9 | +141.0 |
| Anthropic | Claude 3.5 Sonnet 170.3（2024-10-22） | Claude Opus 5.6 366.8 | +196.5 |
| Google | Gemini 2.0 Flash 175.7（2024-12-11） | Gemini 4 Neon 358.9 | +183.2 |
| DeepSeek | DeepSeek V3 178.0（2024-12-26） | DeepSeek V4.1 Flash 1214 332.9 | +154.9 |
| MiniMax | MiniMax M1 80k 218.8（2025-06-17） | MiniMax-M4 337.9 | +119.1 |
| Kimi | Kimi K2 212.0（2025-07-11） | Kimi K3.1 Pro 336.8 | +124.8 |
| 智谱 | GLM-4.5 227.7（2025-07-28） | GLM-5.4 328.8 | +101.1 |

## 5 逐家版本轨迹：谁在什么时候刷新了什么

**5.1 OpenAI（GPT）。** 2025 年 OpenAI 的起点是 o1（227.9），4 月 16 日 o3 以 257.8 完成 +29.9 的单步跳升，随后是 GPT-5（271.1）、GPT-5.1（274.9）与 GPT-5.2（294.4）。2026 年节奏加快：GPT-5.3 Codex（300.7，02-05）→ GPT-5.4（309.1，03-05）→ GPT-5.5（320.0，04-23）→ GPT-5.6 Sol（331.7，07-09）→ GPT-6 Astra（351.4，09-03）→ GPT-6.2 Astra（362.5，11-17）→ GPT-6.3 Astra（368.9，12-11）。全年 7 次刷新前沿，中位间隔 52 天。值得注意的错位是 GPT-6.2：分数仍刷新了厂内纪录，但 11 月的早期体验被不少用户吐槽“跑分涨了、体感变差”（网易智能, 2026）；一个月后的 6.3 才被称为一次明显抬升（OpenAI, 2026）。

**5.2 Anthropic（Claude）。** 2025-02-24 的 Claude 3.7 Sonnet 从 170.3 跳到 206.8（+36.5），是 Anthropic 两年内最大单步跃升；年末 Opus 4.5（283.5，11-24）把线推到 280 上方。2026 年 Opus 与 Fable 双线交替：Opus 4.6（295.0）→ 4.7（311.3）→ 4.8（317.3）→ Fable 5（330.1，06-09）→ Opus 5（334.7，07-24）→ Fable 5.1（343.0，09-01）→ Opus 5.5（353.9，09-22）→ Fable 5.2（366.4，11-09）→ Opus 5.6（366.8，12-21）。全年 9 次刷新、中位间隔 42 天，排在 Google 与 DeepSeek 之后。争议并未缺席：9 月 Opus 5.5 发布后不久，开发者社区出现“思考摘要写法突变、推理能力下降”的质疑（Digital Today, 2026），但 11 月的 Fable 5.2 把前沿又抬高了 12.5 分（Anthropic, 2026），12 月 21 日的 Opus 5.6 再以 366.8 分刷新纪录。

**5.3 Google（Gemini）。** 2025-03-25 的 Gemini 2.5 Pro（Mar）从 190.8 跳到 245.7，+54.9 是本文七家样本中最大的单次跳升；随后 3 Pro Preview（289.9，11-18）把线提到 290。2026 年换成了“Flash 小步快跑 + Gemini 4 连发”：3.1 Pro（298.9）→ 3.5 Flash（304.4）→ 3.6 Flash（304.5）→ 3.7 Flash（316.7）→ 3.8 Flash（321.4）→ 4 Argon（344.8，09-30）→ 4 Carbon（353.4，10-28）→ 4 Neon（358.9，11-18）。全年 8 次刷新、中位间隔 28 天，为七家最快。元素名并非都代表升级：4 Hydrogen（346.7，11-12）低于一个月前的 Carbon，社区转述为“快很多但智能让步”（腾讯云开发者社区, 2026）。

**5.4 DeepSeek。** 2024-12-26 的 V3（178.0）之后，R1 在 2025-01-20 以 209.0 完成 +31.0 的开门红，但同期 OpenAI o1 为 227.9，它并没有登顶；“R1 封神”是传播事件，不是分数第一。2025 年后续节点为 R1 0528（230.9）→ V3.1（233.7）→ V3.1 Terminus（247.6）→ V3.2（264.2，12-01）。2026 年有 6 次刷新：V4 Pro（291.5，04-24）→ V4 Flash 0731（307.7，07-31）→ V4 Pro 0813（309.0，08-13）→ V4.1 Flash（318.1，09-10）→ V4.1 Flash 1017（321.1，10-17）→ V4.1 Flash 1214（332.9，12-14），中位间隔 37 天。DeepSeek 的曲线特点不是没有进展，而是发布节奏比头部三家慢、且单步跳幅相对小。

**5.5 MiniMax。** 2025-06-17 的 M1 80k（218.8）入榜，10-26 的 M2（248.0）以 +29.2 单步赶上大部队；2026 年 M2.5（265.4）→ M2.7（271.4）→ M3（292.1，06-01）→ M3.1 Flash（316.6，10-19）→ M4（337.9，12-03），5 次刷新、中位间隔 60 天。M3 曾被媒体描述为“失利”，而 12 月 3 日发布的 M4 被同一篇报道称为让口碑与股价一起反弹的那一版（任晓宁, 2026）。

**5.6 Kimi（月之暗面）。** 2025-07-11 的 K2（212.0）起步，11-06 的 K2 Thinking 以 264.1 完成 +43.1 的大步跳升；2026 年是 K2.5（269.7）→ K2.6（283.8）→ K2.7 Code（286.5）→ K3（319.7，07-16）→ K3.1 Pro（336.8，10-23）。5 次刷新、中位间隔 68 天，是七家里最慢的；但 K3 与 K3.1 Pro 两次单步跳幅分别约 +33.2 与 +17.1 分，属于“憋得久、跳得高”的类型。

**5.7 智谱（GLM）。** 2025-07-28 的 GLM-4.5（227.7）之后：GLM-4.6（242.6）→ GLM-4.7（267.0，12-22）→ GLM-5（280.0，02-11）→ GLM-5.1（284.7）→ GLM-5.2（300.6，06-16）→ GLM-5.3（319.9，08-18）→ GLM-5.4（328.8，12-02），5 次刷新、中位间隔 66 天。若换到 AA Intelligence Index v5 这把尺子上，GLM-5.4（max）42 分，低于 MiniMax-M4 与 Kimi K3.1 Pro 的 47 分（Zhou, 2026）——两把尺子的相对位置大体一致，但数值不能互换。

## 6 比较论证：四个能站得住的观察

**6.1 迭代节奏确实在加快，但各家快法不同。** 2026 年七家合计刷新前沿 45 次、新收录 78 个模型（2025-01 以来共 156 个模型、72 次刷新）。把刷新间隔取中位数：Google 28 天、DeepSeek 37 天、Anthropic 42 天、OpenAI 52 天、MiniMax 60 天、智谱 66 天、Kimi 68 天。快的一头来自“多档位并行 + 小步迭代”（Google Flash 系列、OpenAI Codex/Instant 等子型号），慢的一头则更像“憋一次大版本”（Kimi K3、GLM-5.4）。因此“发布新闻频率”与“前沿分数推进速度”并不是同一件事。

**6.2 开放权重与闭源的差距，用时间表达比用分数更直观。** 到 2026-12-27，开放权重阵营的最高分是 MiniMax-M4（337.9）与 Kimi K3.1 Pro（336.8），与闭源最高的 GPT-6.3 Astra（368.9）相差约 31–32 分（约 8.4–8.7%）。Raschka（2026）用同一套 Progress Index v1 做了另一种换算：Kimi K3.1 Pro 的 337 分，相当于 Claude Fable 5.1 在 93 天前就已达到的水平——也就是说，开放权重前沿落后约三个月（美系开放权重约落后六个月）。在另一把尺子 Intelligence Index v5 上，2026-12-08 的榜单前十被 Anthropic、OpenAI、Google 三家包揽，最高开源模型 MiniMax-M4 与 Kimi K3.1 Pro 以 47 分排在第 12、13 位，与闭源最高的 65 分差 18 分（Ofweek 维科网, 2026；Zhou, 2026）。两套口径一致指向同一方向：差的是数月到半年，而不是“一夜追平”。

**6.3 分数与体感会背离，单一标签要谨慎。** 四个例子都在本年的数据里：GPT-6.2 Astra 在 v1 上把前沿推到 362.5，却被用户吐槽体感变差（网易智能, 2026）；Claude Opus 5.5 在 9 月把前沿推到 353.9，随后陷入“推理下降”争议（Digital Today, 2026）；Gemini 4 Hydrogen 发布后分数 346.7 反而低于 Carbon 的 353.4，是明确的速度/智能取舍（腾讯云开发者社区, 2026）；MiniMax M3 被称“失利”，直到 M4 才把 292.1 推到 337.9（任晓宁, 2026）。这些并不否定综合指数的价值，而是说明它只度量“一组固定任务上的平均能力”，不覆盖成本、延迟、稳定性和具体任务的偏好。对使用方而言，版本差异会直接穿透到工具行为：本机 Claude Code 的内置分类器请求就路由到当前配置的模型，模型一超时它便拦下动作，这类问题在[本地分类器的必要性](/posts/2026/12/local-classifier-necessity/)中有实测记录。

**6.4 命名通胀本身成了读者的负担。** 2026 年出现在榜单上的名字里，有产品线（Opus / Sonnet / Haiku、Fable、Sol / Terra / Luna、Pro / Flash / Codex / Instant）、有元素名（Gemini 4 的 Argon、Carbon、Hydrogen、Neon）、有日期后缀（DeepSeek V4.1 Flash 1017 / 1214）、也有小数位通胀（GPT-5.3 → 5.4 → 5.5 → 5.6，Claude 4.6 → 4.7 → 4.8）。名字既不能比较大小，也不保证“数字大就更强”——Fable 5.2 与 Opus 5.5 的编号就不同轨。唯一可靠的锚是**同一标尺下的分数 + 发布日期 + 档位**。

## 7 判据：读这类 AI 能力榜的四条规则

1. **先看标尺版本和快照日，再看排名。** AA 的 Index 换大版本（例如 v5）后分数不可跨版本比较；即使同一版本，也要写明抓取日期——12-09 的 v5 榜单看不到 12-11 才发布的 GPT-6.3 Astra（Zhou, 2026）。
2. **比“前沿”时用每家最高分，比“划算”时切到目标档位。** 同一厂商常有 Pro/Flash、max/high、Codex/Instant 等多档，混着比会得出相反结论（Artificial Analysis, 2026a）。
3. **分数看趋势，体感看场景。** 一次刷新不等于每个任务都变好；一个版本被吐槽也不等于它的分数会掉头（§6.3 的四个例子）。
4. **开源差距用“落后多少天”说，别跨榜换算。** “落后三个月”（Raschka, 2026）与“v5 差 18 分”（Zhou, 2026）各说各的尺子，放在一起时要点明口径。

## 8 边界与未解

这篇的结论有四个边界。第一，**单指标边界**：Progress Index v1 是综合分，不包含价格、响应速度、上下文长度、安全对齐、多模态生成等维度，也不代表读者自己的具体工作负载。第二，**收录延迟与缺项**：快照抓于 2026-12-27、AA 收录截至 2026-12-21；上一版里尚未收录的 DeepSeek V4.1-Flash-1214（12-14）本版已计入（332.9）；发布日期以 AA 的 `releaseDate` 为准，可能与厂商官宣日有一两天差异。第三，**样本范围**：只跟踪七家，不含 Qwen、xAI、Meta、Mistral 等同样在快速迭代的实验室；把七家当作行业全貌会漏掉变量。第四，**未解问题**：开放权重与闭源前沿之间的约三个月差距会继续收窄还是维持；当智能体（agentic）与多模态权重提高后，综合指数还能不能代表“模型好不好用”。下一期更新的观察点：Anthropic Opus 5.6（366.8）与 GPT-6.3 Astra（368.9）之间 2.1 分的差距会不会翻转、GPT-6.3 在 v5 上的分数、以及是否有新模型超过 GPT-6.3 Astra。

## 9 持续更新：本文怎么维护

本文从 2026-12-15 首次发布起持续更新。每次更新遵守同一套流程，确保数字可追溯、图表可复现：

1. 在 `AI模型进展追踪` 项目刷新快照（`data/raw/YYYYMMDD-aa_progress_index.json`）；
2. 运行 `scripts/sync_blog_post.py`，重算七家前沿与表 2，并按最新快照重画图 1（Origin 规格）与图 2 的中英两版；
3. 运行 `blog_fig_origin.py` 生成图 1 的 `.opju` 与网页 PNG；
4. 在 `personal-site` 本地构建并按发布闸门自检，确认后推送；同时在表 4 记录本次更新、更新 front matter 的 `lastmod`。

**表 4　更新记录**

| 日期 | 更新内容 |
|:--|:--|
| 2026-12-15 | 首次发布：AA Progress Index v1 快照（收录至 2026-12-11）；七家前沿、151 个模型、70 次前沿刷新；图 1–2 |
| 2026-12-27 | 快照更新（收录至 2026-12-21，533 条记录 / 七家 156 个模型 / 72 次前沿刷新）：Anthropic 前沿换成 Claude Opus 5.6（366.8，12-21），DeepSeek 换成 V4.1 Flash 1214（332.9），六家分数小幅重算；表 2、图 1–2、摘要与正文同步更新 |

对读者而言，判断这篇是否“新鲜”只需看两处：图 1 与图 2 里写的抓取日期，以及表 4 的最后一行。如果快照日期距今天超过两周，欢迎把本文当作历史版本看待，或提醒作者更新。

## 参考文献

- 任晓宁. (2026). *MiniMax 大反弹背后*. 经济观察报. https://news.qq.com/rain/a/20261213A07J9J00
- 网易智能. (2026). *GPT-6.2 来了：跑分涨了，老用户却大呼失望*. 网易新闻. https://m.163.com/news/article/LC1A8L3S00097U7T.html
- 腾讯云开发者社区. (2026). *用完 Carbon 再切 Hydrogen：谷歌这次总算回归正常了*. 腾讯云. https://cloud.tencent.cn/developer/article/2782955
- Anthropic. (2026). *Introducing Claude Opus 5*. https://www.anthropic.com/news/claude-opus-5
- Artificial Analysis. (2026a). *Artificial Analysis Progress Index v1* [Data set]. https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index
- Artificial Analysis. (2026b). *Announcing Artificial Analysis Intelligence Index v5*. https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5
- Digital Today. (2026). *Claude Opus 5.5 陷“推理能力下降”争议：开发者称思考摘要展示方式突变*. https://www.digitaltoday.co.kr/cn/view/124100/claude-opus-55-suspected-drop-in-reasoning-performance
- Google. (2026). *Gemini model versions and lifecycle*. Google Cloud Documentation. https://docs.cloud.google.com/gemini/platform/models/model-versions
- Ofweek 维科网. (2026). *中国模型全部跌出前 10，中美的 AI 差距又拉大了？*. https://iot.m.ofweek.com/2026-12/ART-132200-8420-30715834.html
- OpenAI. (2026). *Model release notes*. OpenAI Help Center. https://help.openai.com/en/articles/9624314-model-release-notes
- Raschka, S. (2026). *How far behind are open-weight models?* Sebastian Raschka's Blog, December 2. https://sebastianraschka.com/blog/2026/how-far-behind-are-open-weight-models.html
- Z.ai. (2026). *New released*. https://docs.z.ai/release-notes/new-released
- Zhou, B. (2026). *Artificial Analysis Intelligence Index v5 scores*. Benchmark Almanac. https://www.benchmarkalmanac.com/benchmarks/artificial-analysis-intelligence-index/
