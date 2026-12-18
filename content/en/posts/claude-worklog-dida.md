---
title: Turning a day's work into completed tasks, automatically
slug: claude-worklog-dida
date: 2026-11-13
lastmod: 2026-12-18
aliases: ["/posts/2026/12/didasync-restamps-completed-time/"]
tags: ["Claude Code", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/claude-worklog-dida.png
  hidden: true   # 方形设计封面不适合当 PaperMod 横幅；保留给 og:image
  alt: ""
  caption: ""
summary: Transcripts only contain conversations with Claude, but most of a day happens in Word, Origin, or MATLAB. The missing half has to come from file timestamps.
---

> **Abstract**: This article describes a pipeline that turns a day's work into completed tasks. Claude Code transcripts serve as evidence of intent, file modification times as evidence of activity; after cross-checking the two, a single model call classifies the tasks and assigns their times, and the result is written back to Dida365 and synced into the day's Obsidian diary. Two lessons from practice are reported: the orchestrator should not embed heuristic judgements, and every statistic must be computed by a script from the raw evidence. The article then opens up one counter-intuitive failure: a record rewritten by another sync plugin. DidaSync's "reverse completion" bookkeeping re-pushes old to-dos absent from the remote active list through the complete endpoint, and the server stamps `completedTime` with the current moment; three reproducible diagnostic signs, a fix that restores the original completion date, and a write-path guard are given.
>
> **Keywords**: work log; evidence cross-checking; Claude Code; task automation; Obsidian

## 1 Introduction

After a while of using Claude Code, a need appeared: **knowing what I actually did today**. Not for reporting — because after a week I often can't remember which things moved.

The obvious approach is to read Claude Code's transcripts (Anthropic, 2026). But they only record my conversations with the model. And someone running experiments spends most of the day in Word revising a manuscript, in Origin drawing figures, in MATLAB tuning parameters. None of that leaves a single word in a transcript.

So [claude-worklog-dida](https://github.com/yanghaod2278827/claude-worklog-dida) uses two sources of evidence.

## 2 Two sources of evidence

**One, transcripts**: every message I sent in today's Claude sessions. That's the "what I meant to do" signal.

**Two, file timestamps**: a scan of when files across the drives were modified or created. The first full scan covers about 1.4 million files in roughly 70 seconds, then narrows to a set of hot directories. That's the "what I actually did" signal.

Cross the two, and a task gets a plausible start and end time. File evidence is also tagged `[human]` or `[likely automated]` — files a script rewrote in bulk shouldn't count as work I did.

Bulk changes, however, are not always noise. When I reorganised the whole D: drive on 2026-12-15 — renaming sixteen top-level folders and batch-updating path references in 1,772 text files — every write landed in the same second across dozens of directories, so the old rule marked all of it as automated output and the reorganisation left almost no trace in the evidence; the archive kept only a small-scope "normalize thesis folder" record. `fs_evidence.py` now emits a dedicated "batch-write notice" (file count, directory count, common extensions and filenames), and the prompt decides: when the session shows the user explicitly asked for the bulk reorganisation, that notice is the scale evidence for the work, and separate scopes must become separate tasks. A root directory's mtime change is kept as directory-change evidence as well.

## 3 The orchestrator makes no judgements

The pipeline runs hourly: scheduler → extract transcripts + scan files → one `claude -p` call → write back to Dida365's "completed" list (Dida365, 2026) → sync into that day's Obsidian diary block.

There's exactly one design rule: **the orchestrator does no judging; all of it is delegated to that single model call, with the rules living in the prompt file (`worklog_prompt.zh.md` / `worklog_prompt.en.md` in the public repo).** How to categorise, how to set times, which items are the same task — all of that is the prompt's business. Change the behaviour by editing the prompt, not the code. I only understood this on the second version; the first one baked a pile of heuristics into Python, and every adjustment felt like surgery.

Reverse sync exists too: if I hand-write "checked yesterday's experimental data this morning" in the diary, the script fills that in as a completed task, instead of letting two records disagree with each other.

## 4 The numbers are computed

In the Sunday weekly summary, every statistic — how many tasks were completed, the mix of categories, the longest stretch of continuous work — is computed by `weekly_extract.py` straight from the evidence. The model only writes prose. I learned this the hard way: asking a model to "summarise this week's data" produces numbers that look reasonable but don't match the records. The prompt now states explicitly: you may only cite numbers the script computed.

A run with activity costs about ¥0.15–1.0 depending on the day's file evidence; a weekly summary about ¥0.23. Idle hours exit after the filesystem scan without calling the model.

## 5 Records can be rewritten by another plugin

A counter-intuitive failure appeared after publishing: starting 18 November 2026, the diary's `<!-- dida365 -->` block showed an entry with no time prefix for two days running — the title looked like a to-do created on 23 July 2026, yet its completion time was recorded as "today". It was something I hadn't touched that month.

### 5.1 Symptom: a "completed" item that should not exist

The anomalous entry has three traits:

- No time prefix (normal entries carry a range such as "09:30–10:15")
- `completedTime` far later than `createdTime` and `dueDate`
- The task is usually an all-day, hand-created item with empty `content`

It appeared on two consecutive days, which rules out a one-off write error and points to something re-pushing it periodically.

### 5.2 Ruling out the logger and the model

First, local automation. Across every Claude transcript, the task id appears only inside **read-only query results**; no `batch_update_tasks` or `update_task` call ever carries it. The logging pipeline did not touch it.

Second, model fabrication. The pipeline's prompt forbids citing items the scripts did not compute, and the anomalous id matches the Dida365 server — it is not generated text.

That leaves the one process still running: Obsidian's sync plugin.

### 5.3 Root cause: DidaSync's "reverse completion"

At the end of `apiClient.updateTaskInDidaList()` in DidaSync v1.7.6 there is (Obsidian-DidaSync, 2026):

```
if (task.status === 2)
  await this.completeTaskInDida(task)
```

That calls Dida365's `POST /open/v1/project/{id}/task/{id}/complete` (Dida365, 2026). The server stamps `completedTime` with **the current moment**, regardless of when the task was actually done.

The plugin's reverse-completion bookkeeping (`markExtraTasksAsCompleted` / `reverseCompletionMeta[].missingStreak`) completes the picture: it re-marks local tasks that are **not on the remote active list**. Completed tasks are precisely the ones absent from that list, so old tasks periodically come back as "completed today". On this machine `autoSync=true` with `syncInterval=5` minutes, so it runs constantly.

### 5.4 Diagnostic signs

1. `completedTime` far later than `createdTime` / `dueDate`, on an all-day item with empty content
2. `reverseCompletionMeta[<didaId>].lastMissingAt` in `ObsidianVault/.obsidian/plugins/didasync/data.json` differs from the new completion time by seconds
3. The task id appears only in read-only queries across all Claude transcripts

All three together mean the plugin rewrote it, not that the work happened today.

### 5.5 Fix: restore the original completion time

The existing script is read-only by default; `--apply` writes:

```bash
python3 scripts/tools/fix_task_completed_time.py \
  --date 2026-11-18 --title <keyword>
```

It restores the time-of-day from `createdTime` and pins the date to the original plan day. After the next sync the entry drops out of that day's diary block; **historical diary blocks must be edited by hand** — the script does not touch old files.

Two related traps:

- MCP's `update_task` takes `{task_id, task:{...}}`, and `task` must include `projectId` and `etag`, or it fails with `resource_not_found`
- `list_completed_tasks_by_date` does not reliably filter by `fromDate`/`toDate`; passing a July date can still return today's list, so verification means checking whether the item is in the current list

### 5.6 Guard: stop it at the write path

The root cause is in a third-party plugin, so the rule goes on our side of the write:

> `createdTime` more than 30 days before `completedTime`, empty `content`, and no matching session or file evidence that day → treat as anomalous.

Anomalous tasks keep every field untouched, stay out of the diary block, and leave one log line: `ANOMALY: <id> | <title> | created=… completed=…`, aggregated into `data/anomalies_<date>.txt`. A small tool also restores the rewritten completion time to the original plan date.

The trade-off is explicit: a genuine long-term to-do created months ago and finished today will also be excluded from the diary block (Dida365 still has the record). I accept that — recording a task that did not happen is worse than omitting one that did.

That is exactly what cross-checking evidence is for: a record with neither a matching conversation nor a matching file timestamp does not belong on today's ledger.

## 6 What it can't do

- It only covers work with **local traces**. Meetings, reading papers, phone calls are invisible unless I write them into the diary
- Windows only for the orchestration (PowerShell + Task Scheduler); the Python parts are portable
- Claude Code keeps transcripts for about 30 days, so longer gaps can't be backfilled

I marked it experimental when I published it. It solves my problem, and outside the combination of "Windows + Dida365 + Obsidian" it delivers less. But if you happen to live in that combination, ten minutes with `-DryRun` will tell you whether it fits.

## 7 Conclusion

The test is not "the completion time looks wrong". It is **three evidence sources pointing at the plugin at once**: the server field, the plugin's local state, and the fact that local automation never wrote it. Missing any one of them, do not rush to edit the data.

## References

- Anthropic. (2026). *Claude Code documentation*. https://code.claude.com/docs/en/overview
- Dida365. (2026). *Dida365 open API*. https://developer.dida365.com/
- Obsidian. (2026). *Obsidian*. https://obsidian.md/
- Obsidian-DidaSync. (2026). *DidaSync* (Version 1.7.6) [Computer software]. https://github.com/CYZice/Obsidian-DidaSync
