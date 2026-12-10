---
title: Why a months-old to-do showed up as completed today
slug: didasync-restamps-completed-time
date: 2026-12-06T12:00:00+08:00
lastmod: 2026-12-10
tags: ["Knowledge Management"]
categories: ["Tools"]
cover:
  image: /images/covers/en/didasync-restamps-completed-time.png
  hidden: true
  alt: ""
  caption: ""
summary: A to-do created months ago surfaced in the diary with today's completion time. The logger did not write it, and the model did not invent it — a sync plugin re-sent the "complete" call.
---

> **Abstract**: A task created months earlier appeared in the Obsidian diary block with today's completion time. The logging pipeline and the model were both ruled out; the cause was the sync plugin DidaSync's "reverse completion" bookkeeping, which re-marks local tasks that are absent from the remote active list, and the server then stamps `completedTime` with the current moment. This article gives three reproducible diagnostic signs, a fix that restores the original completion date, and a guard at the write path.
>
> **Keywords**: Obsidian; Dida365; DidaSync; completion time; anomaly detection

## 1 Introduction

On 18 November 2026, the diary's `<!-- dida365 -->` block showed an entry with no time prefix for two days running: the title looked like a to-do created on 23 July 2026, yet its completion time was recorded as "today".

I did not write that entry, and it does not correspond to any work done that day. Why it came back is the question this article answers.

## 2 Symptom: a "completed" item that should not exist

The anomalous entry has three traits:

- No time prefix (normal entries carry a range such as "09:30–10:15")
- `completedTime` far later than `createdTime` and `dueDate`
- The task is usually an all-day, hand-created item with empty `content`

It appeared on two consecutive days, which rules out a one-off write error and points to something re-pushing it periodically.

## 3 Ruling out the logger and the model

First, local automation. Across every Claude transcript, the task id appears only inside **read-only query results**; no `batch_update_tasks` or `update_task` call ever carries it. The logging pipeline did not touch it.

Second, model fabrication. [The pipeline](/en/posts/2026/11/claude-worklog-dida/)'s prompt forbids citing items the scripts did not compute, and the anomalous id matches the Dida365 server — it is not generated text.

That leaves the one process still running: Obsidian's sync plugin.

## 4 Root cause: the plugin's "reverse completion"

At the end of `apiClient.updateTaskInDidaList()` in DidaSync v1.7.6 there is (Obsidian-DidaSync, 2026):

```
if (task.status === 2)
  await this.completeTaskInDida(task)
```

That calls Dida365's `POST /open/v1/project/{id}/task/{id}/complete` (Dida365, 2026). The server stamps `completedTime` with **the current moment**, regardless of when the task was actually done.

The plugin's reverse-completion bookkeeping (`markExtraTasksAsCompleted` / `reverseCompletionMeta[].missingStreak`) completes the picture: it re-marks local tasks that are **not on the remote active list**. Completed tasks are precisely the ones absent from that list, so old tasks periodically come back as "completed today". On this machine `autoSync=true` with `syncInterval=5` minutes, so it runs constantly.

## 5 Diagnostic signs

1. `completedTime` far later than `createdTime` / `dueDate`, on an all-day item with empty content
2. `reverseCompletionMeta[<didaId>].lastMissingAt` in `plugins/didasync/data.json` differs from the new completion time by seconds
3. The task id appears only in read-only queries across all Claude transcripts

All three together mean the plugin rewrote it, not that the work happened today.

## 6 Fix: restore the original completion time

The existing script is read-only by default; `--apply` writes:

```bash
python3 scripts/tools/fix_task_completed_time.py \
  --date 2026-11-18 --title <keyword>
```

It restores the time-of-day from `createdTime` and pins the date to the original plan day. After the next sync the entry drops out of that day's diary block; **historical diary blocks must be edited by hand** — the script does not touch old files.

Two related traps:

- MCP's `update_task` takes `{task_id, task:{...}}`, and `task` must include `projectId` and `etag`, or it fails with `resource_not_found`
- `list_completed_tasks_by_date` does not reliably filter by `fromDate`/`toDate`; passing a July date can still return today's list, so verification means checking whether the item is in the current list

## 7 Guard: stop it at the write path

The root cause is in a third-party plugin, so the rule goes on our side of the write:

> `createdTime` more than 30 days before `completedTime`, empty `content`, and no matching session or file evidence that day → treat as anomalous.

Anomalous tasks keep every field untouched, stay out of the diary block, and leave one log line: `ANOMALY: <id> | <title> | created=… completed=…`, aggregated into `data/anomalies_<date>.txt`.

The trade-off is explicit: a genuine long-term to-do created months ago and finished today will also be excluded from the diary block (Dida365 still has the record). I accept that — recording a task that did not happen is worse than omitting one that did.

## 8 Conclusion

The test is not "the completion time looks wrong". It is **three evidence sources pointing at the plugin at once**: the server field, the plugin's local state, and the fact that local automation never wrote it. Missing any one of them, do not rush to edit the data.

## References

- Dida365. (2026). *Open API documentation*. https://developer.dida365.com/
- Obsidian. (2026). *Obsidian*. https://obsidian.md/
- Obsidian-DidaSync. (2026). *DidaSync* (Version 1.7.6) [Computer software]. https://github.com/CYZice/Obsidian-DidaSync
