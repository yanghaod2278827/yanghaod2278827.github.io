---
title: Turning a day's work into completed tasks, automatically
slug: claude-worklog-dida
date: 2026-11-13
lastmod: 2026-12-15
tags: ["Claude Code", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/claude-worklog-dida.png
  hidden: true   # 方形设计封面不适合当 PaperMod 横幅；保留给 og:image
  alt: ""
  caption: ""
summary: Transcripts only contain conversations with Claude, but most of a day happens in Word, Origin, or MATLAB. The missing half has to come from file timestamps.
---

> **Abstract**: This article describes a pipeline that turns a day's work into completed tasks. Claude Code transcripts serve as evidence of intent, file modification times as evidence of activity; after cross-checking the two, a single model call classifies the tasks and assigns their times, and the result is written back to Dida365 and synced into the day's Obsidian diary. Two lessons from practice are reported: the orchestrator should not embed heuristic judgements, and every statistic must be computed by a script from the raw evidence. A guard is also described for records whose completion time is rewritten by an external client.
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

## 5 Records can be rewritten by other clients

A counter-intuitive failure appeared after publishing: a "completed" entry turned up in the diary for a to-do I hadn't touched in months.

It wasn't written by the pipeline and it wasn't invented by the model — [another sync plugin](/en/posts/2026/12/didasync-restamps-completed-time/) re-pushed already-completed tasks through the "complete" endpoint, and the server stamped the completion time with "now". A months-old to-do was quietly impersonating today's work.

The prompt now carries a guard: a task whose **creation time predates its completion time by more than 30 days, whose content is empty, and which matches nothing in today's session or file evidence** is treated as anomalous — no field is touched, it stays out of the diary, and the run logs an `ANOMALY` line; a small tool restores the rewritten completion time to the original plan date.

That is exactly what cross-checking evidence is for: a record with neither a matching conversation nor a matching file timestamp does not belong on today's ledger.

## 6 What it can't do

- It only covers work with **local traces**. Meetings, reading papers, phone calls are invisible unless I write them into the diary
- Windows only for the orchestration (PowerShell + Task Scheduler); the Python parts are portable
- Claude Code keeps transcripts for about 30 days, so longer gaps can't be backfilled

I marked it experimental when I published it. It solves my problem, and outside the combination of "Windows + Dida365 + Obsidian" it delivers less. But if you happen to live in that combination, ten minutes with `-DryRun` will tell you whether it fits.

## References

- Anthropic. (2026). *Claude Code documentation*. https://code.claude.com/docs/en/overview
- Dida365. (2026). *Dida365 open API*. https://developer.dida365.com/
