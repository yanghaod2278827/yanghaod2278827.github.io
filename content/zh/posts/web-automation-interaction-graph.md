---
title: AI 操作网页：导航只是前半程
slug: web-automation-interaction-graph
date: 2026-11-30T11:40:00+08:00
lastmod: 2026-12-04
tags: ["AI Agent", "网页自动化", "浏览器"]
categories: ["工具"]
cover:
  image: /images/covers/zh/web-automation-interaction-graph.png
  hidden: true
  alt: ""
  caption: ""
summary: 让 agent 操作网页，问题常被说成「模型不够聪明」。新论文把它拆成两层：找路只占失败的 12%，落地占 59%。前者可以靠离线建图变成检索问题，后者仍然要回到执行细节——这正是我在自动化填表里反复翻车的地方。
---

> **摘要**：让程序操作网页时，失败常被归咎于模型不够聪明。本文借 WebNavigator 论文的交互图框架，把问题拆成「找页面」与「在页面上做事」两段：离线建图把导航变成检索，失败中检索只占 12.4%，执行错误占 58.7%。结合我在企业表单自动化中遇到的隐藏副本、多层保存、异步回填与索引漂移，归纳出就绪判据、召回与选择分离、写动作带回读验证、危险动作黑名单、建图复用五条可迁移规则。结论是：难点不在找路，而在落地，落地依赖状态判据与回读验证。
>
> **关键词**：网页自动化；AI Agent；交互图；就绪判据；回读验证

## 1 引言

让程序操作网页，是这两年被大模型重新点燃的问题。本文从一个具体的论文框架出发，结合我自己在网申表单上的翻车记录，说明瓶颈到底落在哪一段。

## 2 三个症状

不管用 RPA 还是大模型 agent，让程序操作网页，翻车基本是这三种：**找不到**（元素明明在屏幕上，脚本查不到）、**点不准**（点了一个同名但看不见的副本）、**存不住**（提示保存成功，刷新后内容没了）。

直觉会怪模型不够聪明。WebNavigator（Zhang 等, 2026）给了另一种拆法：**先把「找页面」和「在页面上做事」分开算账。**

## 3 论文给的框架

作者（Zhang 等, 2026）把问题命名为**拓扑盲**：agent 每一步只能看到当前这一屏，看不到整个网站的全局结构，只能走一步看一步。

解法是离线把站点走一遍，建一张**交互图**：节点是页面状态（截图 + DOM + 无障碍树），边是「在状态 A 执行动作 a 会到状态 B」。建图完全靠规则，**零 token**；而且只探索父子 DOM 差集里「新出现」的可交互元素，避免重复。线上做任务时变成三步：检索候选页面 → 用多模态模型从候选里选一个 → 在图上算最短路直接「传送」过去。对外只暴露 6 个动作，跨站切换都封进一个 `navigate(domain, query)`。

数字很直白：多站任务成功率 72.9%；**失败里检索只占 12.4%，执行错误占 58.7%**——把页面找对了，填还是填错。

## 4 相关工作

这条线大致分三支。**评测**：WebArena 用五个可复现站点立了标准，WorkArena 把它推进企业软件（Drouin 等, 2024）；而 Online-Mind2Web 在 136 个真实站点上发现，离线分数会显著高估实力，称之为"进步幻觉"（Xue 等, 2025）。**导航**：一派人做在线搜索（MCTS、反思），另一派人把网站结构固化成知识——WebWalker 用多层子页遍历（Wu 等, 2025），WebNavigator 直接建交互图。**执行**：过程级评测（三层规划分析、WebStep 的语义状态跟踪）给出了同一个结论——低层执行才是主要瓶颈（Aghzal 等, 2026; Chung 等, 2026）。也就是说，WebNavigator 属于"结构"路线，而它自报的执行失败占比，与独立的过程评测能对得上。

## 5 翻车现场

我在一套企业表单系统上踩过的坑，恰好能对上这篇论文的每一节：

**隐藏副本。** 同一个表单里有两套「保存」按钮，一套可见，一套在 `display:none` 的模板里。凭选择器去点，十有八九点到隐藏那套，于是「保存成功、记录重复、内容没变」。论文（Zhang 等, 2026）的做法是只操作**父子 DOM 差集里新出现的元素**——隐藏副本是从父页继承来的旧节点，根本不在候选里。

