---
title: Without hasCJKLanguage, every Chinese post reads as 1 minute
slug: hugo-cjk-wordcount
date: 2026-11-20
lastmod: 2026-12-18
tags: ["Site Building"]
summary: Hugo counts words by whitespace, so 1700 Chinese characters count as 95 words and reading time always reads one minute.
---

PaperMod's "N min read" showed "1 min" for three posts in a row — including a 1700-character article.

## Cause

Hugo counts words by **whitespace**. Chinese has none between characters, so:

- 1700 Chinese characters → `.WordCount` ≈ **95**
- 95 / 500 ≈ 0.19 → still rounds up to 1 minute

It affects more than reading time: `.Summary` truncation and `related` scoring use the same number.

## Fix

One line in the site config:

```toml
hasCJKLanguage = true
```

Hugo then counts CJK characters individually; the same post reports ~1700, and reading time comes out right: the built-in `.ReadingTime` uses 500 words per minute rounded up (1700 characters → 4 minutes), and PaperMod reads it directly. Only override the template if you want a different pace — say 350 characters/min for Chinese and 200 words/min for English:

```go
{{ $cpm := 200 }}
{{ if eq site.Language.Lang "zh" }}{{ $cpm = 350 }}{{ end }}
{{ $mins := math.Max 1 (math.Round (div (float .WordCount) $cpm)) }}
```

## Caveat

This is a **site-wide switch**: every page's `.WordCount` and `.Summary` change with it. If anything sorts or filters by word count, re-check it.

The check is trivial: pick a Chinese post whose length you know and see whether the rendered number matches length ÷ reading speed.
