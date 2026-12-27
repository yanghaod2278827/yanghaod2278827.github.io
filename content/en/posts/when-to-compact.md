---
title: When should you compact? I analyzed my own transcripts
slug: when-to-compact
date: 2026-12-04T16:30:00+08:00
lastmod: 2026-12-18
tags: ["Claude Code", "Data Verification"]
categories: ["Tools"]
cover:
  image: /images/covers/en/when-to-compact.png
  hidden: true
  alt: ""
  caption: ""
summary: "798 sessions, 44,402 turns, 90 days. Latency doubles at 200K — and 16 of my 17 compactions happened above 545K. A longer window first split the slowdown rate by task; then showed that was a disguise: six in ten turns carried images in context, and image-carrying turns are twice as slow at the same token count. A third update made the trigger adaptive too: replaying a speed rule — median latency of the last five valid turns above 20s with context ≥180K — puts writing sessions at a median trigger of 233K and filing/coding at 357–365K without classifying the task, and is now deployed as a status-line hint and hook."
---

> **Abstract**: This article tests the feeling that a long session should be compacted at half the window, using local transcripts. The original analysis covered 90 days to 2026-12-04 — 798 sessions and 44,402 turns. Latency does not jump at one point; it climbs continuously, doubling at 200K. Turns above 300K are 41% of the total but consume 65% of all waiting time. Compaction itself works, yet 16 of my 17 events happened above 545K. Extending the window to 2026-12-16 (the 35 days still on disk: 856 sessions, 53,759 turns) showed that the slowdown rate is also task-dependent. Writing and editing tasks add 2.83 s of median latency per 100K tokens; coding and operations tasks add 0.86 s. Within the same writing session, the median at 300–500K is 2.97× the median below 150K. Under the new threshold, all 32 automatic compactions fell between 466K and 475K, while all 11 manual compactions occurred in writing sessions, at a median of 368K. The rule is therefore now tiered by task type rather than fixed at 300K. A same-day addendum narrowed the variable once more: over 35 days, 60.0% of turns had at least one image in context, and within the same context range those turns had twice the median latency of image-free ones. Writing sessions carried images in 88.7% of their turns; among their image-free turns the slowdown slope was only 0.79 s per 100K tokens, practically the same as coding and operations. The 12-17 update replaces the predicted tier with an observed signal: when the median latency of the last five valid turns (100–1,000 output tokens) exceeds 20 seconds for two consecutive windows and context is at least 180K, the speed trigger fires. First-trigger medians are 233K for writing and editing, 261K for job search and admin, 365K for filing and monitoring, and 357K for coding and operations — the tiered rule emerges without classifying the task. The rule is deployed as a status-line segment and a `UserPromptSubmit` hook.
>
> **Keywords**: context window; compaction; latency; screenshots; adaptive triggering; Claude Code; measurement

## 1 Introduction

I had a feeling that long sessions get slower, and that the answers get worse near the end. I assumed it was in my head.

Then I parsed 90 days of transcripts: **798 sessions, 44,402 turns**, each with its real context size and round-trip time. The data was worse than the feeling.

Later I noticed something the single curve had hidden: at the same 300K of context, revising a paper already felt unbearable while a batch script almost showed no strain. After I moved the automatic threshold to 500K on 2026-12-04, I re-analysed the records up to 2026-12-16 by task type. **The rate of slowdown is not one curve either.**

That evening I took one more layer apart. The literature-review session that had been "unusually slow" was carrying dozens of web screenshots in its context; re-scanning 35 days of transcripts for whether the context held any image showed that **images are a more direct variable than task type** — nearly nine in ten writing turns carry images, and among image-free turns the slopes of all task types are almost identical.

The next day I pushed the question of the trigger one step further: instead of guessing the task type and applying its tier, watch the response speed itself. Section 11 replays a speed-triggered rule on the same round cache and wires it into the status line and a hook.

**Table 1　Revision log**

