---
title: How the site notices an edit to a ten-year-old Douban review
slug: douban-edit-detection
date: 2026-12-10T10:00:00+08:00
lastmod: 2026-12-18
tags: ["Web Scraping", "Data Verification"]
categories: ["Tools"]
cover:
  image: /images/covers/en/douban-edit-detection.png
  hidden: true
  alt: ""
  caption: ""
summary: "Douban exposes no edit history: changing a rating or review updates no timestamp and produces no broadcast. To show \"re-rated\", the site keeps a full snapshot, diffs every field, and rotates a cursor through the whole library."
---

> **Abstract**: Douban's watch-record API exposes only the date an item was marked, not when its rating or review was edited; edits produce no broadcast either, so a time-window fetch never sees old items change. This article describes a detector: fetch the full library through the app's rexxar endpoint at 50 items per page, store `rating`, `comment` and `create_time` as a snapshot, walk 8 pages per run and compare every field, and write changes to `douban_edits.json`. The library is 3,078 items (62 pages), so a full rotation takes about 1.5 days. Edits made before the baseline cannot be found by diffing; only content clues can recover them, and only "changed", never "when" or "what it was before".
>
> **Keywords**: Douban; snapshot diffing; incremental detection; cursor; data verification

## 1 Introduction

I [sync my Douban watch history](/en/posts/2026/11/static-site-data-pipeline/) to my personal site. One day the [activity page](/en/activity/) showed "re-rated: a film" — a film I had marked in 2018 and had not rewatched recently.

The problem: Douban exposes no edit history. Changing a rating or a review creates no new broadcast, and the API's time field does not move. The main list fetched by time covers only the latest 45 items, so a decade-old entry is never in the window.

So the site has to build its own edit detector.

## 2 Four questions first

**Table 1　Four questions this post answers**

| # | Question | Test | Section |
|:--|:--|:--|:--|
| Q1 | Does the API expose an edit time? | Field list has only the marked date | §3 |
| Q2 | Without a timestamp, how are edits found? | Full snapshot plus field-by-field diff | §4 |
| Q3 | How long until an edit is noticed? | 8 pages per run, roughly 62 pages total | §5 |
| Q4 | What about edits made before the baseline? | Content clues only, partial recovery | §6 |

## 3 Definitions: marked date is not edit date

Four terms first:

- **Marked date**: the API's `create_time` — when the item was marked as watched. Editing the rating does not change it.
- **Snapshot**: a local copy of the full library, keyed by item id, valued at `rating + comment + date`.
- **Baseline**: the first run in which an item enters the snapshot; before that there is nothing to compare against.
- **Cursor**: `next_start`, the position this run reached, so the next run can continue.

The endpoint is Douban's app rexxar API:

```
/rexxar/api/v2/user/<uid>/interests?type=movie&count=50&start=N
```

Fifty items per page, with `rating.star_count`, `comment` and `create_time`. The web list gives 15 per page and 124 pages for the same library, with worse fields.

**The key limit**: there is no `updated_at` and no edit event. Any time-based incremental fetch is blind to edits on old items.

## 4 Mechanism: rotate, then diff every field

The detector does three things:

1. **Fetch N pages from the cursor** (8 by default, about 400 items) and write id, rating and normalized review into the snapshot.
2. **Compare with the previous snapshot**: if `rating` or `comment` differs, emit an event with `old_rating`, `rating` and `comment_changed`.
3. **Write `douban_edits.json`**, which the activity page renders as "re-rated: title".

An item seen for the first time only enters the snapshot; it is not an edit. Otherwise the first run would report the entire library as changed. A run is capped at 30 events so one bad response cannot flood the feed.

Reviews are whitespace-normalized before comparison: the API returns zero-width characters and extra line breaks, and a raw `==` produces false positives.

## 5 Rotation speed: about 1.5 days

The library holds 3,078 items (measured 2026-12-10), about 62 pages at 50 per page. At 8 pages per run and Douban's four-hour throttle, a full pass takes roughly **1.5 days**.

Two consequences:

- **Edits are not detected in real time.** A review changed today can take up to a rotation and a half to appear.
- **Rate limiting ends a run early.** The script saves the cursor and exits normally; the next run resumes from the breakpoint.

The snapshot stays local (`个人网站维护/data/`) and never enters the repository. Only the detection result, `douban_edits.json`, is committed.

## 6 Edits before the baseline: content clues only

The detector cannot help with edits made before the snapshot existed: when it first sees an item, the old value is already gone.

The batch of eight films on 2026-11-21 was found this way: every item had been marked between 2015 and 2019, but its review mentioned "2026" — evidence that the text was written recently even though the entry was years old. Those clues were used to reconstruct the events by hand, with a `note` of "festival rewatch".

The cost: **the method confirms "changed", not "what the old rating was", and not "which day it changed".** The old rating is left blank, and the activity entry shows no before/after.

## 7 Rule of thumb

**When a system has no `updated_at`, edit detection means "full snapshot + full-field diff + cursor". Build the baseline first; only then talk about increments.** Edits before the baseline can only be inferred from content clues — never promise full traceability. How the three rating scales (Douban / IMDb / Letterboxd) are shown side by side is in [Douban 10, IMDb 10, Letterboxd 5](/en/posts/2026/12/media-rating-scales/).

## 8 Limits and open questions

1. **Movies only.** The endpoint is fixed to `type=movie`; books and music are not covered.
2. **Before the baseline, nothing is knowable.** Items edited before the snapshot exist can only be inferred from years, festival names and similar clues, and coverage is incomplete.
3. **Latency is measured in days.** A full rotation takes about 1.5 days; this is not a "detect immediately" system.
4. **It records "changed", not "when".** The API has no edit time; `detected` is when this machine noticed it, not when Douban recorded it.
5. **Rate limits and schema drift.** Douban can throttle the endpoint or rename fields. The script keeps the cursor and exits cleanly, but a renamed field causes silent misses, so page counts in the log need periodic checking.

## References

- Douban. (2026). *Douban Movies*. https://movie.douban.com/
