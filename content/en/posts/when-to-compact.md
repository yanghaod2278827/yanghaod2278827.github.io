---
title: Should you compact at half the window? I measured 90 days of my own usage
slug: when-to-compact
date: 2026-12-04T16:30:00+08:00
lastmod: 2026-12-16
tags: ["Claude Code", "Data Verification"]
categories: ["Tools"]
cover:
  image: /images/covers/en/when-to-compact.png
  hidden: true
  alt: ""
  caption: ""
summary: "798 sessions, 44,402 turns, 90 days. Latency doubles at 200K — and 16 of my 17 compactions happened above 545K. A longer window adds a second finding: the rate of slowdown depends on the task."
---

> **Abstract**: This article tests the feeling that a long session should be compacted at half the window, using local transcripts. The original analysis covered 90 days to 2026-12-04 — 798 sessions and 44,402 turns. Latency does not jump at one point; it climbs continuously, doubling at 200K. Turns above 300K are 41% of the total but consume 65% of all waiting time. Compaction itself works, yet 16 of my 17 events happened above 545K. Extending the window to 2026-12-16 (the 35 days still on disk: 856 sessions, 53,759 turns) showed that the slowdown rate is also task-dependent. Writing and editing tasks add 2.83 s of median latency per 100K tokens; coding and operations tasks add 0.86 s. Within the same writing session, the median at 300–500K is 2.97× the median below 150K. Under the new threshold, all 32 automatic compactions fell between 466K and 475K, while all 11 manual compactions occurred in writing sessions, at a median of 368K. The rule is therefore now tiered by task type rather than fixed at 300K.
>
> **Keywords**: context window; compaction; latency; Claude Code; measurement

## 1 Introduction

I had a feeling that long sessions get slower, and that the answers get worse near the end. I assumed it was in my head.

Then I parsed 90 days of transcripts: **798 sessions, 44,402 turns**, each with its real context size and round-trip time. The data was worse than the feeling.

Later I noticed something the single curve had hidden: at the same 300K of context, revising a paper already felt unbearable while a batch script almost showed no strain. After I moved the automatic threshold to 500K on 2026-12-04, I re-analysed the records up to 2026-12-16 by task type. **The rate of slowdown is not one curve either.**

**Table 1　Revision log**

| Version | Data window | Change |
|:--|:--|:--|
| 2026-12-04 original | 90 days to 12-04: 798 sessions, 44,402 turns | Latency curve, compaction effect, 300K / 500K thresholds |
| 2026-12-16 update | 2026-11-12 to 12-16 (35 days): 856 sessions, 53,759 turns | Sections 8–9 added: slowdown rate and compaction timing by task type; thresholds tiered by task type |

The original 90-day numbers remain as of 2026-12-04. Locally, transcripts only go back to 2026-11-12 (older ones have been cleaned up), so the update uses the 35-day window of 11-12 to 12-16; the two absolute sets are not directly comparable.

## 2 Five questions first

A question like "when should I compact?" tempts you to start with a single chart. It is better to split it first.

**Table 2　Five questions this post answers**

| # | Question | Test | Answer |
|:--|:--|:--|:--|
| Q1 | Does latency jump at some point? | Median and P90 by bucket | No. It climbs continuously; the median doubles at 200K |
| Q2 | Is the slowdown caused by context or by server load? | Within-session pairing | Above 300K is 2.45× below 150K |
| Q3 | Does compaction help, and was I doing it late? | 25 turns before and after | All 17 events got faster; 16 happened above 545K |
| Q4 | Does the slowdown rate depend on the task? | Type × context buckets, within-session pairs, same-hour controls | Writing adds 2.83 s per +100K; coding adds 0.86 s |
| Q5 | Where should the line be, and when should I act? | Thresholds, compaction events, cost | Writing: compact at 250–300K; execution tasks wrap up from 400K, with 500K as a net |

The first three ask whether the slowdown is real, whether context causes it, and whether compaction is worth it. Q4 asks whether all tasks age alike. Q5 turns the answers into a rule. Section 12 gives the rule of thumb; Section 13 lists where these conclusions stop applying.

## 3 Definitions first

