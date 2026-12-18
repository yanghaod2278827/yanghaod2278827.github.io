---
title: Why I wrote a status line for Claude Code
slug: why-i-wrote-a-statusline
date: 2026-10-30
lastmod: 2026-12-18
tags: ["Claude Code"]
categories: ["Tools"]
cover:
  image: /images/covers/en/why-i-wrote-a-statusline.png
  hidden: true   # 方形设计封面不适合当 PaperMod 横幅；保留给 og:image
  alt: ""
  caption: ""
summary: The official cost figure was off from my real bill by 69×. That's not something I can ignore.
---

> **Abstract**: This article describes why and how I built a status line for Claude Code. The trigger was that its built-in cost counter applies Claude's prices to third-party models: one session was reported at $45.45, against ¥4.66 at the provider's real prices — a factor of 69, with no error raised. A subtler bug was that transcript files write one line per content block, each carrying the same usage object, so any line-by-line sum overcounts by roughly 2.4×. The status line does three things: deduplicate by message.id, price each request at the rate then in force, and move the balance in the same frame as the spend, adding peak/off-peak pricing, cache hit rate, and holidays. The value was understanding why the numbers were wrong.
>
> **Keywords**: Claude Code; status line; token billing; deduplication; third-party API

## 1 Introduction

I run Claude Code against a third-party API. One day I glanced at its built-in cost counter and saw something absurd: the same session, reported as `$45.45` — over three hundred yuan at the exchange rate of the day — while at the provider's published prices it cost `¥4.66` (DeepSeek, 2026).

A factor of 69.

## 2 Why the gap

Claude Code computes the cost field itself. It's accurate for the models it knows about — Anthropic's own. For third-party models it doesn't recognise, it applies Claude's prices (Anthropic, 2026a). A model that costs a few yuan gets billed at flagship rates, and the difference is two orders of magnitude.

The nasty part is that **it doesn't fail loudly**. The number looks plausible. You won't doubt it until you reconcile against a real bill.

## 3 A subtler bug

While writing this I dug through Claude Code's transcript files and found that it writes **one line per content block** for a single response — one for thinking, one for text, one for tool_use — and every one of those lines carries the *same* `usage` object.

Any tool that sums tokens line by line will overcount by roughly 2.4×. Several popular statistics tools step right into it (ccusage, 2026).

## 4 So I wrote this

[claude-statusline](https://github.com/yanghaod2278827/claude-statusline) does three things:

1. **Deduplicates by `message.id`** — one response counts once
2. **Prices each request at the rate in effect at the time** — a request at 09:59 and one at 10:01 are billed differently
3. **Moves the balance in the same frame as the spend**, instead of jumping every two minutes

It also handles peak/off-peak pricing and cache hit rate. Public holidays live in the price table (`peak.holidays`, configurable and filled through 2027), so long breaks are no longer billed as weekdays.

The 2.4× issue later grew into [a note of its own](/en/notebook/token-bill-ccusage-double-counts/), with the deduplication rule and how to verify it.

v1.0.0 shipped on 2026-11-12: peak detection pinned to the billing timezone (`peak.utc_offset`), holidays filled through 2027, the balance currency read fixed, and Linux/Windows CI added.

On 2026-12-17 it gained a compaction hint: when the median latency of the last five valid turns exceeds 20 seconds for two consecutive windows and context is at least 180K, the status line appends a red "slow {s}s/turn · compact recommended"; a companion `UserPromptSubmit` hook nudges toward a prompted `/compact` on the next submission. The rule and its backtest are in [When should you compact?](/en/posts/2026/12/when-to-compact/).

## 5 One more thing

After finishing it I looked around and found that others had built similar tools, some more complete than mine. I don't regret it — **writing it was how I worked out why the numbers were wrong**, and that's worth more than one more tool.

If you're running Claude Code against a third-party API, do one thing before installing anything: find out what your provider actually charges. A surprising share of the price tables floating around are wrong.

## References

- Anthropic. (2026a). *Claude pricing*. https://claude.com/pricing
- Anthropic. (2026b). *Statusline*. https://code.claude.com/docs/en/statusline
- ccusage. (2026). *ccusage*. https://github.com/ccusage/ccusage
- DeepSeek. (2026). *Models and pricing*. https://api-docs.deepseek.com/quick_start/pricing/
