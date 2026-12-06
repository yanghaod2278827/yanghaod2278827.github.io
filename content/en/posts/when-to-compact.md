---
title: Should you compact at half the window? I measured 90 days of my own usage
slug: when-to-compact
date: 2026-12-04T16:30:00+08:00
lastmod: 2026-12-06
tags: ["Claude Code", "Context Window", "Measurements"]
categories: ["Tools"]
cover:
  image: /images/covers/en/when-to-compact.png
  hidden: true
  alt: ""
  caption: ""
summary: 798 sessions, 44,402 turns, 90 days. Latency doubles at 200K — and 16 of my 17 compactions happened above 545K.
---

> **Abstract**: This article tests the feeling that a long session should be compacted at half the window, using 90 days of transcripts: 798 sessions and 44,402 turns. Latency does not jump at one point; it climbs continuously, with the median doubling at 200K. Turns above 300K are 41% of the total but consume 65% of all waiting time. Within the same session, the median above 300K is 2.45× the median below 150K. Compaction itself works — all 17 events were immediately faster — but mine happened far too late, 16 of them above 545K. I therefore compact manually at 300K, with 500K as an automatic safety net, and argue the real trigger is whether the work is finished, not a percentage.
>
> **Keywords**: context window; compaction; latency; Claude Code; measurement

## 1 Introduction

I had a feeling that long sessions get slower, and that the answers get worse near the end. I assumed it was in my head.

Then I parsed 90 days of transcripts: **798 sessions, 44,402 turns**, each with its real context size and round-trip time. The data was worse than the feeling.

## 2 Latency climbs continuously

**Table 1　Turns, latency and throughput by context range**

| Context | Turns | Median | P90 | Throughput |
|:--|---:|---:|---:|---:|
| <100K | 6,757 | 2.3s | 11.8s | 176 tok/s |
| 100–200K | 11,884 | 3.1–3.9s | 12–16s | 141–173 |
| 200–300K | 7,505 | 5.7s | 22.3s | 106 |
| 300–400K | 5,281 | 7.0s | 28.0s | 95 |
| 400–500K | 4,591 | 8.6s | 38.9s | 73 |
| 500–700K | 5,336 | 10.1s | 46.5s | 59 |
| ≥700K | 3,048 | 14.8s | 66.1s | 38 |

The median **doubles at 200K**. By 500–700K the P90 is 46 seconds and throughput is a third of what it was.

41% of my turns ran above 300K, and those turns consumed **65% of all waiting time** — 145.7 hours over three months.

It is even more concentrated than that: the 10 slowest sessions account for **54.5%** of all waiting. The problem is not "a bit slow on average"; it is a handful of monster sessions.

## 3 Only within-session comparisons count

Cross-day comparisons are contaminated by server load. So I restricted the comparison to sessions that had at least 10 turns below 150K **and** 10 turns above 300K: 46 sessions qualified.

Within the same session, the median latency above 300K was **2.45×** the median below 150K. 38 of 46 sessions exceeded 1.5×; 30 exceeded 2×. The worst: 3.3s → 43.7s, a 13× gap.

Same task, same day, same model. The only variable was how much was piled into the window.

## 4 I was compacting far too late

In 90 days I compacted 17 times. **16 of them happened above 545K — 13 of those above 860K.** After compaction, what was left? 12–20K.

So each compaction threw away 98% of the content. **Keeping a long session "to preserve detail" is an illusion — the detail was already gone, just later, and I paid several extra hours of waiting for the privilege.**

Does compaction actually help? I compared the 25 turns before and after each event:

**Table 2　Latency and context before and after compaction (25 turns each)**

| Before | After | Context |
|---:|---:|:--|
| 33.2s | 3.5s | 533K → 92K |
| 72.7s | 2.4s | 464K → 75K |
| 51.3s | 2.4s | 1002K → 99K |
| 19.4s | 3.2s | 959K → 92K |
| 13.3s | 4.0s | 903K → 104K |

All 17 were immediately faster. No exceptions. Compaction works; my timing was wrong.

## 5 What about errors?

I expected long contexts to make tool calls fail more often. The data says no: the tool error rate fell from 3.0% to 2.5%, and all 86 API errors happened below 150K — session-start overload and network issues, not context length.

But another signal rises. I counted correction phrases in my own messages ("no", "that's wrong", "try again"): the rate goes from **0.1% to 1.8%**. Only 27 events, so treat it as directional — but it matches the official description of context rot: attention spreads thin, and old, irrelevant content starts to distract from the current task (Claude Code team, 2026; Hong et al., 2025).

There is a subtler cost too: **compaction happens when the model is at its least capable.** The Claude Code team puts it plainly: *"due to context rot, the model is at its least intelligent point when compacting."* (Claude Code team, 2026)

## 6 So where should the line be?

I now use two thresholds:

**Table 3　Two compaction thresholds and their actions**

| Context | Action |
|:--|:--|
| <200K | Nothing |
| 200–300K | Wrap up, write conclusions to disk |
| **300K** | **Compact**, with a hint |
| 500K | Automatic safety net |
| >850K | Don't go there |

Concretely: I lowered the auto-compact window from 900000 to 500000 (the threshold is window − 13,000, so it fires around 487K), and I compact manually around 300K with an explicit hint about what to keep and what to drop.

The estimated saving is about 10% of waiting time at a 500K cap, and about 30% at 300K. But the number is not the important part.

## 7 The real trigger is not a percentage

The Claude Code team's rule of thumb: **start a new task, start a new session** (Claude Code team, 2026).

The reason is simple. Compaction is lossy; `/clear` is not. Compaction lets the model decide what mattered. A new session lets you decide what to carry forward. I have 47 sessions spanning more than 24 hours, the longest 194 hours — for multi-day projects the answer is not to keep compacting, but to write the state into a file and start fresh from that file.

Files are lossless. Summaries are not.

One more thing: cost is not a reason to compact. Cache hit rates stayed above 99% all the way through; a turn at 100–150K cost ¥0.007 and one above 700K cost ¥0.019. A factor of 2.7. **What long contexts cost you is time, not money.**

## 8 Rule of thumb

Wrap up at 200K, compact at 300K, use 500K only as a safety net. But the question worth asking is not "what percentage am I at" — it is "**is this piece of work finished?**"

## 9 Appendix: reading the current context size accurately

To decide whether to compact, you first need to know how much is in the window. Do not estimate from turn count or transcript file size — the file is the full history and does not shrink after compaction.

Read the `usage` of the **last assistant record**:

```python
u = last_message["usage"]
ctx = (u["input_tokens"]
       + u["cache_creation_input_tokens"]
       + u["cache_read_input_tokens"])
```

`cache_read_input_tokens` is usually the bulk of it; leaving it out undercounts by an order of magnitude. The status line's `ctx xK/1M` uses the same definition. Take the last record only — never sum the history.

## References

- Anthropic. (2026). *Claude Code best practices*. https://code.claude.com/docs/en/best-practices
- Claude Code team. (2026). *Using Claude Code: Session management and 1M context*. https://claude.com/blog/using-claude-code-session-management-and-1m-context
- Hong, K., Troynikov, A., & Huber, J. (2025). *Context rot: How increasing input tokens impacts LLM performance*. Chroma. https://research.trychroma.com/context-rot
- Liu, N. F., Lin, K., Hewitt, J., et al. (2024). *Lost in the middle: How language models use long contexts*. Transactions of the Association for Computational Linguistics, 12, 157–173. https://arxiv.org/abs/2307.03172