| Version | Data window | Change |
|:--|:--|:--|
| 2026-12-04 original | 90 days to 12-04: 798 sessions, 44,402 turns | Latency curve, compaction effect, 300K / 500K thresholds |
| 2026-12-16 update | 2026-11-12 to 12-16 (35 days): 856 sessions, 53,759 turns | Sections 8–9 added: slowdown rate and compaction timing by task type; thresholds tiered by task type |
| 2026-12-16 addendum | 396 turns from one session; full 35-day rescan (53,738 turns) | Section 10 added: screenshots and images in context; Section 8's task-type reading revised (most of the gap is who is reading images) |
| 2026-12-17 update | Same 35-day round cache (150 sessions with ≥15 rounds) | Section 11 added: speed-triggered compaction replay and the status-line/hook implementation; former Sections 11–14 become 12–15 |

The original 90-day numbers remain as of 2026-12-04. Locally, transcripts only go back to 2026-11-12 (older ones have been cleaned up), so the update uses the 35-day window of 11-12 to 12-16; the two absolute sets are not directly comparable.

## 2 Seven questions first

A question like "when should I compact?" tempts you to start with a single chart. It is better to split it first.

**Table 2　Seven questions this post answers**

| # | Question | Test | Answer |
|:--|:--|:--|:--|
| Q1 | Does latency jump at some point? | Median and P90 by bucket | No. It climbs continuously; the median doubles at 200K |
| Q2 | Is the slowdown caused by context or by server load? | Within-session pairing | Above 300K is 2.45× below 150K |
| Q3 | Does compaction help, and was I doing it late? | 25 turns before and after | All 17 events got faster; 16 happened above 545K |
| Q4 | Does the slowdown rate depend on the task? | Type × context buckets, within-session pairs, same-hour controls | Writing 2.83 s/100K vs coding 0.86; but 88.7% of writing turns carry images, and without them both are about 0.8 |
| Q5 | Where should the line be, and when should I act? | Thresholds, compaction events, cost | Writing: compact at 250–300K; execution tasks wrap up from 400K, with 500K as a net |
| Q6 | Are images a variable of their own? | Same-day within-session controls + 35-day image rescan | 60% of turns carry images; twice as slow in the same range; most of the task gap is differences in image share |
| Q7 | Can response speed trigger compaction? | 35-day replay + status-line/hook | Last 5 valid turns median >20s × 2 windows, ctx≥180K: writing 233K, filing/coding 357–365K |

The first three ask whether the slowdown is real, whether context causes it, and whether compaction is worth it. Q4 asks whether all tasks age alike. Q5 turns the answers into a rule. Q6 is the evening addendum: it takes Q4's answer one layer further apart. Q7 is the next day's closure: skip the classification and trigger on speed itself. Section 14 gives the rule of thumb; Section 15 lists where these conclusions stop applying.

## 3 Definitions first

- **Context occupancy**: the sum of `input + cache_creation + cache_read` on the last assistant message. Not the transcript file size, and not the turn count — the transcript is the full history and does not shrink after compaction.
- **Latency**: round-trip time for one turn, from sending the message to receiving the complete reply, including queueing and generation. Not time to first token.
- **Compaction**: handing the history to the model to summarize, then continuing in the same session. Lossy.
- **New session**: `/clear` or a fresh session. You carry forward only what you have written to a file. Lossless relative to the history.
- **Task type**: each session is assigned as a whole from its opening instruction and main object of work to one of five classes — writing and editing, filing and monitoring, coding and operations, job search and administration, and scheduled automation (template sessions launched by scheduled tasks). Where a long session mixes kinds of work, it is labelled by the dominant one.
- **Image-carrying turn**: a turn whose context holds at least one image (a PNG/JPG read by the Read tool, or an image pasted directly). The count accumulates images that entered the context since the last compaction and resets at compaction — old images are discarded together with the old history.

Every number below uses these definitions. Context occupancy takes one snippet:

```python
u = last_message["usage"]
ctx = (u["input_tokens"]
       + u["cache_creation_input_tokens"]
       + u["cache_read_input_tokens"])
```

`cache_read_input_tokens` is usually the bulk of it; leaving it out undercounts by an order of magnitude. The [status line](/en/posts/2026/10/why-i-wrote-a-statusline/)'s `ctx xK/1M` uses the same definition. Take the last record only — never sum the history.