- **Context occupancy**: the sum of `input + cache_creation + cache_read` on the last assistant message. Not the transcript file size, and not the turn count — the transcript is the full history and does not shrink after compaction.
- **Latency**: round-trip time for one turn, from sending the message to receiving the complete reply, including queueing and generation. Not time to first token.
- **Compaction**: handing the history to the model to summarize, then continuing in the same session. Lossy.
- **New session**: `/clear` or a fresh session. You carry forward only what you have written to a file. Lossless relative to the history.
- **Task type**: each session is assigned as a whole from its opening instruction and main object of work to one of five classes — writing and editing, filing and monitoring, coding and operations, job search and administration, and scheduled automation (template sessions launched by scheduled tasks). Where a long session mixes kinds of work, it is labelled by the dominant one.

Every number below uses these definitions. Context occupancy takes one snippet:

```python
u = last_message["usage"]
ctx = (u["input_tokens"]
       + u["cache_creation_input_tokens"]
       + u["cache_read_input_tokens"])
```

`cache_read_input_tokens` is usually the bulk of it; leaving it out undercounts by an order of magnitude. The [status line](/en/posts/2026/10/why-i-wrote-a-statusline/)'s `ctx xK/1M` uses the same definition. Take the last record only — never sum the history.

Sections 4–7 keep the original 90-day window to 12-04. Sections 8–11 use the 35-day window of 11-12 to 12-16: 856 sessions and 53,759 usable turns, excluding side-chain records and gaps of 1800 seconds or more.

## 4 Latency climbs continuously

**Table 3　Turns, latency and throughput by context range**

| Context | Turns | Median | P90 | Throughput |
|:--|---:|---:|---:|---:|
| <100K | 6,757 | 2.3s | 11.8s | 176 tok/s |
| 100–200K | 11,884 | 3.1–3.9s | 12–16s | 141–173 |
| 200–300K | 7,505 | 5.7s | 22.3s | 106 |
| 300–400K | 5,281 | 7.0s | 28.0s | 95 |
| 400–500K | 4,591 | 8.6s | 38.9s | 73 |
| 500–700K | 5,336 | 10.1s | 46.5s | 59 |
| ≥700K | 3,048 | 14.8s | 66.1s | 38 |

<figure>
<img src="/images/posts/when-to-compact/en/fig1-latency-by-context.png" alt="Latency rises with context size: median and P90 latency">
<figcaption>Figure 1　Latency against context size (90 days to 2026-12-04)
<p>The x-axis uses the midpoint of each range in Table 3 (50K for below 100K, 800K for 700K and above); for the 100–200K row, median and P90 are taken as the midpoints 3.5 s and 14 s.</p>
</figcaption>
</figure>

The median **doubles at 200K**. By 500–700K the P90 is 46 seconds and throughput is a third of what it was.

41% of my turns ran above 300K, and those turns consumed **65% of all waiting time** — 145.7 hours over three months.

It is even more concentrated than that: the 10 slowest sessions account for **54.5%** of all waiting. The problem is not "a bit slow on average"; it is a handful of monster sessions.

## 5 Only within-session comparisons count

Cross-day comparisons are contaminated by server load. So I restricted the comparison to sessions that had at least 10 turns below 150K **and** 10 turns above 300K: 46 sessions qualified.

Within the same session, the median latency above 300K was **2.45×** the median below 150K. 38 of 46 sessions exceeded 1.5×; 30 exceeded 2×. The worst: 3.3s → 43.7s, a 13× gap.

Same task, same day, same model. The only variable was how much was piled into the window.

## 6 Compaction works; my timing did not

In the original 90-day window I compacted 17 times. **16 of them happened above 545K — 13 of those above 860K.** After compaction, what was left? 12–20K.

So each compaction threw away 98% of the content. **Keeping a long session "to preserve detail" is an illusion — the detail was already gone, just later, and I paid several extra hours of waiting for the privilege.**

Does compaction actually help? I compared the 25 turns before and after each event:

**Table 4　Latency and context before and after compaction (25 turns each)**

| Before | After | Context |
|---:|---:|:--|
| 33.2s | 3.5s | 533K → 92K |
| 72.7s | 2.4s | 464K → 75K |
| 51.3s | 2.4s | 1002K → 99K |
| 19.4s | 3.2s | 959K → 92K |
| 13.3s | 4.0s | 903K → 104K |

All 17 were immediately faster. No exceptions. Compaction works; my timing was wrong.

## 7 Error rates did not rise; correction phrases did

I expected long contexts to make tool calls fail more often. The data says no: the tool error rate fell from 3.0% to 2.5%, and all 86 API errors happened below 150K — session-start overload and network issues, not context length.

