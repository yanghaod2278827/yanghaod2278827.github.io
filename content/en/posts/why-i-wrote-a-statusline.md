---
title: Why I wrote a status line for Claude Code
slug: why-i-wrote-a-statusline
date: 2026-10-30
lastmod: 2026-12-18
aliases: ["/notebook/token-bill-ccusage-double-counts/"]
tags: ["Claude Code"]
categories: ["Tools"]
cover:
  image: /images/covers/en/why-i-wrote-a-statusline.png
  hidden: true   # 方形设计封面不适合当 PaperMod 横幅；保留给 og:image
  alt: ""
  caption: ""
summary: The official cost figure was off from my real bill by 69×. That's not something I can ignore.
---

> **Abstract**: This article describes why and how I built a status line for Claude Code. The trigger was that its built-in cost counter applies Claude's prices to third-party models: one session was reported at $45.45, against ¥4.66 at the provider's real prices — a factor of 69, with no error raised. A subtler bug was that transcript files write one line per content block, each carrying the same usage object, so any line-by-line sum overcounts by roughly 2.4×; `ccusage` dedupes on `message.id + requestId`, but transcripts have no `requestId`, and its USD column uses a rate card that does not apply to third-party providers. The status line does three things: deduplicate by message.id, price each request at the rate then in force, and move the balance in the same frame as the spend, adding peak/off-peak pricing, cache hit rate, and holidays. The article also records the mtime pre-filter that keeps a full scan fast and three usage traps. The value was understanding why the numbers were wrong.
>
> **Keywords**: Claude Code; status line; token billing; deduplication; third-party API

## 1 Introduction

I run Claude Code against a third-party API. One day I glanced at its built-in cost counter and saw something absurd: the same session, reported as `$45.45` — over three hundred yuan at the exchange rate of the day — while at the provider's published prices it cost `¥4.66` (DeepSeek, 2026).

A factor of 69.

## 2 Why the gap

Claude Code computes the cost field itself. It's accurate for the models it knows about — Anthropic's own. For third-party models it doesn't recognise, it applies Claude's prices (Anthropic, 2026a). A model that costs a few yuan gets billed at flagship rates, and the difference is two orders of magnitude.

The nasty part is that **it doesn't fail loudly**. The number looks plausible. You won't doubt it until you reconcile against a real bill.

## 3 A subtler bug: one response, many lines

To find out what I actually spend in Claude Code, I also installed `ccusage` and pointed it at the local transcripts. The output was tidy, professional and **wrong**: 30.7M tokens for one day, versus 13.2M after deduplicating by `message.id` — **2.4× inflated**.

Transcripts (`~/.claude/projects/**/*.jsonl`) are not one line per message. **A single response is split by content block** — one line starting with `thinking`, one with `text`, one with `tool_use` — and **every one of those lines carries the identical `usage` object** (`cache_read`, `input`, `output` all equal). They are copies of one request, not several requests.

`ccusage` dedupes on `message.id + requestId`, and transcripts **do not contain `requestId`** — so dedupe never fires and each copy is billed separately. Several popular statistics tools step right into it (ccusage, 2026).

Check it yourself: in `ccusage session --json`, the same response appears twice in the raw entries, timestamps 96 ms apart.

## 4 Second problem: dollar prices

The USD column uses LiteLLM's standard rate card. That is fine for OpenAI-style providers and wrong for third-party models priced in another currency. Treat the money column as a trend indicator, not a bill.

## 5 Doing the arithmetic yourself

1. **Deduplicate by `message.id`** — count each id once, regardless of how many content-block lines it produced.
2. **Classify each request by timestamp** — many providers surcharge certain hours.
3. **Apply the provider's official rate card** — read it from the provider's docs, never from constants copied out of someone's open-source repo.

Emit machine-readable JSON (`ensure_ascii=True`, pure ASCII) so a shell prompt can parse it without hitting Windows code-page problems, and do the formatting on the shell side.

## 6 So I wrote this

[claude-statusline](https://github.com/yanghaod2278827/claude-statusline) does three things:

1. **Deduplicates by `message.id`** — one response counts once
2. **Prices each request at the rate in effect at the time** — a request at 09:59 and one at 10:01 are billed differently
3. **Moves the balance in the same frame as the spend**, instead of jumping every two minutes

It also handles peak/off-peak pricing and cache hit rate. Public holidays live in the price table (`peak.holidays`, configurable and filled through 2027), so long breaks are no longer billed as weekdays.

v1.0.0 shipped on 2026-11-12: peak detection pinned to the billing timezone (`peak.utc_offset`), holidays filled through 2027, the balance currency read fixed, and Linux/Windows CI added.

On 2026-12-17 it gained a compaction hint: when the median latency of the last five valid turns exceeds 20 seconds for two consecutive windows and context is at least 180K, the status line appends a red "slow {s}s/turn · compact recommended"; a companion `UserPromptSubmit` hook nudges toward a prompted `/compact` on the next submission. The rule and its backtest are in [When should you compact?](/en/posts/2026/12/when-to-compact/).

## 7 Performance degrades with data volume

The first version scanned every transcript on every run: 0.5 s when small, 17–21 s once the corpus reached 2.78 GB across 549 files — unusable from a prompt that refreshes constantly.

The fix is an **mtime pre-filter**: for a given day, only scan files written during that period. That needs one invariant verified first — transcript timestamps are UTC while mtime is local, so a record dated to a UTC day must have been written after 08:00 local, hence its mtime is at or after local midnight. Verify by byte-comparing pre-filtered output against the full scan for two frozen historical dates. The day view then drops from 17–21 s to 1.5 s.

## 8 Traps worth naming

- **`--offline` is not optional**: without it the tool re-fetches its price table every run — 16.3 s versus 0.25 s, a 60× difference.
- **`--compact` hides the cache column**, and cache reads often exceed 90% of the total — do not add it when you care about volume.
- **Do not detect secrets by "looks like a long random string"** — transcripts are full of hashes and URLs; match exact credential prefixes instead.

## 9 Rule of thumb

> Before trusting a tool's money numbers, look at what it deduplicates on — and confirm that field exists in your data.

If it does not, the totals are just duplicated lines added together.

## 10 One more thing

After finishing it I looked around and found that others had built similar tools, some more complete than mine. I don't regret it — **writing it was how I worked out why the numbers were wrong**, and that's worth more than one more tool.

If you're running Claude Code against a third-party API, do one thing before installing anything: find out what your provider actually charges. A surprising share of the price tables floating around are wrong.

## References

- Anthropic. (2026a). *Claude pricing*. https://claude.com/pricing
- Anthropic. (2026b). *Statusline*. https://code.claude.com/docs/en/statusline
- ccusage. (2026). *ccusage*. https://github.com/ccusage/ccusage
- DeepSeek. (2026). *Models and pricing*. https://api-docs.deepseek.com/quick_start/pricing/