Sections 4–7 keep the original 90-day window to 12-04. Sections 8–10 use the 35-day window of 11-12 to 12-16: 856 sessions and 53,759 usable turns, excluding side-chain records and gaps of 1800 seconds or more. Section 10 also looks at one session on 12-16 and the other sessions running the same day; the historical rescan uses the same 35-day window cut at 16:22 and yields 53,738 turns across 854 sessions (the gap to Section 8 is a parser boundary, under 0.1%). Section 11 reuses the same 35-day round cache, taking its 150 sessions with at least 15 rounds.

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
<!-- fig-values: 50,150,250,350,450,600,800,2.3,3.5,5.7,7.0,8.6,10.1,14.8,11.8,14.0,22.3,28.0,38.9,46.5,66.1 -->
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
<!-- fig-values: 75,225,400,3.9,8.0,13.1,3.0,5.3,10.5,2.8,3.8,6.5,3.1,4.8,5.9 -->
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
<!-- fig-values: 2.83,2.32,1.14,0.86,0.59 -->
</figure>

What the tables say:

- **Writing and editing is the steepest.** Median latency rises from 3.9s below 150K to 13.1s at 300–500K, an increase of 2.83s per +100K. Across the 21 pair-able writing sessions the within-session ratio has a median of 2.97× (IQR 2.09–5.26×), the worst being 9.59× (2.25s → 21.56s). Job search and administration is also document-heavy (résumés, ledgers, qualification dossiers) and sits in the same band at 4.02×. This is a grouping by task type; Section 10 breaks it into a more specific variable — 88.7% of writing turns carry images in context.
- **Execution tasks age far more gently.** Coding and operations adds 0.86s per +100K and 1.90× within sessions; filing and monitoring adds 1.14s and 2.18×; scheduled automation moves only from 2.1s to 3.0s between its two populated ranges.
- **Longer outputs do not explain it.** Median output per turn is 355–436 tokens and median thinking tokens 98–128 across the four main types. Restricting to turns with 100–1,000 output tokens leaves writing at 3.64× and the ordering intact (Table 6). Cache-hit rates are above 99.8% in all four.
- **Peak-hour scheduling does not explain it either.** Pairing turns by date, hour and the 250–450K context band yields 66 pairs in which writing is slower in 44 (67%), with a median ratio of 1.63× and 25 pairs above 2×. The extremes are stark: at 14:00 on 12-16 a literature-review session had a median latency of 114.8s against 7.7s for a coding session in the same hour (15.0×) — but on later inspection that session had 69 screenshots in its context at the time (Section 10), so this pair can no longer serve as evidence for task type. Dropping the session and re-pairing leaves 40 of 59 pairs with writing slower (68%), median ratio 1.65×, 22 pairs above 2×. The next extreme is 16:00 on 12-07: a writing session at 91.4s against 7.6s for filing (12.1×).
- **A descriptive feature, not a causal account.** Writing sessions average 28 tool round-trips per user instruction, against 10 for scheduled automation. The complexity of long-document revision shows up in the data as longer tool chains and repeated reads, edits and renders. It co-occurs with the steeper curve; the transcripts cannot tell which causes which, and Section 15 records this as an open question.
- **The Section 10 correction.** Once "does the context hold images" is pulled out, the slope for writing turns without images is only 0.79 s/100K, practically the same as coding and operations (0.78); most of the gap between task types is a gap in who reads images and how many. Table 5, Table 6, Figure 2 and Figure 3 are kept as they stand, as descriptions grouped by task type.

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
- **The 12-16 example.** A literature-review session was compacted manually at 292K (with 90 screenshots in its context; see Section 10); the 15 turns before it had a median latency of 66.1s, and the 14:00 hour for that session ran at 114.8s against 7.7s for a coding session in the same hour. The context was nowhere near the 466K automatic line, yet the session was too slow to use; after compaction it dropped to about 14K. The example still shows that "too slow to work" is what drives a manual compaction; why it was that slow requires the screenshot layer — Section 10.

In other words, **the automatic threshold prevents a blow-up, while task type already decides when compaction is actually needed.** Writing sessions hit the manual line at 300–400K; execution sessions coast to 468K and let the automatic net catch them without feeling slow.

## 10 An ignored variable: images in the context

