---
title: 把一天的工作，自动变成已完成的任务
slug: claude-worklog-dida
date: 2026-11-13
lastmod: 2026-12-18
aliases: ["/posts/2026/12/didasync-restamps-completed-time/"]
tags: ["Claude Code", "自动化"]
categories: ["工具"]
cover:
  image: /images/covers/zh/claude-worklog-dida.png
  hidden: true   # 方形设计封面不适合当 PaperMod 横幅；保留给 og:image
  alt: ""
  caption: ""
summary: 转录里只有和 Claude 的对话，可一天里大部分活是在 Word、Origin、MATLAB 里干的。缺的那一半，得从文件时间戳里找。
---

> **摘要**：本文描述一条把每日工作自动转成已完成任务的流水线：以 Claude Code 会话转录作为「意图」证据，以文件修改时间作为「行为」证据，两者交叉后由一次模型调用完成归类与计时，再把结果写回滴答清单并同步进 Obsidian 日记。文中给出两处实测教训——编排器不应内置启发式判断，统计数字必须由脚本从原始证据算出——并把「记录被另一个同步插件改掉」这件事拆开：DidaSync 的「反向完成」记账会把不在远端活跃列表里的旧待办重新推给「完成」接口，服务端随即把 `completedTime` 刷成当前时刻；文中给出三条可复现的判定标志、把完成时间改回去的修法，以及写入端拦截同类异常的护栏。
>
> **关键词**：工作日志；证据交叉；Claude Code；任务自动化；Obsidian

## 1 引言

我用 Claude Code 之后，逐渐有了一个需求：**知道今天到底干了什么**。不是为了汇报，是因为一周过去以后经常想不起来这几天推进了哪件事。

最直接的做法是读 Claude Code 的转录文件（Anthropic, 2026）——但它只记录我和模型的对话。而一个做实验的人，一天里大部分时间是在 Word 里改稿、在 Origin 里画图、在 MATLAB 里调参数，这些事在转录里一个字都不会留下。

