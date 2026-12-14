---
title: Don't just wait for the completion notification
slug: monitor-long-running-tasks
date: 2026-12-07T10:50:00+08:00
lastmod: 2026-12-14
tags: ["Claude Code", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/monitor-long-running-tasks.png
  hidden: true
  alt: ""
  caption: ""
summary: Batch downloads, database writes and transcriptions can stall silently halfway through; waiting only for the completion notice postpones discovery to the very end. Add a heartbeat on top of per-batch progress, and silence itself becomes the alarm.
---

> **Abstract**: Long-running tasks usually fail without an error — the process is alive, the log stops moving, and no new output appears. Waiting only for the completion notice maximises the delay before you find out. This article gives a default practice: after starting a background task, watch a key artefact or log line and report one line per batch; when batches still leave long silences, add a heartbeat — the task writes a timestamp from inside its own loop, and the monitor checks how old it is; make the monitor cover failure paths; and note two tool limits — Git Bash has no `pgrep`, and `tail -f` never exits on its own.
>
> **Keywords**: long-running tasks; progress monitoring; heartbeat; silent failure; Git Bash; background processes

## 1 Introduction

Batch database writes, batch downloads, transcription, rendering, bulk API queries — they share one property: they take a long time. And a long time is enough time to break halfway.

The usual failure is not a crash but a stall: the process is alive, the CPU is idle, and no new output appears. If you only wait for the completion notice, you learn about it at the very end.

A concrete case is the [contact-angle measurement pipeline](/en/posts/2026/12/contact-angle-fit-is-not-measurement/): a full-archive batch over 309 videos and about 1.22 million frames once degraded to "21 videos in 13 minutes" because of random seeking. Nothing errored; the progress simply stopped moving—exactly the situation this article is about.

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

## 5 Heartbeat: let silence raise the alarm

Per-batch lines assume batches are short. A batch that takes twenty minutes leaves the same silence in between, and some jobs have no batches at all — one long query, one render, one loop over ten thousand records whose output appears only at the end. Artefacts then tell you "not finished", not "still moving".

A heartbeat inverts the question: the task writes a timestamp at a fixed interval, and the monitor watches how old that timestamp is instead of counting output. If it exceeds a threshold, treat the task as stalled.

Two constraints:

1. **The heartbeat must be written by the loop doing the work.** A separate `while :; do date +%s > out/.heartbeat; sleep 30; done` process keeps ticking when the real loop is stuck, so it reports "alive" forever — the most common fake heartbeat.
2. **Set the threshold to 2–3× the interval.** Leave room for slow requests, GC and disk jitter; alarm once and exit instead of repeating every round.

A single long call you cannot split (one `ffmpeg` run, one solver) has nowhere to put a heartbeat; watch the tool's own progress output or whether the output file is still growing. There the heartbeat degrades to artefact growth, but at least silence stops passing for health.

## 6 Cover the failure paths

A monitor that only reports success is not a monitor. Cover at least three cases:

- The process exits but the output is incomplete
- The artefact count does not grow within the expected time
- An explicit failure or timeout line appears

Any one of these should stop the run and report, rather than waiting for the timeout.

## 7 Two tool limits

**Git Bash has no `pgrep`** (Git for Windows, 2026). Use `ps -W`, or simply watch the artefact files — the latter is more reliable.

**`tail -f` never exits.** Using it to wait for "one notification" hangs forever; a one-shot notification needs a background loop with a deadline. A real incident is in [a background poll loop that spun for two hours](/en/notebook/background-poll-loop-hangs-forever/).

## 8 A reusable skeleton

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

The heartbeat version has two sides. The worker refreshes the timestamp inside its loop and drops a completion marker at the end:

```bash
date +%s > out/.heartbeat
while read -r item; do
  handle "$item"
  date +%s > out/.heartbeat
done < items.txt
touch out/.done
```

The monitor only compares the heartbeat age, and exits normally when it sees the completion marker:

```bash
while :; do
  [ -f out/.done ] && { echo DONE; exit 0; }
  hb=$(cat out/.heartbeat 2>/dev/null) || hb=0
  age=$(( $(date +%s) - hb ))
  if [ "$age" -gt 180 ]; then
    echo "STALL ${age}s"; exit 1
  fi
  sleep 30
done
```

The heartbeat file is a few bytes, so overwriting it is cheap; a fast loop can also write every five seconds — it only answers "still moving", not "how far".

## 9 Rule of thumb

After starting a long task, ask: **if it stalled right now, how long until I noticed?** If the answer is "when the completion notice arrives", add a per-batch progress monitor; if the batches still leave long silences, have the task write a heartbeat from its own loop and the answer drops to one heartbeat interval.

## 10 Limits and open questions

1. **Heartbeats need a loop.** A single `ffmpeg` call or solver run has nowhere to write one; fall back to the tool's own progress output or check whether the output file is still growing.
2. **The threshold is empirical.** 180 seconds is 2–3× the heartbeat interval; slow requests, GC and disk stalls will cause false alarms. Confirm manually before killing anything.
3. **The monitor itself needs a deadline.** `tail -f` and unbounded polling never exit; check for leftover processes after the script returns.
4. **Cross-machine, container and scheduled-task cases are not covered.** PIDs and file-system namespaces differ; the heartbeat file must live on a path both sides can see.
5. **A heartbeat proves movement, not correctness.** Output still needs downstream verification.

## References

- Anthropic. (2026). *Claude Code documentation*. https://code.claude.com/docs/en/overview
- Git for Windows. (2026). *Git for Windows*. https://gitforwindows.org/