But another signal rises. I counted correction phrases in my own messages ("no", "that's wrong", "try again"): the rate goes from **0.1% to 1.8%**. Only 27 events, so treat it as directional — but it matches the official description of context rot: attention spreads thin, and old, irrelevant content starts to distract from the current task (Claude Code team, 2026; Hong et al., 2025).

There is a subtler cost too: **compaction happens when the model is at its least capable.** The Claude Code team puts it plainly: *"due to context rot, the model is at its least intelligent point when compacting."* (Claude Code team, 2026)

## 8 The slowdown rate depends on the task

The original analysis treated context as the only variable and pooled every turn into one curve. After 12-04 a pattern kept recurring: at roughly 300K of context, paper revision was already taking tens of seconds per turn, while a script or file-organising session in the very same hour finished in seconds to low tens of seconds.

Splitting the 856 sessions and 53,759 turns of 11-12 to 12-16 by task type makes the gap plain. Writing and editing accounts for 28 sessions (18,989 turns), filing and monitoring 34 (11,222), coding and operations 34 (11,728), job search and administration 13 (4,737), and scheduled automation 736 (6,797). Eleven short sessions (286 turns) could not be classified and are left out.

**Table 5　Median latency by task type and context range**

| Task type | Turns | <150K | 150–300K | 300–500K | Slope (s/100K) |
|:--|---:|---:|---:|---:|---:|
| Writing & editing | 18,989 | 3.9s | 8.0s | 13.1s | 2.83 |
| Job search & admin | 4,737 | 3.0s | 5.3s | 10.5s | 2.32 |
| Filing & monitoring | 11,222 | 2.8s | 3.8s | 6.5s | 1.14 |
| Coding & ops | 11,728 | 3.1s | 4.8s | 5.9s | 0.86 |
| Scheduled automation | 6,797 | 2.1s | 3.0s | — | 0.59 |

Writing and editing still has 3,203 turns at ≥500K (median 19.2s), against 8.4s for coding and operations (2,991 turns). Scheduled automation has 99% of its turns below 150K and only 125 turns at 150–300K, so its slope is fitted to the first two buckets only and serves as a baseline.

<figure>
<img src="/images/posts/when-to-compact/en/fig2-task-type-latency.png" alt="Median latency against context size for four task types">
<figcaption>Figure 2　Median latency against context size for four task types (2026-11-12 to 12-16)
<p>The x-axis uses the midpoints of the three ranges in Table 5 (75K, 225K, 400K). Writing and job-search lines rise visibly faster; filing and coding stay below 7 seconds even at 300–500K.</p>
</figcaption>
</figure>

**Table 6　Within-session pairing, output control, and task structure**

| Task type | Within-session ratio (sessions) | Ratio with output held to 100–1,000 tokens | Median output per turn | Turns per prompt |
|:--|---:|---:|---:|---:|
| Writing & editing | 2.97× (21) | 3.64× | 378 | 28 |
| Job search & admin | 4.02× (6) | 3.94× | 436 | 21 |
| Filing & monitoring | 2.18× (12) | 2.28× | 355 | 18 |
| Coding & ops | 1.90× (12) | 2.00× | 411 | 21 |
| Scheduled automation | — | — | 236 | 10 |

Note: the within-session ratio is the median across sessions of the 300–500K median divided by the <150K median, with at least 10 turns on each side. The output-held ratio keeps only turns with 100–1,000 output tokens and then compares median latency at 300–500K with <150K.

<figure>
<img src="/images/posts/when-to-compact/en/fig3-slowdown-rate.png" alt="Median latency increase per additional 100K tokens by task type">
<figcaption>Figure 3　Median latency increase per additional 100K tokens, by task type (s)
<p>From a linear fit to the median latency at the three range midpoints in Table 5. Scheduled automation uses only the first two ranges and gives 0.59 s/100K.</p>
</figcaption>
</figure>

What the tables say:

