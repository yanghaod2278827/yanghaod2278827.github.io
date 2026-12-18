---
title: Don't just wait for the completion notification
slug: monitor-long-running-tasks
date: 2026-12-07T10:50:00+08:00
lastmod: 2026-12-18
aliases: ["/notebook/background-poll-loop-hangs-forever/"]
tags: ["Claude Code", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/monitor-long-running-tasks.png
  hidden: true
  alt: ""
  caption: ""
summary: Batch downloads, database writes and transcriptions can stall silently halfway through; waiting only for the completion notice postpones discovery to the very end. Starting from a poll loop that spun for over two hours, the kit is a hard bound, a signal that ignores names, and per-batch progress plus a heartbeat so silence itself becomes the alarm.
---

> **Abstract**: Long-running tasks usually fail without an error — the process is alive, the log stops moving, and no new output appears. Waiting only for the completion notice maximises the delay before you find out. Section 2 starts with a real incident: a background command polling a JSON label stopped being satisfiable after a rename, spun quietly for two hours and forty-five minutes, and held three child processes. That yields three fixes: always bound the wait, poll on something that does not depend on names or labels, and sweep for leftover processes at the end. The article then gives the positive practice: after starting a background task, watch a key artefact or log line and report one line per batch; when batches still leave long silences, add a heartbeat — the task writes a timestamp from inside its own loop, and the monitor checks how old it is; make the monitor cover failure paths; and note two tool limits — Git Bash has no `pgrep`, and `tail -f` never exits on its own.
>
> **Keywords**: long-running tasks; progress monitoring; heartbeat; silent failure; Git Bash; background processes

## 1 Introduction

Batch database writes, batch downloads, transcription, rendering, bulk API queries — they share one property: they take a long time. And a long time is enough time to break halfway. Transcription is one such job: 67 files and 597 chunks take about 40 minutes (see [There is no best ASR engine](/en/posts/2026/12/asr-multi-engine-division/)).

The usual failure is not a crash but a stall: the process is alive, the CPU is idle, and no new output appears. If you only wait for the completion notice, you learn about it at the very end.

A concrete case is the [contact-angle measurement pipeline](/en/posts/2026/12/contact-angle-fit-is-not-measurement/): a full-archive batch over 309 videos and about 1.22 million frames once degraded to "21 videos in 13 minutes" because of random seeking. Nothing errored; the progress simply stopped moving—exactly the situation this article is about.

There is an even quieter version that never looks at artefacts at all — it polls file contents waiting for a change (Section 2).

## 2 A real incident: a condition that can never be true

A simulation takes forty minutes, so I launched a background command to wait for its output:

```bash
until grep -q '"phase": "p26"' out/summary.json; do sleep 30; done
```

Later I renamed the labels inside the output from `p20/p26` to `pa/pb`. **The condition could never be true again.** That bash process woke every 30 seconds, did nothing, and went back to sleep — for **two hours and forty-five minutes**, holding three child processes.

Why nothing caught it? Three things lined up:

1. **It never errored.** This was not a failure; it was "not ready yet", which is exactly the state the command is designed to express.
2. **It used no CPU.** While sleeping it is effectively idle, so every load-based monitor says all is well.
3. **I credited the wrong completion notice.** Background tasks get their own task IDs, and I reasoned "a completion notice arrived, so the job finished" — the one I missed was the one that never sent a notice.

Three fixes, all three required.

**1. Always bound it.** Either wrap with `timeout 3600 bash -c '...'` or count iterations:

```bash
i=0
until grep -q '"phase": "pa"' out/summary.json; do
  sleep 30
  i=$((i+1))
  [ $i -ge 120 ] && { echo "TIMEOUT after 1h" >&2; exit 1; }
done
```

`timeout` guarantees it ends; it does not tell you why nothing arrived — so pair it with an explicit timeout message.

**2. Do not poll on names or labels.** Those are exactly the things you rename by hand, and every rename can silently turn the condition permanently false. Better signals: **is the process still there**, or **has the file's mtime moved**:

```bash
until [ -z "$(pgrep -x lmp)" ] || [ "$(stat -c %Y out/summary.json 2>/dev/null)" -gt "$start" ]; do
  sleep 30
done
```

Process gone means finished (success or failure — read the log to tell which); a newer mtime means progress. Neither depends on what the contents say. Note that `pgrep` is a Unix-side tool that Git Bash does not ship (Section 8) — on Windows use `ps -W` filtered by process name, or keep only the mtime half of the test.

**3. Sweep for leftovers when you wrap up.** Do not trust "I started N background jobs, so N are done". On Windows, filter by command line:

```powershell
Get-CimInstance Win32_Process |
  Where-Object { $_.Name -eq 'bash.exe' -and $_.CommandLine -match 'until|while' } |
  Select-Object ProcessId, CreationDate, CommandLine
```

Same idea on Unix: `ps -eo pid,etime,cmd | grep -E 'until|while'`.

The same leak appears in long-running services: a solver left resident holds a license seat, a debug browser holds a port. Stop them when the task ends, or the next run trips over "resource in use", which is much harder to diagnose than a hung loop.

## 3 The cost of waiting for the completion notice

A batch job runs for forty minutes and stalls at twenty. If you only watch for completion, the remaining twenty minutes are pure waiting; and when the notice finally arrives, you still have to diagnose and rerun, doubling the loss.

Watching per-batch progress is different: the first batch that produces nothing should raise a flag, not the last.

## 4 What to watch: artefacts and log lines

In priority order:

1. **Per-batch artefacts**: manifests, each batch's output files, `.done` markers
2. **Key log lines**: `SUMMARY`, `DONE`, `batch N/M`, failure or timeout markers
3. **Process state**: alive, CPU rising — only when there is no artefact to watch

Artefacts beat processes: an alive process does not mean work is happening; a growing artefact does.

## 5 One line per batch

Filter the monitor output; do not dump the whole log into the conversation. Report one summary line per batch, for example:

```
batch 7/20 ok (350/350) 12:03
```

One line is enough to tell "progressing" from "stalled". The task's own completion notification stays; the two do not conflict.

## 6 Heartbeat: let silence raise the alarm

Per-batch lines assume batches are short. A batch that takes twenty minutes leaves the same silence in between, and some jobs have no batches at all — one long query, one render, one loop over ten thousand records whose output appears only at the end. Artefacts then tell you "not finished", not "still moving".

A heartbeat inverts the question: the task writes a timestamp at a fixed interval, and the monitor watches how old that timestamp is instead of counting output. If it exceeds a threshold, treat the task as stalled.

Two constraints:

1. **The heartbeat must be written by the loop doing the work.** A separate `while :; do date +%s > out/.heartbeat; sleep 30; done` process keeps ticking when the real loop is stuck, so it reports "alive" forever — the most common fake heartbeat.
2. **Set the threshold to 2–3× the interval.** Leave room for slow requests, GC and disk jitter; alarm once and exit instead of repeating every round.

A single long call you cannot split (one `ffmpeg` run, one solver) has nowhere to put a heartbeat; watch the tool's own progress output or whether the output file is still growing. There the heartbeat degrades to artefact growth, but at least silence stops passing for health.

## 7 Cover the failure paths

A monitor that only reports success is not a monitor. Cover at least three cases:

- The process exits but the output is incomplete
- The artefact count does not grow within the expected time
- An explicit failure or timeout line appears

Any one of these should stop the run and report, rather than waiting for the timeout.

## 8 Two tool limits

**Git Bash has no `pgrep`** (Git for Windows, 2026). Use `ps -W`, or simply watch the artefact files — the latter is more reliable.

**`tail -f` never exits.** Using it to wait for "one notification" hangs forever; a one-shot notification needs a background loop with a deadline. The incident in Section 2 is a different spelling of the same infinite wait: an `until` condition that stays false forever.

## 9 A reusable skeleton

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

## 10 Rule of thumb

After starting a long task, ask: **if it stalled right now, how long until I noticed?** If the answer is "when the completion notice arrives", add a per-batch progress monitor; if the batches still leave long silences, have the task write a heartbeat from its own loop and the answer drops to one heartbeat interval.

For polling-style waits, add one more: **a background job is only safe when you can state when it must end.** "Until the condition holds" is not an answer — conditions can be permanently false. A hard bound, a signal that does not depend on naming, and an end-of-task process sweep: all three, or it is not really launched safely.

## 11 Limits and open questions

1. **Heartbeats need a loop.** A single `ffmpeg` call or solver run has nowhere to write one; fall back to the tool's own progress output or check whether the output file is still growing.
2. **The threshold is empirical.** 180 seconds is 2–3× the heartbeat interval; slow requests, GC and disk stalls will cause false alarms. Confirm manually before killing anything.
3. **The monitor itself needs a deadline.** `tail -f` and unbounded polling never exit; check for leftover processes after the script returns.
4. **Cross-machine, container and scheduled-task cases are not covered.** PIDs and file-system namespaces differ; the heartbeat file must live on a path both sides can see.
5. **A heartbeat proves movement, not correctness.** Output still needs downstream verification.
6. **Conditions based on names or labels are the most fragile.** Any string you might edit by hand — a label, a filename, a title — should not be the polling condition; use the process or the mtime.

## References

- Anthropic. (2026). *Claude Code documentation*. https://code.claude.com/docs/en/overview
- Git for Windows. (2026). *Git for Windows*. https://gitforwindows.org/
