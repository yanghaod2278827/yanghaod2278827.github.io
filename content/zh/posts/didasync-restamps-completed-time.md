---
title: 几个月前的待办，怎么被记成了今天完成
slug: didasync-restamps-completed-time
date: 2026-12-06T12:00:00+08:00
lastmod: 2026-12-10
tags: ["知识管理"]
categories: ["工具"]
cover:
  image: /images/covers/zh/didasync-restamps-completed-time.png
  hidden: true
  alt: ""
  caption: ""
summary: 日记块里冒出一条几个月前建的待办，完成时间却是今天。不是脚本写的，也不是模型编的——是同步插件把「完成」又发了一次。
---

> **摘要**：Obsidian 日记的任务块里出现了一条几个月前建的旧待办，完成时间却是当天。排查排除了日志脚本与模型，定位到同步插件 DidaSync 的「反向完成」记账：它会把不在远端活跃列表里的本地任务重新标记完成，服务端随即把 `completedTime` 刷成当前时刻。本文给出三条可复现的判定标志、一个按日期回改完成时间的修法，以及在写入端拦截同类异常的护栏。
>
> **关键词**：Obsidian；滴答清单；DidaSync；完成时间；异常检测

## 1 引言

2026-11-18，日记的 `<!-- dida365 -->` 块里连续两天出现一条没有时刻前缀的条目：标题像一个 2026-07-23 建的旧待办，完成时间却被记成了「今天」。

这条记录既不是我写的，也不在当天任何一段工作里。它为什么会复活，是这篇文章要回答的问题。

## 2 现象：一条不该出现的「已完成」

异常条目有三个特征：

- 没有时刻前缀（正常条目都带「09:30–10:15」这类区间）
- `completedTime` 远晚于 `createdTime` 与 `dueDate`
- 任务多半是 `isAllDay=true`、`content` 为空的手建任务

连续两天出现，说明不是一次性写入错误，而是有东西在周期性重推。

## 3 排查：不是脚本，也不是模型

先排除本机自动化。翻遍全部 Claude 转录，该任务 id 只出现在**只读查询结果**里，没有任何 `batch_update_tasks` 或 `update_task` 的调用参数——日志脚本没有改它。

再排除模型编造。[日志流水线](/posts/2026/11/claude-worklog-dida/)的提示词明确禁止引用脚本没算过的数字与条目，而且异常条目的 id 与滴答服务端一致，不是模型生成的文本。

剩下唯一在跑的就是 Obsidian 的同步插件。

## 4 根因：插件的「反向完成」

DidaSync v1.7.6 的 `apiClient.updateTaskInDidaList()` 末尾有一段（Obsidian-DidaSync, 2026）：

```
if (task.status === 2)
  await this.completeTaskInDida(task)
```

它调用滴答的 `POST /open/v1/project/{id}/task/{id}/complete`（Dida365, 2026）。服务端收到这个请求，会把 `completedTime` 刷成**当前时刻**——不管这个任务原本是哪天完成的。

配合它的「反向完成」记账（`markExtraTasksAsCompleted` / `reverseCompletionMeta[].missingStreak`）就更清楚了：插件会把**不在远端活跃列表**里的本地任务重新完成并重推。已完成的任务恰好都不在活跃列表，于是旧任务周期性以「今天完成」复活。这台机器上 `autoSync=true`、`syncInterval=5` 分钟，一直在跑。

## 5 判据：三条能复现的标志

1. `completedTime` 远晚于 `createdTime` / `dueDate`，且任务是全天、内容为空的手建条目
2. `ObsidianVault/.obsidian/plugins/didasync/data.json` 里 `reverseCompletionMeta[<didaId>].lastMissingAt` 与新完成时间只差几秒
3. 全部 Claude 转录里，该任务 id 只出现在只读查询中

三条同时成立，基本可以判定是插件改写，而不是「真的今天做完」。

## 6 修法：把完成时间改回去

现成脚本（默认只读，加 `--apply` 才写）：

```bash
python3 scripts/tools/fix_task_completed_time.py \
  --date 2026-11-18 --title <关键字>
```

它把完成时间改回 `createdTime` 的时分秒并落在原计划日。改完下一轮同步，条目会自动掉出当日日记块；**历史日期的日记块要手改**，脚本不动旧文件。

两个连带坑：

- MCP 的 `update_task` 参数是 `{task_id, task:{...}}`，`task` 里必须带 `projectId` 与 `etag`，否则报 `resource_not_found`
- `list_completed_tasks_by_date` 未必按 `fromDate/toDate` 过滤，传七月的日期也可能返回今天的列表——复核只能看「当前列表里还有没有它」

## 7 护栏：在写入端拦住它

根因在第三方插件，改不了它的代码，所以在自己的写入端加一条规则：

> `createdTime` 比 `completedTime` 早 30 天以上、`content` 为空、当天既没有对应会话也没有文件证据 → 判为异常。

异常任务不改任何字段、不进日记块，只在日志里留一行 `ANOMALY: <id> | <标题> | created=… completed=…`，由编排脚本汇总成 `data/anomalies_<日期>.txt`。

取舍要说清楚：真正「几个月前建、今天才做完」的长期待办也会被挡在日记块外（滴答里仍有记录）。这个代价我接受——错记一条今天的工作，比漏记一条更糟。

## 8 小结

判据不是「完成时间看起来不对」，而是**三个证据源同时指向插件**：服务端字段、插件本地状态、以及「本机自动化从未写过它」。缺任何一条，都不该急着改数据。

## 参考文献

- Dida365. (2026). *Open API documentation*. https://developer.dida365.com/
- Obsidian. (2026). *Obsidian*. https://obsidian.md/
- Obsidian-DidaSync. (2026). *DidaSync* (Version 1.7.6) [Computer software]. https://github.com/CYZice/Obsidian-DidaSync
