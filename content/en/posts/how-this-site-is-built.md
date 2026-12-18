---
title: How this site is built
slug: how-this-site-is-built
date: 2026-10-30
lastmod: 2026-12-18
tags: ["Site Building"]
categories: ["Meta"]
cover:
  image: /images/covers/en/how-this-site-is-built.png
  hidden: true   # a square design cover makes a poor PaperMod banner; kept for og:image
  alt: ""
  caption: ""
summary: Hugo plus PaperMod. Every number is fetched by a script, and the site documents itself.
---

> **Abstract**: This article documents how the site is built: Hugo for static generation, PaperMod as the skeleton, nine content types organised as sections. Every statistic on the page is fetched by a script and committed as JSON, then read at build time; a failed fetch leaves the numbers at their previous value instead of breaking the build. The article explains the trade-off of vendoring the theme rather than using a submodule, how the Chinese and English halves pair by matching path and slug, and how GitHub Actions plus local scheduled tasks keep the data fresh.
>
> **Keywords**: static site; Hugo; PaperMod; data pipeline; GitHub Pages

## 1 Introduction

Nine kinds of content live here: a **blog**, **notes split by topic**, **films**, an **activity timeline**, **publications**, **project cards**, **media charts**, a **release calendar**, and **visit statistics**. All built with Hugo (Hugo, 2026) on a lightly customised PaperMod theme.

## 2 Why Hugo

I looked at [DIYgod](https://diygod.cc)'s personal site (the author of RSSHub and xLog) as a reference. Three structural ideas were worth borrowing: split content into topic collections, let scripts generate the numbers, and keep the theme source in the repo instead of installing it as a dependency. His site runs on something other than Jekyll these days, but those choices do not depend on the framework.

I avoided anything that needs a runtime: Hugo is a single binary, a one-character edit refreshes in under a second, and its `data/` directory happily holds scraped JSON.

## 3 The theme: PaperMod

Until November 2026 the site used hand-written templates (dashed grid background, stacked dashed cards). It looked good but every feature had to be built by hand. Switching to [PaperMod](https://github.com/adityatelange/hugo-PaperMod) (Atelange, 2026) bought search, archives grouped by year and month, a table of contents, related posts and dark mode. I first came across the theme on [Lilian Weng's site](https://lilianweng.github.io/) — also Hugo + PaperMod — and after reading it for a while, "a personal site should look like this" stuck.

The theme is **vendored into the repo** (`themes/PaperMod/`, not a submodule): CI needs no extra configuration and upgrading means replacing one directory. The trade-off is a more document-like card style, so seven pages stay custom — films, activity, publications, projects, media charts, schedule and browse — with a single `custom.css`.

## 4 Where the numbers come from

**Table 1　Sources of the numbers on this site**

| Number | Source |
|:--|:--|
| Post/note counts, category and tag counts | Hugo, at build time |
| Repo stars, project cards | `scripts/fetch_data.py` against the GitHub API |
| Films watched, short reviews | `scripts/fetch_douban.py` (needs a cookie) |
| Activity timeline | `scripts/fetch_activity.py` against a local RSSHub (Douban status, GitHub, Bilibili) plus `fetch_douyin.py` for Douyin; also Douban review edits `douban_edits.json` and this site's own post publish/update records (read from `date` / `lastmod` in `content/`) |
| Publications | `scripts/fetch_orcid.py` against the public ORCID record |
| Media charts | written daily by the `影视热榜监控` project into `data/media_charts.json` |
| Pageviews, top pages | CI calls the GoatCounter API at build time (read-only token) into `data/analytics.json` |

None of them are typed in by hand. The scraped JSON is committed, so the build reads it directly — **a failed fetch never breaks the build**, the numbers just stay at their last value. The whole pipeline — fetch cadence, failure policy and the feedback loop — is in [where a static site's data comes from](/en/posts/2026/11/static-site-data-pipeline/); rating-scale handling is in [Douban 10, IMDb 10, Letterboxd 5](/en/posts/2026/12/media-rating-scales/).

## 5 Content layout

```
content/zh/     Chinese (site root)
content/en/     English (/en/ prefix)
  ├── posts/      blog
  ├── notebook/   technical notes
  ├── movies/     films
  ├── activity/   activity timeline
  ├── publications/  publications
  ├── projects/   project cards
  ├── charts/     media charts
  ├── schedule/   release calendar
  └── browse/     visit statistics
```

Each is a Hugo section with its own `_index.md`; translations pair up by matching path and slug.

## 6 Search and archives

Search is entirely client-side: the build also emits an `index.json`, and `/search/` filters it with fuse.js. Chinese works by substring, no backend involved.

## 7 Deployment

Push to GitHub; Actions runs `fetch_data.py` and `fetch_analytics.py`, then `hugo --minify --gc`, and publishes to Pages (GitHub, 2026). Freshness comes from local scheduled tasks: `ActivitySync` every two hours (films, activity, Douyin) and `MediaReleasesMonitor` daily (media charts); they commit only on change, and the push triggers a deploy. Visit statistics are the one thing fetched at build time, with a read-only token from repository secrets.

---

This page is its own documentation: to change something, find the corresponding file in the repo.

## References

- Atelange, A. (2026). *PaperMod*. https://github.com/adityatelange/hugo-PaperMod
- GitHub. (2026). *GitHub Pages documentation*. https://docs.github.com/en/pages
- Hugo. (2026). *Hugo documentation*. https://gohugo.io/documentation/
