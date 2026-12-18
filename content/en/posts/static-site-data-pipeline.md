---
title: Where a static site's data comes from
slug: static-site-data-pipeline
date: 2026-11-20
lastmod: 2026-12-18
tags: ["Site Building", "Automation"]
categories: ["Meta"]
cover:
  image: /images/covers/en/static-site-data-pipeline.png
  hidden: true
  alt: ""
  caption: ""
summary: None of the numbers on this site are typed in by hand — seven sources, one local sync task, one fetch at build time, and a feedback loop that had to be closed before it ate itself.
---

> **Abstract**: None of the numbers on this site are typed in by hand. This article takes the data pipeline apart: seven sources — GitHub, Douban, the activity feed, Douyin, ORCID publications, media charts and visit statistics — each with its own scraper and its own traps. Data lands on this machine first and a two-hourly scheduled task commits it only when the content changed, so the build stays static and simply reads the JSON. Visit statistics are the one exception, fetched by CI with a read-only token, and a failed fetch keeps the previous file. The article also explains the feedback loop that had to be closed — a data commit is itself a GitHub event — and the rule that every scraper keeps the old JSON when a fetch fails.
>
> **Keywords**: static site; Hugo; data pipeline; GitHub Actions; web scraping

## 1 Introduction

This continues [the post about how the site is built](/en/posts/2026/10/how-this-site-is-built/). That one said the numbers are produced by scripts; this one takes the pipeline apart: where data comes from, when it is fetched, and what happens when a fetch fails.

## 2 Seven sources, seven kinds of pain

**GitHub (easy).** Stars and project cards come from the GitHub API. The only wrinkle is that `api.github.com` is TLS-intercepted on this machine and Python's certificate bundle rejects it, so the script falls back to the `gh` CLI when urllib raises a certificate error (details in [this note](/en/notebook/urllib-gh-api-fallback/)).

**Douban (medium, needs a cookie).** Watch history is scraped from `movie.douban.com/people/<id>/collect` with a logged-in session. Two traps:

- Douban is touchy about rapid pagination — I have seen it return a login shell and zero items. The scraper is throttled to at most once every four hours.
- Posters **cannot be hot-linked**: `img*.doubanio.com` answers `418 I'm a teapot` directly, and with a referer it returns about 1 KB of anti-leech HTML. They are now downloaded into the repo (about 25 KB each, 270×390) and referenced locally; a monogram tile is only the fallback when a poster is missing.

Edits to an old rating or review never enter a time-window fetch; the detection method is in [how the site notices an edit to a ten-year-old review](/en/posts/2026/12/douban-edit-detection/).

