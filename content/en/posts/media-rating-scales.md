---
title: "Douban 10, IMDb 10, Letterboxd 5: putting three rating scales in one table"
slug: media-rating-scales
date: 2026-12-10T10:45:00+08:00
lastmod: 2026-12-18
tags: ["Site Building", "Data Verification"]
categories: ["Site Building"]
cover:
  image: /images/covers/en/media-rating-scales.png
  hidden: true
  alt: ""
  caption: ""
summary: The charts page shows Douban, IMDb and Letterboxd scores side by side, but the scales, audiences and missing-value cases all differ. The right move is not to multiply the 5-point scale by two, but to join on TMDB id, show each scale as-is, and leave missing values blank.
---

> **Abstract**: The media charts page shows Douban, IMDb and Letterboxd ratings in one table. The three scales differ (10, 10 and 5 points), their audiences differ, and so do their missing-value cases. This article records the pipeline's rules: join the same work by TMDB id rather than title; fetch Letterboxd through `/tmdb/<id>/` JSON-LD and read `aggregateRating`; display each scale as-is with the source named in the column, never multiply a 5-point score by two; and leave a missing rating blank instead of writing 0. The conclusion: merge the same object, never merge different scales.
>
> **Keywords**: media charts; rating scales; TMDB; Letterboxd; data verification

## 1 Introduction

On the [charts page](/en/charts/), one film can show three numbers side by side: Douban 8.2, IMDb 7.9, Letterboxd 4.1. The first two are out of 10; the last is out of 5. Without labels, a reader either treats 4.1 as "low" or averages all three into a number that means nothing.

The problem is not the numbers. It is treating different scales as one ruler.

## 2 Four questions first

**Table 1　Four questions this post answers**

| # | Question | Test | Section |
|:--|:--|:--|:--|
| Q1 | Are the three scales the same? | 10 / 10 / 5 points, different audiences | §3 |
| Q2 | How do I confirm it is the same work? | TMDB id, not the title | §4 |
| Q3 | What if a rating is missing? | Leave it blank, never write 0 | §5 |
| Q4 | How do I show them without misleading? | Display the original scale, do not convert | §6 |

## 3 Definitions: three rulers, three audiences

- **Douban rating**: 10-point scale, scored by Chinese-language users; field `douban` (also `cn_rate` when filled in for platform items).
- **IMDb rating**: 10-point scale, carried by JustWatch entries, leaning global English-speaking users.
- **Letterboxd rating**: **5-point scale**, a film-fan community; field `letterboxd`, with `letterboxd_count` for the number of ratings.

None of these is "objective quality"; each is a subjective average from a different crowd. Scale is only the first difference — **the same film should not be expected to score equally across the three.**

## 4 Joining: TMDB id, not title

Cross-source merging needs a confirmed identity. Titles are unreliable: regional translations differ, and many films share a title across years. Deduplicating by title produces duplicate entries or wrong merges.

The current flow:

1. Resolve a TMDB id from the entry's existing `tmdb_id` or `cn_url`.
2. If absent, search TMDB by title + year, accepting only a title match or a unique result.
3. For Letterboxd, request `https://letterboxd.com/tmdb/<id>/` (302 to `/film/<slug>/`) and parse `aggregateRating.ratingValue / ratingCount` from the JSON-LD.

Two cache layers: ratings for 7 days, TMDB ids for 30 days. Daily runs do not hammer Letterboxd, and one 404 does not erase an existing rating. The fetch chain and its failure policy are in [how this site is built: from Hugo to the data pipeline](/en/posts/2026/11/static-site-data-pipeline/); how edits to an old rating or review are detected is in [how the site notices an edit to a ten-year-old review](/en/posts/2026/12/douban-edit-detection/); this article only covers aligning and displaying what has already been fetched.

## 5 Missing values: blank, not zero

Three cases must be kept apart:

- **A series has no Letterboxd entry**: normal, not a fetch failure; leave blank.
- **A film has an entry but no rating**: keep the old value or blank, and **never write 0** — zero is treated as a real score by sorting and averages.
- **No Chinese title**: try Douban (7-day cache), then TMDB (90-day cache); if neither has it, keep the original title.

The JSON expresses missing as `null` or an absent field, and the template decides whether to render it, so "0 points" never appears on the page.

## 6 Display: no conversion, label the scale

The most common mistake is multiplying Letterboxd by two, pretending it is out of 10, then averaging it with Douban and IMDb. That invents precision and erases the audience difference.

The display rules:

1. **Show the original scale**: Letterboxd as `4.1/5`, never `8.2/10`.
2. **Name the source in the column**: separate `Douban`, `IMDb` and `Letterboxd` columns; no merged "rating" column.
3. **Do not sort across sources**: rank a Douban chart by Douban scores, but do not weight three scales into one leaderboard.
4. **Show the count**: a 4.1 from 200 ratings and one from 200,000 are not the same statement.

One sentence: **merge the same object, never merge different scales.**

## 7 Rule of thumb

**Align the object first (TMDB id), then align the scale (show as-is), and leave missing values blank (never 0).** Three ratings side by side are information; averaging them into one number is noise.

## 8 Limits and open questions

1. **Movies only.** Letterboxd has no series entries; a blank series column is by design, not a failure.
2. **Every score is sampled.** Douban leans Chinese-language users, Letterboxd leans film fans, IMDb leans global English users; they cannot be calibrated against each other.
3. **Caches go stale.** Ratings are cached for 7 days, so a new film's score and count may lag.
4. **Matching can still be wrong.** TMDB search needs a human check for same-title different-year cases; the script accepts only title matches or unique results, but edge cases are not guaranteed.
5. **Platform-chart scores are not comparable.** IMDb/TMDB scores on JustWatch entries are regional and language-specific, come from a different item pool, and there is no mainland-China region at all.

## References

- Douban. (2026). *Douban Movies*. https://movie.douban.com/
- JustWatch. (2026). *JustWatch*. https://www.justwatch.com/
- Letterboxd. (2026). *Letterboxd*. https://letterboxd.com/
- The Movie Database. (2026). *TMDB API documentation*. https://developer.themoviedb.org/docs