The most extreme same-hour contrast in Section 8 was the literature-review session at 14:00 on 12-16: a median of 114.8s against 7.7s for a coding session in the same hour (15.0×). When I went back to its transcript while writing Section 8, the session had spent that afternoon automating a submission web page: every look at the page put a 2560×1600 full-screen PNG screenshot into context through the Read tool. By 12:00 it held 39 images, by 14:00 it was 69, and at the 16:11 compaction it was 90; the session read 154 images in all, 65.1 MB of base64.

**Table 8　The literature-review session hour by hour on 12-16 (up to the manual compaction at 16:11)**

| Period | Turns | Median latency | P90 | Context | Images (start→end) | Throughput tok/s |
|:--|--:|--:|--:|--:|:--|--:|
| 10:00 | 89 | 4.5s | 16.4s | 406K | 17→40 | 64.5 |
| 11:00 † | 147 | 4.2s | 21.1s | 127K | 40→39 | 47.7 |
| 12:00 | 35 | 41.5s | 125s | 176K | 39→51 | 3.3 |
| 13:00 | 58 | 25.9s | 104s | 216K | 51→69 | 9.1 |
| 14:00 | 29 | 110.4s | 199s | 254K | 69→79 | 1.6 |
| 15:00 | 36 | 60.0s | 161s | 276K | 79→88 | 2.3 |
| 16:00 ‡ | 2 | 125.9s | 166s | 289K | 88→89 | 1.6 |

Note: throughput = output tokens / latency, median over turns. † An automatic compaction at 11:08 (468K → 13K) cleared 49 images, so the 11:00 row spans a compaction; the hourly median was still 4.2s, and the clear slowdown is concentrated after 11:51. ‡ The two turns from 16:00 to 16:11.

At 10:00 the context held 406K with 17–40 images, and the median latency was only 4.5s at 64.5 tok/s — neither context size nor "having images" is a switch by itself. The 11:08 compaction cleared the images and they accumulated again; through 11:40–11:49, with 21–37 images in context, a turn still took only 1.5–8.8 seconds; from 11:51 they suddenly took tens of seconds to minutes and got slower as more piled up. 14:00 was the worst hour, median 110.4s; the single slowest turn took 310.5s and produced 61 tokens, with 73 screenshots in context.