- **Writing and editing is the steepest.** Median latency rises from 3.9s below 150K to 13.1s at 300–500K, an increase of 2.83s per +100K. Across the 21 pair-able writing sessions the within-session ratio has a median of 2.97× (IQR 2.09–5.26×), the worst being 9.59× (2.25s → 21.56s). Job search and administration is also document-heavy (résumés, ledgers, qualification dossiers) and sits in the same band at 4.02×.
- **Execution tasks age far more gently.** Coding and operations adds 0.86s per +100K and 1.90× within sessions; filing and monitoring adds 1.14s and 2.18×; scheduled automation moves only from 2.1s to 3.0s between its two populated ranges.
- **Longer outputs do not explain it.** Median output per turn is 355–436 tokens and median thinking tokens 98–128 across the four main types. Restricting to turns with 100–1,000 output tokens leaves writing at 3.64× and the ordering intact (Table 6). Cache-hit rates are above 99.8% in all four.
- **Peak-hour scheduling does not explain it either.** Pairing turns by date, hour and the 250–450K context band yields 66 pairs in which writing is slower in 44 (67%), with a median ratio of 1.63× and 25 pairs above 2×. The extremes are stark: at 14:00 on 12-16 a literature-review session had a median latency of 114.8s against 7.7s for a coding session in the same hour (15.0×); at 16:00 on 12-07 a writing session ran at 91.4s against 7.6s for filing (12.1×).
- **A descriptive feature, not a causal account.** Writing sessions average 28 tool round-trips per user instruction, against 10 for scheduled automation. The complexity of long-document revision shows up in the data as longer tool chains and repeated reads, edits and renders. It co-occurs with the steeper curve; the transcripts cannot tell which causes which, and Section 13 records this as an open question.

## 9 Compaction timing splits by task type too

On 12-04 I lowered the auto-compact window from 900000 to 500000. Between then and 12-16 the machine logged 43 compactions: 32 automatic and 11 manual. Where they fired is more interesting than the threshold itself:

**Table 7　Compaction events before and after the threshold change (2026-11-12 to 12-16)**

| Phase | Trigger | Events | Context before | Median latency, 15 turns before |
|:--|:--|--:|:--|--:|
| Before 12-04 | Auto | 8 | 868K (867–888K) | 12.0s |
| Before 12-04 | Manual | 8 | 773K (479–1012K) | 25.3s |
| After 12-04 | Auto | 32 | 468K (466–475K) | 10.4s |
| After 12-04 | Manual | 11 | 368K (282–529K) | 30.4s |

- **The automatic net is pinned at 468K.** All 32 automatic events fall between 466K and 475K and cover every type: writing and editing 14, filing and monitoring 10, job search and administration 7, coding and operations 1. It fires at the threshold regardless of speed.
- **Manual compaction happens only in writing, and far below the threshold.** All 11 manual events after 12-04 occurred in writing and editing sessions (10 in paper-revision sessions and 1 in a literature review), at a median context of 368K — about 100K below the automatic net, range 282–529K. Their median latency over the preceding 15 turns was 30.4s, close to three times the 10.4s seen before automatic events. What drives manual compaction is "already too slow to work", not a percentage.
- **The 12-16 example.** A literature-review session was compacted manually at 292K; the 15 turns before it had a median latency of 66.1s, and the 14:00 hour for that session ran at 114.8s against 7.7s for a coding session in the same hour. The context was nowhere near the 466K automatic line, yet the session was too slow to use; after compaction it dropped to about 14K.

In other words, **the automatic threshold prevents a blow-up, while task type already decides when compaction is actually needed.** Writing sessions hit the manual line at 300–400K; execution sessions coast to 468K and let the automatic net catch them without feeling slow.

## 10 Four ways to survive a long project

Knowing that you should compact is not enough. You also have to answer why the other three options are worse. Here is what my data can actually separate:

**Table 8　Four ways to handle a long-running session**

| Option | What it keeps | Cost | When it fits |
|:--|:--|:--|:--|
| No compaction | The full history | Latency keeps rising (14.8s median at ≥700K), and attention spreads thin | Short tasks, or an unbroken chain of reasoning |
| Compaction | The key thread, as summarized by the model | One lossy step (12–20K left in my runs), often at the model's least capable moment | The task is unfinished but the conversation must continue |
| New session | Only the files you choose to read back | You must write the conclusions to disk first | Multi-day, multi-stage projects |
| Files + new session | Every key conclusion, lossless | Manual curation | The default for long projects |

For months I chose only between the first two rows. The last two are the answer for multi-day work, and the thresholds below only solve a problem inside the second row.

## 11 My thresholds

The original version set a single manual line at 300K. The 12-16 update splits it into three tiers by task type:

**Table 9　Compaction thresholds tiered by task type**