所以 [claude-worklog-dida](https://github.com/yanghaod2278827/claude-worklog-dida) 用了两个证据源。

## 2 两个证据源

**一、转录**：从当天的 Claude 会话里抽出我发过的每条消息。这是「我打算做什么」的线索。

**二、文件时间戳**：全盘扫一遍文件的修改和创建时间。第一次全量扫描大约 140 万个文件、70 秒左右，之后会收敛到「热目录」。这是「我实际做了什么」的线索。

两个证据交叉，一条任务才有像样的开始和结束时间。而且文件证据会自动打上 `[human]` / `[likely automated]` 标签——被脚本批量改过的文件不该算成我干的活。

不过批量改动并不总是噪声。2026-12-15 我整理整个 D 盘：重命名 16 个顶层目录、批量更新 1772 个文本文件里的路径引用。这些写入集中在同一秒、散布在几十个目录，按旧规则会被全部标成自动文件，整场整理在证据里几乎隐形——归档只留下一条「规范大论文文件夹」的小范围记录。现在的做法是让 `fs_evidence.py` 单独输出一段「批量写入提示」（多少文件、多少个目录、常见扩展名与文件名），再由提示词判断：会话里用户明确要求批量整理时，这段就是该整理工作的规模证据，并且整理范围不同必须拆成独立任务；根目录自身 mtime 的变化也会作为目录变动保留下来。

## 3 编排器不做判断

整个流程每小时跑一次：定时任务 → 抽转录 + 扫文件 → 一次 `claude -p` 调用 → 写回滴答清单的「已完成」（Dida365, 2026）→ 再同步进 Obsidian 当天的日记块。

设计上只有一条规则：**编排器不做任何判断，判断全部交给那一次模型调用**，规则写在提示词文件里（公开仓库按语言分为 `worklog_prompt.zh.md` / `worklog_prompt.en.md`）。怎么归类、时间怎么定、哪些算同一件事，都是提示词的事。想改行为就改提示词，不用动代码——这条约束是我在写第二版的时候才想明白的，第一版把一堆启发式规则写进了 Python，结果每调一次都像在做手术。

反向同步也做了：如果我在日记里手写了一条「上午核对了昨天的实验数据」，脚本会把它补成一条已完成的任务，而不是让两种记录各说各话。

## 4 数字是算出来的

每周日的周总结里，所有统计数字——完成了几件事、各类任务占比、最长的连续工作时段——都由 `weekly_extract.py` 从原始证据直接算，模型只负责写文字。这件事我踩过坑：让模型「总结一下这周的数据」，它给出的数字看着合理，但和原始记录对不上。现在提示词里明确写了「你只能引用脚本算好的数字」。

一次带活动的运行大约花 ¥0.15–1.0（随当天文件证据量浮动），周总结约 ¥0.23。没有活动的整点会在扫描后直接退出，不会调模型。

## 5 记录也可能被别人改掉：插件的「反向完成」

发布之后才遇到一个很反直觉的坑：2026-11-18 起，日记的 `<!-- dida365 -->` 块里连续两天出现一条没有时刻前缀的条目，标题像一个 2026-07-23 建的旧待办，完成时间却被记成了「今天」。标题是我这个月压根没碰过的东西。

### 5.1 现象：一条不该出现的「已完成」

异常条目有三个特征：

- 没有时刻前缀（正常条目都带「09:30–10:15」这类区间）
- `completedTime` 远晚于 `createdTime` 与 `dueDate`
- 任务多半是 `isAllDay=true`、`content` 为空的手建任务

连续两天出现，说明不是一次性写入错误，而是有东西在周期性重推。

### 5.2 排查：不是脚本，也不是模型

先排除本机自动化。翻遍全部 Claude 转录，该任务 id 只出现在**只读查询结果**里，没有任何 `batch_update_tasks` 或 `update_task` 的调用参数——日志脚本没有改它。

再排除模型编造。日志流水线的提示词明确禁止引用脚本没算过的数字与条目，而且异常条目的 id 与滴答服务端一致，不是模型生成的文本。

剩下唯一在跑的就是 Obsidian 的同步插件。

### 5.3 根因：DidaSync 的「反向完成」

DidaSync v1.7.6 的 `apiClient.updateTaskInDidaList()` 末尾有一段（Obsidian-DidaSync, 2026）：

```
if (task.status === 2)
  await this.completeTaskInDida(task)
```

它调用滴答的 `POST /open/v1/project/{id}/task/{id}/complete`（Dida365, 2026）。服务端收到这个请求，会把 `completedTime` 刷成**当前时刻**——不管这个任务原本是哪天完成的。

配合它的「反向完成」记账（`markExtraTasksAsCompleted` / `reverseCompletionMeta[].missingStreak`）就更清楚了：插件会把**不在远端活跃列表**里的本地任务重新完成并重推。已完成的任务恰好都不在活跃列表，于是旧任务周期性以「今天完成」复活。这台机器上 `autoSync=true`、`syncInterval=5` 分钟，一直在跑。

### 5.4 判据：三条能复现的标志

1. `completedTime` 远晚于 `createdTime` / `dueDate`，且任务是全天、内容为空的手建条目
2. `ObsidianVault/.obsidian/plugins/didasync/data.json` 里 `reverseCompletionMeta[<didaId>].lastMissingAt` 与新完成时间只差几秒
3. 全部 Claude 转录里，该任务 id 只出现在只读查询中

三条同时成立，基本可以判定是插件改写，而不是「真的今天做完」。

### 5.5 修法：把完成时间改回去

现成脚本（默认只读，加 `--apply` 才写）：

```bash
python3 scripts/tools/fix_task_completed_time.py \
  --date 2026-11-18 --title <关键字>
```

它把完成时间改回 `createdTime` 的时分秒并落在原计划日。改完下一轮同步，条目会自动掉出当日日记块；**历史日期的日记块要手改**，脚本不动旧文件。

两个连带坑：

- MCP 的 `update_task` 参数是 `{task_id, task:{...}}`，`task` 里必须带 `projectId` 与 `etag`，否则报 `resource_not_found`
- `list_completed_tasks_by_date` 未必按 `fromDate/toDate` 过滤，传七月的日期也可能返回今天的列表——复核只能看「当前列表里还有没有它」

### 5.6 护栏：在写入端拦住它

根因在第三方插件，改不了它的代码，所以在自己的写入端加一条规则：

> `createdTime` 比 `completedTime` 早 30 天以上、`content` 为空、当天既没有对应会话也没有文件证据 → 判为异常。

异常任务不改任何字段、不进日记块，只在日志里留一行 `ANOMALY: <id> | <标题> | created=… completed=…`，由编排脚本汇总成 `data/anomalies_<日期>.txt`。另配了一个小工具，把被改写的完成时间还原到原计划日。

取舍要说清楚：真正「几个月前建、今天才做完」的长期待办也会被挡在日记块外（滴答里仍有记录）。这个代价我接受——错记一条今天的工作，比漏记一条更糟。

这恰好是「证据交叉」的用处：一条记录如果既找不到对应的对话，也找不到对应的文件时间戳，它就不该记在今天账上。

## 6 它做不到什么

- 只覆盖**有本地痕迹**的工作。开会、看文献、打电话，除非我写进日记，否则它是看不见的
- Windows only（编排是 PowerShell + 计划任务，Python 部分是跨平台的）
- Claude Code 的转录只保留约 30 天，更早的空档补不回来

我发布这个项目的时候把它标成了 experimental。它解决的只是我一个人的问题，脱离「Windows + 滴答清单 + Obsidian」这套组合，它能提供的价值会打折扣。但如果你刚好也在这套组合里，`-DryRun` 跑一遍大概十分钟就能判断它适不适合你。

## 7 小结

异常记录的判据不是「完成时间看起来不对」，而是**三个证据源同时指向插件**：服务端字段、插件本地状态、以及「本机自动化从未写过它」。缺任何一条，都不该急着改数据。

## 参考文献

- Anthropic. (2026). *Claude Code documentation*. https://code.claude.com/docs/en/overview
- Dida365. (2026). *Dida365 open API*. https://developer.dida365.com/
- Obsidian. (2026). *Obsidian*. https://obsidian.md/
- Obsidian-DidaSync. (2026). *DidaSync* (Version 1.7.6) [Computer software]. https://github.com/CYZice/Obsidian-DidaSync