**Activity (the annoying one).** Douban status, GitHub events and Bilibili uploads have no RSS, so a self-hosted [RSSHub](https://docs.rsshub.app/) (one Docker container, host `127.0.0.1:12000` → container 1200; it used to be 1200 until a Windows reserved port range swallowed it in November 2026) turns them into JSON. The public instance answers 403, so self-hosting is not optional (RSSHub, 2026). The Douban status route only accepts a numeric uid; see [this note](/en/notebook/rsshub-douban-numeric-uid/). The activity page also has two non-scraped sources: Douban review edits (`douban_edits.json`) and, added 2026-12-17, this site's own post publish/update records (read from `date` / `lastmod` in `content/`, latest ten).

**Douyin (the worst one).** The RSSHub route needs Chromium, which the standard image does not ship, and the endpoint is signed anyway. The way through is to let the page issue its own requests: Playwright opens the profile and intercepts the XHR responses, leaving signing and cookies to the page (Microsoft, 2026). The details are in [this note](/en/notebook/douyin-playwright-intercepted-api/).

**Publications (the easiest one).** ORCID exposes a public JSON endpoint — one request keyed by ORCID iD returns titles, journals, years and DOIs. No cookie, no browser. Only published entries with a DOI are kept, so anything under review stays out.

**Media charts (medium, a separate project).** Trending and newly added titles across fifteen streaming platforms (expanded from five on 2026-12-01) plus a Douban ranking are fetched daily by the `影视热榜监控` project into `data/media_charts.json`. The site only consumes that JSON. How the three rating scales and their missing values are handled is in [Douban 10, IMDb 10, Letterboxd 5](/en/posts/2026/12/media-rating-scales/).

**Visit statistics (easy, but the one thing fetched at build time).** [GoatCounter](https://www.goatcounter.com/)'s aggregate API — 30-day pageviews, daily trend, top pages. CI fetches it once per build using a read-only token from repository secrets; no cookies, no personal data. The per-post view counts at the bottom of each article come from the same file (GoatCounter, 2026).

## 3 When it is fetched

The site is static (Hugo, 2026), and it does **not** scrape at build time — with one exception, visit statistics, which we will come to. Scraping during a deploy would make every build slow and let someone else's outage break it. Instead, data lands on this machine first and is committed:

```
local scheduled task ──scrape──► data/*.json ──commit only if changed──► GitHub ──push──► deploy
```

One sync task remains: `ActivitySync` runs every two hours and fetches Douban watch history, old-entry edits, Douyin and the activity feed (Douban pagination keeps its four-hour throttle). The former daily fallback, `DoubanSync`, ran the same script and was merged into it on 2026-11-30. Separately, `MediaReleasesMonitor` refreshes the media charts once a day. Both commit only when the content actually changed.

The one exception is visit statistics: its token lives in GitHub Secrets and CI fetches the numbers at build time (GitHub, 2026). If that fetch fails, the previous `data/analytics.json` is kept and the build proceeds.

## 4 The feedback loop

The first version produced a strange artefact: the activity timeline started listing "pushed to `yanghaod2278827.github.io`", and the entries kept multiplying.

The cause is obvious in hindsight: every sync run that commits `data/activity.json` is a push; the GitHub activity feed treats that push as new activity; the next run sees "new data" and commits again — **once every two hours, forever**.

The fix is to exclude this site's own repository from the GitHub source. Self-observing systems invite this kind of loop; it rarely shows up while you are writing the code, only after it runs.

## 5 When a fetch fails

Every script keeps the previous JSON, prints a warning and exits successfully. The build carries on and the numbers simply stay one round stale — much better than failing a deploy over a scrape that was only a convenience, since the real data pipeline here runs locally, not in CI.

Cookies expire; Douban then returns a login page and the log says `no items scraped`. Grab a fresh cookie from the browser, drop it in a local file, and nothing else changes.

## 6 The search index is built too

Search has no backend: the build emits an extra `index.json` (title, summary, first 800 characters of text) and `/search/` filters it in the browser. For a few dozen posts that index is a few dozen kilobytes — not worth running Elasticsearch.

---

The design in one line: **scraping is offline, commits only happen on change, and the build stays purely static.** Any one of the three can fail without dragging the other two down.

## 7 Limits and open questions

1. **One machine plus a local RSSHub.** Activity sources depend on local Docker and port 12000; moving machines or going to the cloud means rebuilding that.
2. **Freshness depends on the task actually running.** A page that looks normal is not proof of updates; the evidence is log timestamps and artefact mtimes. An expired cookie stops updates silently.
3. **Analytics is the only build-time fetch.** It depends on GitHub Secrets and GoatCounter availability; on failure the old JSON is kept, so the data lags one build.
4. **The self-feedback exclusion is a repository-level rule.** Any source that would generate new activity from this site's own commits must stay excluded, or the loop returns.
5. **The search index holds only the first 800 characters.** The second half of long posts is unsearchable, and fuse.js behaviour at hundreds of posts is untested.

## References

- GitHub. (2026). *GitHub Actions documentation*. https://docs.github.com/en/actions
- GoatCounter. (2026). *API documentation*. https://www.goatcounter.com/help/api
- Hugo. (2026). *Deploy to GitHub Pages*. https://gohugo.io/host-and-deploy/deploy-to-github-pages/
- Microsoft. (2026). *Playwright for Python*. https://playwright.dev/python/
- RSSHub. (2026). *RSSHub documentation*. https://docs.rsshub.app/