| Task type | Start wrapping up | Compact manually | Automatic net |
|:--|:--|:--|:--|
| Writing & editing, job search & admin | 200–250K | **250–300K** | 500K (observed 468K) |
| Filing & monitoring, coding & ops | 300K | 350–400K | 500K (observed 468K) |
| Scheduled automation | Not needed | Not needed | 500K (observed 468K) |

The configuration keeps `autoCompactWindow = 500000` (threshold = window − 13000, observed firing at 466–475K) as a safety net only. A manual compaction should always carry a hint about what to keep and what to drop:

> Keep: current project paths, conclusions already reached, open tasks.
> Drop: debugging detours, failed attempts, long tool output.

My manual compactions have sat at a median of 368K, with 30 seconds of waiting behind them — still late. For writing tasks the table above says to act at 250–300K. The estimated saving is about 10% of waiting time at a 500K cap and about 30% at 300K, but the numbers are not the important part.

## 12 Rule of thumb

**Read the task type first, then ask whether the work is finished.** A context percentage is necessary but not sufficient. Writing and job-application work adds nearly 3 seconds per +100K; wrap up at 200–250K and compact at 250–300K. Coding, operations and filing age more slowly and can run to 350–400K. Scheduled batch jobs can simply be caught by the 500K net. Whatever the tier, the question that matters is still **"is this piece of work finished?"**

The Claude Code team's rule of thumb: **start a new task, start a new session** (Claude Code team, 2026). The reason is simple. Compaction is lossy; `/clear` is not. Compaction lets the model decide what mattered. A new session lets you decide what to carry forward. I have 47 sessions spanning more than 24 hours, the longest 194 hours — for multi-day projects the answer is not to keep compacting, but to write the state into a file and start fresh from that file.

**Files are lossless. Summaries are not.**

One more thing: cost is not a reason to compact. Cache hit rates stayed above 99% all the way through; a turn at 100–150K cost ¥0.007 and one above 700K cost ¥0.019. A factor of 2.7. **What long contexts cost you is time, not money.**

## 13 Limits and open questions

These conclusions have a clear scope. Using them outside it will mislead you:

1. **One machine, one model.** The sample is one machine and one model with a 1M window. Change either and the 200K/300K turning points may move; they need to be re-measured.
2. **Latency includes server-side queueing.** Cross-day numbers are not comparable. I controlled for confounding with within-session pairs (46 sessions), but there was no randomization and no repeated trial, so the causal claim is bounded.
3. **I measured speed and tool errors, not answer quality.** There is no independent evaluation of whether compacted answers are better. "Faster after compaction" does not mean "more accurate after compaction."
4. **The correction-phrase sample is 27 events.** It is directional evidence only, not enough to support a strong claim that long context makes people easier to mislead.
5. **API calls and other clients are not covered.** The results hold for Claude Code sessions and should not be generalized to every LLM workflow.
6. **Task type is a session-level manual label.** Each session is classified as a whole from its opening instruction and main object; a few long sessions mix work (a paper-revision session also runs scripts). Scheduled-automation sessions are numerous (736) but 99% of their turns sit below 150K, so their slope rests on two buckets and is a baseline only.
7. **The updated window is only 35 days.** Local transcripts go back to 2026-11-12, so the original 90-day absolute numbers cannot be compared with the update; within the new window only 21 writing sessions and 6 job-search sessions are pair-able, so the type-level ratios carry wide confidence intervals.
8. **The mechanism is unidentified.** Writing remains slower under the same date, hour and output length, which rules out peak-hour load and longer outputs. Why its requests are slower — local document processing or rendering tying up the machine, longer tool chains, cache prefixes, or server routing — is not visible in the transcripts. This article reports a grouping difference, not a causal effect of task type.

## References

- Anthropic. (2026). *Claude Code best practices*. https://code.claude.com/docs/en/best-practices
- Claude Code team. (2026). *Using Claude Code: Session management and 1M context*. https://claude.com/blog/using-claude-code-session-management-and-1m-context
- Hong, K., Troynikov, A., & Huber, J. (2025). *Context rot: How increasing input tokens impacts LLM performance*. Chroma. https://research.trychroma.com/context-rot
- Liu, N. F., Lin, K., Hewitt, J., et al. (2024). *Lost in the middle: How language models use long contexts*. Transactions of the Association for Computational Linguistics, 12, 157–173. https://arxiv.org/abs/2307.03172
