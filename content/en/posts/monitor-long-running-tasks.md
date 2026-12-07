---
title: Don't just wait for the completion notification
slug: monitor-long-running-tasks
date: 2026-12-07T10:50:00+08:00
tags: ["Claude Code", "Automation", "Long-running Tasks"]
categories: ["Tools"]
cover:
  image: /images/covers/en/monitor-long-running-tasks.png
  hidden: true
  alt: ""
  caption: ""
summary: Batch downloads, database writes and transcriptions can stall silently halfway through; waiting only for the completion notice postpones discovery to the very end.
---

> **Abstract**: Long-running tasks usually fail without an error — the process is alive, the log stops moving, and no new output appears. Waiting only for the completion notice maximises the delay before you find out. This article gives a default practice: after starting a background task, watch a key artefact or log line and report one line per batch; make the monitor cover failure paths; and note two tool limits — Git Bash has no `pgrep`, and `tail -f` never exits on its own.
>
> **Keywords**: long-running tasks; progress monitoring; silent failure; Git Bash; background processes

## 1 Introduction

Batch database writes, batch downloads, transcription, rendering, bulk API queries — they share one property: they take a long time. And a long time is enough time to break halfway.

The usual failure is not a crash but a stall: the process is alive, the CPU is idle, and no new output appears. If you only wait for the completion notice, you learn about it at the very end.

## 2 The cost of waiting for the completion notice

A batch job runs for forty minutes and stalls at twenty. If you only watch for completion, the remaining twenty minutes are pure waiting; and when the notice finally arrives, you still have to diagnose and rerun, doubling the loss.

Watching per-batch progress is different: the first batch that produces nothing should raise a flag, not the last.

## 3 What to watch: artefacts and log lines

In priority order:

1. **Per-batch artefacts**: manifests, each batch's output files, `.done` markers
2. **Key log lines**: `SUMMARY`, `DONE`, `batch N/M`, failure or timeout markers
3. **Process state**: alive, CPU rising — only when there is no artefact to watch

Artefacts beat processes: an alive process does not mean work is happening; a growing artefact does.

## 4 One line per batch

Filter the monitor output; do not dump the whole log into the conversation. Report one summary line per batch, for example:

```
batch 7/20 ok (350/350) 12:03
```

One line is enough to tell "progressing" from "stalled". The task's own completion notification stays; the two do not conflict.

## 5 Cover the failure paths

A monitor that only reports success is not a monitor. Cover at least three cases:

- The process exits but the output is incomplete
- The artefact count does not grow within the expected time
- An explicit failure or timeout line appears

Any one of these should stop the run and report, rather than waiting for the timeout.

## 6 Two tool limits

**Git Bash has no `pgrep`** (Git for Windows, 2026). Use `ps -W`, or simply watch the artefact files — the latter is more reliable.

**`tail -f` never exits.** Using it to wait for "one notification" hangs forever; a one-shot notification needs a background loop with a deadline.

## 7 A reusable skeleton

Artefact polling with a deadline:

```bash
deadline=$((SECONDS + 3600))
while [ $SECONDS -lt $deadline ]; do
  n=$(ls out/*.done 2>/dev/null | wc -l)
  [ "$n" -ge 10 ] && break
  sleep 60
done
```

Three properties: a deadline (no infinite spinning), watching artefacts rather than processes, and exiting as soon as the condition is met.

## 8 Rule of thumb

After starting a long task, ask: **if it stalled right now, how long until I noticed?** If the answer is "when the completion notice arrives", add a per-batch progress monitor.

## References

- Anthropic. (2026). *Claude Code documentation*. https://code.claude.com/docs/en/overview
- Git for Windows. (2026). *Git for Windows*. https://gitforwindows.org/