Other sessions in the same window were unaffected. Between 12:00 and 16:10 nine other sessions were running on this machine, none with an image in context: the busiest, a coding session, ran 171 turns with a median context of 281K (larger than the review's) and a median latency of 6.7s at 136 tok/s; the other sessions' 78 turns at ≥300K had a median of 7.6s. The review's 160 turns had a median of 57.8s at 4.0 tok/s, 49.4% of them over 60s, although its median context was only 234K. Comparing within ranges makes it plainer: at 100–200K the review's 48 turns had a median of 34.0s (median 47 images in context) while other sessions' 85 turns took 4.3s; at 200–300K its 112 turns took 66.4s (median 73 images) against 6.7s for 45 turns elsewhere.

Bucketing the day's 396 turns by the number of screenshots in context (Figure 4): 0 images, 4 turns at 75.2 tok/s; 1–20, 86 turns at 43.1; 21–60, 210 turns at 29.3; 61–100, 96 turns at 3.4. The buckets are not a clean dose–response: the 21–60 bucket mixes the fast morning turns (21–37 images at 11:40–11:49 still took only 1.5–8.8s each) with the slow turns after 11:51. Two things can be said: screenshots are the only visible structural difference between this session and the others running at the same time; and once it had slowed, each additional image made it slower (11:51–16:11: turns with ≤60 images, median 35–39s; 61–75, 63.2s; 76–100, 75.9s).

<figure>
<img src="/images/posts/when-to-compact/en/fig4-screenshot-speed.png" alt="Number of screenshots in context against median throughput">
<figcaption>Figure 4　Screenshots in context and median throughput (12-16, literature-review session, 396 turns before compaction)
<p>Bucketed by the number of screenshots in context; turns in parentheses: 0 images 4 turns, 1–20 86, 21–60 210, 61–100 96. The 21–60 bucket mixes fast morning turns, so the buckets are not a clean dose–response relation.</p>
</figcaption>
<!-- fig-values: 75.2,43.1,29.3,3.4 -->
</figure>

The manual compaction at 16:11 (292K → 14K, 198.6s, clearing 90 images) pulled the speed back part of the way: over the 45 turns to 16:35 the median latency was 13.2s (P90 39.7s). The first 4 turns after compaction, with no new image yet, took 3.5s at 53.2 tok/s; then, checking the submission result, 1–20 more screenshots came in (median 15) and the median went back to 14.6s at 12.3 tok/s.

### 10.1 A 35-day rescan: images are common

One session could be a coincidence. So I rescanned turn by turn the same 35-day window from 11-12 to 12-16, counting the images in each turn's context (image blocks that entered the context since the last compaction — PNG/JPG read via the Read tool or images pasted directly; reset at compaction).

The result was far larger than expected: of 53,738 usable turns, **32,264 (60.0%) had at least one image in context**, but they came from only 63 sessions (7.4% of 854). One context held 155 images. In 7 sampled sessions with the most images (1,536 images), every image came through the Read tool, nearly all PNG, each 0.1–0.4 MB of base64 at the median.

**Table 9　Median latency of image-carrying and image-free turns in the same context range (35 days)**

| Context | No image | With image | Ratio |
|:--|:--|:--|--:|
| <150K | 2.4s (13,177 turns) | 4.9s (3,234 turns) | 2.0× |
| 150–300K | 3.3s (6,287 turns) | 7.3s (10,515 turns) | 2.2× |
| 300–500K | 5.0s (2,010 turns) | 10.3s (11,563 turns) | 2.1× |
| ≥500K | — (0 turns) | 12.8s (6,952 turns) | — |

Note: turn counts in parentheses; median image counts of image-carrying turns are 3, 10, 17 and 39; there were 0 image-free turns at ≥500K.

At the same context range, 150K–500K tokens, having images inside doubles the median latency; all 6,952 turns at ≥500K carried images. Peak hours do not explain it: in peak hours, 3.6s without images vs 10.6s with them; off-peak, 2.5s vs 7.9s — 2–3× either way. By image count (0 / 1–5 / 6–20 / 21–60 / 61+), latency also rises monotonically: median 2.9 → 5.4 → 8.5 → 13.9 → 22.2s, median throughput 140 → 81 → 53 → 31 → 17.5 tok/s.

### 10.2 Most of the task-type gap is "who reads images"

Once "is there an image" is pulled out, most of the task-type gap in Section 8 disappears — because the share of image-carrying turns varies by type: writing and editing 88.7% (median 22 images on those turns), job search and administration 81.9% (8), coding and operations 61.9% (5), filing and monitoring 38.2% (7), scheduled automation 0.0%.

**Table 10　Latency slope by task type, image-free vs image-carrying turns (s/100K)**

| Task type | Share of turns with images | Slope, no image | Slope, with image |
|:--|--:|--:|--:|
| Writing & editing | 88.7% | 0.79 | 2.65 |
| Job search & admin | 81.9% | 1.08 | 2.21 |
| Filing & monitoring | 38.2% | 0.66 | 1.24 |
| Coding & ops | 61.9% | 0.78 | 0.67 |
| Scheduled automation | 0.0% | 0.59 | — |

Note: each slope is fitted to the median latency of that group's three context ranges (<150K / 150–300K / 300–500K) at the range midpoints, as in Table 5; scheduled automation has only two populated ranges and uses the value from Table 5.

Among image-free turns the slope for writing and editing is only 0.79 s/100K, practically the same as coding and operations (0.78) and filing and monitoring (0.66); only among image-carrying turns does it rise to 2.65. Within ranges: writing at 150–300K has a median of 2.9s without images (617 turns) and 8.9s with them (5,896 turns); at 300–500K, 5.3s (209 turns) against 13.6s (5,826 turns). Job search behaves the same way (3.5 / 5.7s without images; 5.7 / 11.3s with). In other words, the "writing and editing is the steepest" pattern in Section 8 is mostly "writing sessions read the most images" — revision looks at renders, layout and figures, so reading images is part of the workflow and shows up in the guise of a task type.

This does not make the tiered rule useless: the tiers were set from the surface pattern, and they still catch the slow sessions (writing really should be compacted first); what needs revising is the reason. Dropping the 12-16 session entirely and recomputing gives a writing slope of 2.94 s/100K and 40 of 59 same-hour pairs with writing slower (68%) — Section 8's numbers do not rest on that one session; but once split by images, the task-type line is essentially flat.

## 11 From threshold to signal: triggering compaction on response speed

The tiers above are predictive lines: read the task type, read the context size, and decide in advance where to compact. But in Section 9 the 15 turns before a manual compaction had a median latency of 30.4s, nearly three times the 10.4s seen before the automatic net fired — what actually made me type `/compact` was that responses had already become slow. Since speed itself encodes context length, image load and task type together (Sections 8 and 10), can "how slow were the last few turns" be the trigger directly?

The rule: take the median latency of the last 5 valid turns (100–1,000 output tokens, to keep long answers from dominating), require two consecutive windows above 20 seconds, and a context of at least 180K. Replaying it on the same 35-day round cache (150 sessions with at least 15 rounds, counting sessions whose peak reached 250K) gives the first-trigger positions below.

**Table 11　Speed-triggered compaction: context at first trigger by task type**

| Task type | Sessions with peak ≥250K | Triggered | Median trigger ctx | P25–P75 | Triggered before 300K |
|:--|--:|--:|--:|:--|--:|
| Writing & editing | 22 | 21 | 233K | 207–306K | 16 |
| Job search & admin | 8 | 6 | 261K | 190–323K | 4 |
| Filing & monitoring | 20 | 9 | 365K | 286–429K | 2 |
| Coding & ops | 19 | 7 | 357K | 298–431K | 2 |
| Scheduled automation | 1 | 0 | — | — | 0 |

<figure>
<img src="/images/posts/when-to-compact/en/fig5-speed-trigger-ctx.png" alt="Median context at first speed-triggered compaction by task type">
<figcaption>Figure 5　Median context at first speed-triggered compaction, by task type (35-day round replay)
<p>Rule: median latency of the last 5 valid turns (100–1,000 output tokens) above 20 seconds for two consecutive windows, with context ≥180K; sessions with peak ≥250K only. Without classifying the task, the speed signal puts writing and job search at 230–260K and filing and coding at 350–365K.</p>
</figcaption>
<!-- fig-values: 233,261,365,357 -->
</figure>

No session classification is needed: the speed signal puts writing and job search at 230–260K and leaves filing and coding at 350–365K, almost exactly the manual tiers in Section 13. About half of the filing and coding sessions whose peak passed 250K never triggered (11/20 and 12/19): they stayed fast and never needed an early compaction. Parameter sensitivity supports this: moving the slow line from 18 to 22 seconds shifts the writing median only between 230K and 235K, job search between 261K and 284K, filing between 319K and 409K, coding between 320K and 360K; raising the floor from 150K to 200K drops one job-search and one filing session, leaving writing unchanged.

Two simpler rules were tried and rejected on the replay. "Drop to 0.5× this session's first-10-turn baseline" fires in almost every long session as soon as it crosses the floor (160–210K), with no separation between types — the early baseline is too noisy. A pure throughput threshold (<40 or <50 tok/s) separates the types less well than the latency threshold. Output tokens also have to be limited to 100–1,000: without that, a long answer alone pushes latency past 20 seconds and produces false alarms.

The price of a speed trigger is lag: by the time two windows confirm, another minute or two has passed. It therefore does not replace the tier table in Section 13; it sits on top of the tiers and the 500K automatic net. In the implementation, the status-line script keeps the last 10 valid turn latencies in a ring buffer (`lat`) in its state; when the rule holds it appends a red `slow {s}s -> /compact` segment. A `UserPromptSubmit` hook reads the same state and, on the next submission, injects a system message suggesting a `/compact` with a keep/drop hint. It reminds once per band, re-arming after context grows by another 100K or drops by 50K after compaction. Thresholds live in the `compact_hint` block of the status-line config. The limits are as real as the rest: the rule was chosen on the same data it was evaluated on, with no holdout and no online A/B; the smaller classes have only 6–9 triggered sessions; and a day when the server degrades globally (such as 11-10) raises latency for every session — the 180K floor blocks false alarms in short sessions but not early reminders above 200K.

## 12 Four ways to survive a long project

Knowing that you should compact is not enough. You also have to answer why the other three options are worse. Here is what my data can actually separate:

**Table 12　Four ways to handle a long-running session**

| Option | What it keeps | Cost | When it fits |
|:--|:--|:--|:--|
| No compaction | The full history | Latency keeps rising (14.8s median at ≥700K), and attention spreads thin | Short tasks, or an unbroken chain of reasoning |
| Compaction | The key thread, as summarized by the model | One lossy step (12–20K left in my runs), often at the model's least capable moment | The task is unfinished but the conversation must continue |
| New session | Only the files you choose to read back | You must write the conclusions to disk first | Multi-day, multi-stage projects |
| Files + new session | Every key conclusion, lossless | Manual curation | The default for long projects |

For months I chose only between the first two rows. The last two are the answer for multi-day work, and the thresholds below only solve a problem inside the second row.

## 13 My thresholds

The original version set a single manual line at 300K. The 12-16 update splits it into three tiers by task type:

**Table 13　Compaction thresholds tiered by task type**

| Task type | Start wrapping up | Compact manually | Automatic net |
|:--|:--|:--|:--|
| Writing & editing, job search & admin | 200–250K | **250–300K** | 500K (observed 468K) |
| Filing & monitoring, coding & ops | 300K | 350–400K | 500K (observed 468K) |
| Scheduled automation | Not needed | Not needed | 500K (observed 468K) |

The configuration keeps `autoCompactWindow = 500000` (threshold = window − 13000, observed firing at 466–475K) as a safety net only. Since 2026-12-17 a speed trigger sits on top: when the condition in Section 11 holds, the status line appends a red `slow {s}s -> /compact` segment and a `UserPromptSubmit` hook suggests a `/compact` with a keep/drop hint on the next submission. It does not change `autoCompactWindow`; it only adds a nudge when the manual tier is running late, once per band, re-arming after another 100K or after compaction drops the context. A manual compaction should always carry a hint about what to keep and what to drop:

> Keep: current project paths, conclusions already reached, open tasks.
> Drop: debugging detours, failed attempts, long tool output.

My manual compactions have sat at a median of 368K, with 30 seconds of waiting behind them — still late. For writing tasks the table above says to act at 250–300K. The estimated saving is about 10% of waiting time at a 500K cap and about 30% at 300K, but the numbers are not the important part.

After the addendum, the table reads more like "tiered by how much you read images": writing should be compacted first because 88.7% of its turns carry images. There is also a more direct remedy than any threshold — **control what enters the context**. In a GUI-automation session that advances on screenshots, every 2560×1600 full-screen image you read is a weight of several hundred KB: if a text interface (DOM, UIA, a text export) can tell you the state, do not read the image; if you must, crop and downscale it first, write the conclusion to a file, and do not leave the full screen in the session.

## 14 Rule of thumb

**Read what is in the context first, then the task type, then whether the work is finished.** The same token count is not the same context: on the afternoon of 12-16, in the 200–300K band, 45 turns in other sessions without images had a median of 6.7s, while 112 turns of the submission session carrying a median of 73 screenshots had a median of 66.4s. So the first question is not a percentage but "is this session reading images?" — screenshots, rendered pages and full-page photos all count as heavy; before reading an image ask whether text alone will do, and if not, crop it small. Once images are taken out, writing adds only 0.79 s per +100K, no different from coding and operations (0.78 s); but 88.7% of writing turns carry images, so the old task-type tiering (wrap up at 200–250K, compact at 250–300K) is still a useful surface rule. Whatever the tier, the question that matters is still **"is this piece of work finished?"** A third usable signal is response speed itself: when the median latency of the last 5 valid turns exceeds 20 seconds for two consecutive windows and context is past 180K, stop and compact once rather than waiting for a percentage (Section 11); it is deployed as a status-line hint and a hook, but it only reminds you and does not decide the task boundary.

The Claude Code team's rule of thumb: **start a new task, start a new session** (Claude Code team, 2026). The reason is simple. Compaction is lossy; `/clear` is not. Compaction lets the model decide what mattered. A new session lets you decide what to carry forward. I have 47 sessions spanning more than 24 hours, the longest 194 hours — for multi-day projects the answer is not to keep compacting, but to write the state into a file and start fresh from that file.

**Files are lossless. Summaries are not.**

One more thing: cost is not a reason to compact. Cache hit rates stayed above 99% all the way through; a turn at 100–150K cost ¥0.007 and one above 700K cost ¥0.019. A factor of 2.7. **What long contexts cost you is time, not money.**

## 15 Limits and open questions

These conclusions have a clear scope. Using them outside it will mislead you:

1. **One machine, one model.** The sample is one machine and one model with a 1M window. Change either and the 200K/300K turning points may move; they need to be re-measured.
2. **Latency includes server-side queueing.** Cross-day numbers are not comparable. I controlled for confounding with within-session pairs (46 sessions), but there was no randomization and no repeated trial, so the causal claim is bounded.
3. **I measured speed and tool errors, not answer quality.** There is no independent evaluation of whether compacted answers are better. "Faster after compaction" does not mean "more accurate after compaction."
4. **The correction-phrase sample is 27 events.** It is directional evidence only, not enough to support a strong claim that long context makes people easier to mislead.
5. **API calls and other clients are not covered.** The results hold for Claude Code sessions and should not be generalized to every LLM workflow.
6. **Task type is a session-level manual label.** Each session is classified as a whole from its opening instruction and main object; a few long sessions mix work (a paper-revision session also runs scripts). Scheduled-automation sessions are numerous (736) but 99% of their turns sit below 150K, so their slope rests on two buckets and is a baseline only.
7. **The updated window is only 35 days.** Local transcripts go back to 2026-11-12, so the original 90-day absolute numbers cannot be compared with the update; within the new window only 21 writing sessions and 6 job-search sessions are pair-able, so the type-level ratios carry wide confidence intervals.
8. **The mechanism is still unidentified, but Section 10 offers a candidate.** Writing remains slower under the same date, hour and output length, which rules out peak-hour load and longer outputs; Section 10 then finds that 88.7% of its turns carry images in context, and among image-free turns its slope is nearly the same as other types — most of the task-type gap in Section 8 can be absorbed by the more specific variable "images". Why images slow requests down — multimodal encoding, cache lookup, server routing — is equally invisible in the transcripts; no conclusion yet.
9. **The image effect is observational too.** Nothing in the historical part is an experiment. Turns and sessions "with images" were not randomly assigned: sessions that read images also tend to be the more complex, longer-context ones (image-carrying turns have a median context of 226K–652K, image-free ones mostly 100–200K). Table 9 compares within a context range to hold that confound down, but selection within a range cannot be ruled out. And the 12-16 session was still fast with 17–49 images in the morning, only turning slow at 11:51 (21–37 images at 11:40–11:49 were still 1.5–8.8s), so image count is not a simple threshold switch; server-side load by time of day very likely plays a part. "Screenshots slow it down" is the reading that fits the data best, not a proven cause.
10. **The speed-trigger rule was chosen on the same data it was evaluated on.** There is no holdout and no online A/B; the smaller classes have only 6–9 triggered sessions (writing's 21 are the strongest); a day when the server degrades globally raises every session's latency, and the 180K floor only blocks false alarms in short sessions, not early reminders above 200K; and the speed signal lags the slowdown, so it is a reminder only and does not replace the tier table in Section 13 or the 500K automatic net.

## References

- Anthropic. (2026). *Claude Code best practices*. https://code.claude.com/docs/en/best-practices
- Claude Code team. (2026). *Using Claude Code: Session management and 1M context*. https://claude.com/blog/using-claude-code-session-management-and-1m-context
- Hong, K., Troynikov, A., & Huber, J. (2025). *Context rot: How increasing input tokens impacts LLM performance*. Chroma. https://research.trychroma.com/context-rot
- Liu, N. F., Lin, K., Hewitt, J., et al. (2024). *Lost in the middle: How language models use long contexts*. Transactions of the Association for Computational Linguistics, 12, 157–173. https://arxiv.org/abs/2307.03172