**三层保存。** 表单是「条目 → 板块 → 整页」三层结构，条目保存只提交这一条，整页保存才提交全部。顺序反了，页面提示成功，条目却没写进去。映射到图上，就是每条边必须写清**作用域**（item / section / global）和**前置条件**（先存条目，再存整页）。

**读到空值。** 点开一个长文本框，脚本读到 0 个字——不是真的空，是异步回填还没完成。论文在局限一节里承认了同一类问题：*观测可能在页面完全加载之前就被捕获*。这不是模型笨，是「就绪」没定义好。

**索引漂移。** 表单加一行之后，所有「第 n 个元素」的定位全变了。论文的做法是按 XPath 求结构指纹，DOM 结构一变就是新节点——听起来像加分项，其实是保命项。

## 6 推广到一般网页操控

把上面的经验抽出来，与具体站点无关：

1. **就绪判据用 DOM 事实，不用 sleep。** 元素出现且尺寸大于 0，或者 DOM 前后比对出现新的可交互元素——后者正好也治「弹层卡在动画第一帧」这类怪现象。
2. **召回与选择分开。** 先宽召回候选（打印各自的可见性、坐标、所属容器），再选一个。论文的数据很说明问题：候选里包含正确答案的比例超过 95%，直接取第一名却只有 23%–64% 是对的。
3. **每个写动作都带作用域、前置条件、回读验证。** 保存之后重新加载或读接口比对；没有回读的保存不算保存。
4. **危险动作进黑名单。** 删除、提交、支付这类不可逆操作，探索阶段就不该碰；执行时走人工确认。论文的 block list 和 human-in-the-loop 是同一个意思，只是它写在论文里，现实里写进流程。
5. **建图一次，复用多次。** 论文里建一个站点的图要 2–317 分钟，完全靠规则、可复用。高频重复的流程值得先建图；一次性的任务不如直接手点。

## 7 判据

**先定义状态，再谈动作；没有回读的保存不算保存。** AI 操作网页的难点不在找路，而在落地——而落地的本质是「状态就绪判据 + 回读验证」，不是更大的模型。

两处它管不到：依赖 canvas 渲染的页面没有可解析的结构，这套方法无效；它能解决「点哪里」，解决不了「填什么」——字段的语义（比如「方向」到底是培养方案名还是研究课题）仍然是人的活。

## 参考文献

- Aghzal, M., Stein, G. J., & Yao, Z. (2026). *Why do LLM-based web agents fail? A hierarchical planning perspective*. ACL 2026. https://arxiv.org/abs/2603.14248
- Chung, J., Byun, J., Vineet, V., & Kim, S. J. (2026). *Where did it go wrong? Process-level evaluation of web agents with semantic state tracking*. COLM 2026. https://arxiv.org/abs/2606.15673
- Drouin, A., Gasse, M., Caccia, M., Laradji, I. H., Del Verme, M., Marty, T., Boisvert, L., Thakkar, M., Cappart, Q., Vázquez, D., Chapados, N., & Lacoste, A. (2024). *WorkArena: How capable are web agents at solving common knowledge work tasks?* ICML 2024. https://arxiv.org/abs/2403.07718
- Wu, J., Yin, W., Jiang, Y., Wang, Z., Xi, Z., Fang, R., Zhang, L., He, Y., Zhou, D., Xie, P., & Huang, F. (2025). *WebWalker: Benchmarking LLMs in web traversal*. ACL 2025. https://arxiv.org/abs/2501.07572
- Xue, T., Qi, W., Shi, T., Song, C. H., Gou, B., Song, D., Sun, H., & Su, Y. (2025). *An illusion of progress? Assessing the current state of web agents*. COLM 2025. https://arxiv.org/abs/2504.01382
- Zhang, X., Han, Y., Qi, J., Liu, X., Meng, K., Xie, M., Wu, Z., & Dai, X. (2026). *WebNavigator: Global web navigation via interaction graph retrieval*. arXiv. https://arxiv.org/abs/2603.20366
