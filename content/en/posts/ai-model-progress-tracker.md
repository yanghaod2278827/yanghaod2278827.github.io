---
title: "Reading AI model progress: seven labs on one capability scale, 2025–2026 (continuously updated)"
slug: ai-model-progress-tracker
date: 2026-12-15T15:45:00+08:00
lastmod: 2026-12-27T15:45:13.703804
tags: ["Data Verification", "Tools"]
categories: ["Tools"]
cover:
  image: /images/covers/en/ai-model-progress-tracker.png
  hidden: true
  alt: ""
  caption: ""
summary: AI model releases in 2026 are fast, noisy and heavily nicknamed. This post tracks OpenAI, Anthropic, Google, DeepSeek, MiniMax, Kimi and Z.ai on one scale — the Artificial Analysis Progress Index v1. As of 2026-12-27 the snapshot holds 156 indexed models and 72 frontier updates; the post gives the latest frontier, each lab's version trajectory, four reading rules, and the procedure that keeps the analysis updated.
---

> **Abstract**: Version memes capture the mood of the 2026 AI race but cannot answer who led when, or by how much. This post compares seven labs on one scale, the Artificial Analysis Progress Index v1, reconstructing each lab's frontier as the best model released on or before each date from January 2025 to December 2026. As of 2026-12-27 the frontier reads OpenAI 368.9, Anthropic 366.8, Google 358.9, MiniMax 337.9, Kimi 336.8, DeepSeek 332.9 and Z.ai 328.8. Across 2026 the seven labs refreshed their frontiers 45 times; Google moved fastest (28-day median interval) and Kimi slowest (68 days). The post also explains why the two Artificial Analysis indices cannot be mixed, how to read the open-weight gap in time rather than points, and how the article is maintained.
>
> **Keywords**: AI model progress; Artificial Analysis; unified scale; version trajectories; continuously updated

## 1 Introduction

The release cadence of 2026 resists the tidy label of "one generation every six months." OpenAI's GPT-6 line reached 6.3 within a year, alternating between names such as Astra, Sol, Terra and Luna. Anthropic set a Fable tier above Opus. Google shipped four Gemini 4 models under the element names Argon, Carbon, Hydrogen and Neon. DeepSeek, MiniMax, Kimi and Z.ai pressed ahead with V4.1, M4, K3.1 Pro and GLM-5.4. Faster releases have made public commentary more polarised: a single meme of model-version faces can travel widely, yet faces are not measurements.

This post asks a narrower question: **placed on one scale, how far did each of the seven labs advance between 2025 and 2026, who leads, and how should a reader interpret the numbers?** The data come from the Artificial Analysis Progress Index v1, fetched on 2026-12-27; it is an IRT-calibrated scale covering language models since 2022 and is designed to stay consistent over time (Artificial Analysis, 2026a). Across the seven labs, 156 models were indexed between 2025-01-01 and 2026-12-27, producing 72 updates to the within-lab frontier.

This is a living post rather than a one-off snapshot: the data, the two figures and Table 2 can all be regenerated from a fresh snapshot, and Section 9 documents the update procedure and the update log.

## 2 Four questions first

A two-year survey of seven labs can easily degenerate into a release log. It helps to separate four questions:

**Table 1　Four questions this post answers**

| Question | Test | Conclusion |
|:--|:--|:--|
| Q1: Which metric permits a fair comparison? | One scale, one convention, explicit snapshot date | Progress Index v1; never mixed with v5 (§3) |
| Q2: Where does each lab stand, and how far did it move? | Best model available at each date | Top three 358.9–368.9; others 328.8–337.9 (§4) |
| Q3: How should cadence and reputation be read? | Frontier intervals, scores against reception | Score ≠ experience; open weights about 3 months behind (§5–§6) |
| Q4: How is the post kept current, and what are its limits? | Reproducible snapshot, logged updates, stated scope | See §7–§9 |

## 3 Definitions: why the Progress Index v1

**3.1 Definition of the metric.** The Artificial Analysis Progress Index v1 places language models released since 2022 on a single capability scale, estimating item difficulty and model capability through item response theory so that scores remain comparable across years (Artificial Analysis, 2026a). By the publisher's own convention, a lab's curve shows the highest-scoring model available at each point in time, taking each model's best-scoring effort setting. This post applies the same rule: only models whose `creatorSlug` is one of openai, anthropic, google, deepseek, minimax, kimi or zai are retained, ordered by release date into a step function; a lab's score after a given date is the maximum `progressIndex` among all its models released on or before that date.

**3.2 Why the Intelligence Index v5 is not mixed in.** Artificial Analysis also publishes the Intelligence Index, the composite more often quoted in the press. Version 5 was released on 2026-10-27 and combines nine evaluations into four equally weighted categories; scores from different major versions are not comparable (Artificial Analysis, 2026b; Zhou, 2026). The two rulers also disagree on the same week. In the v5 ranking read on 2026-12-09, Claude Fable 5.2 (max) led with 65.0, followed by GPT-6.2 Astra at 62.0 and Gemini 4 Neon at 62.0 (Zhou, 2026). In the v1 snapshot of 2026-12-15, GPT-6.3 Astra stands at 368.5, ahead of Claude Fable 5.2 at 366.3. Part of the gap is timing: GPT-6.3 Astra was released on 12-11, after the 12-09 v5 snapshot. Comparing numbers across the two indices, or pooling snapshots from different dates into one table, therefore manufactures differences that are artefacts of the method.

**3.3 Data and conventions.** The snapshot comes from the model table embedded in the Progress Index page, which lists 533 model records with a `progressIndex`; 156 belong to the seven labs and fall after 2025-01-01, with earlier records used only to fix each lab's starting baseline. Release dates follow the `releaseDate` field recorded by Artificial Analysis. Where a model has several effort entries, the highest score is kept; suffixes such as `(max)`, `(xhigh)` and `(high)` record the setting used in the independent run. In the previous edition (2026-12-15) DeepSeek V4.1-Flash-1214, released on 2026-12-14, had not yet been indexed by Artificial Analysis; this snapshot includes it at 332.9, moving the DeepSeek frontier to the lower edge of the second tier.

## 4 The 2025–2026 landscape

Figure 1 presents the frontier as of 2026-12-27. OpenAI, Anthropic and Google occupy the first tier within 10.0 points of one another; MiniMax, Kimi, DeepSeek and Z.ai form a second tier spanning 9.1 points.

<figure>
<img src="/images/posts/ai-model-progress-tracker/en/fig1-latest-frontier.png" alt="Bar chart of the latest AA Progress Index v1 frontier score for seven labs as of 2026-12-27">
<figcaption>Figure 1　Latest frontier-model score per lab (AA Progress Index v1, as of 2026-12-27)
<p>Definition: the highest indexed `progressIndex` per lab; values are third-party measurements rather than vendor claims.</p>
</figcaption>
<!-- fig-values: 368.9,366.8,358.9,337.9,336.8,332.9,328.8 -->
</figure>

**How to read Figure 1.** Bar height is frontier score: OpenAI (368.9), Anthropic (366.8) and Google (358.9) sit close together; a step of 21.0 points separates third from fourth, after which four labs occupy the 328.8–337.9 band. Because the bars start at zero, visual differences are compressed; Table 2 carries exact values.

<!-- AUTO-TABLE-START -->
**Table 2　Latest frontier model per lab as of 2026-12-27**

| Lab | Frontier model | Score | Released |
|:--|:--|--:|:--|
| OpenAI | GPT-6.3 Astra (max) | 368.9 | 2026-12-11 |
| Anthropic | Claude Opus 5.6 (max) | 366.8 | 2026-12-21 |
| Google | Gemini 4 Neon (xhigh) | 358.9 | 2026-11-18 |
| MiniMax | MiniMax-M4 (max) | 337.9 | 2026-12-03 |
| Kimi | Kimi K3.1 Pro (max) | 336.8 | 2026-10-23 |
| DeepSeek | DeepSeek V4.1 Flash 1214 (max) | 332.9 | 2026-12-14 |
| Z.ai | GLM-5.4 (max) | 328.8 | 2026-12-02 |
<!-- AUTO-TABLE-END -->

Unfolded over time, the same data become Figure 2: the upper panel plots the seven step-wise frontiers; the lower panel splits each lab into a version strip, where faint dots mark every indexed model, bold dots and step lines mark new within-lab records, and labels appear only at the frontier events.

<figure>
<img src="/images/posts/ai-model-progress-tracker/en/fig2-frontier-versions.png" alt="Seven step-wise frontier curves and per-lab version trajectories for 2025–2026">
<figcaption>Figure 2　Frontier curves and 2025–2026 version trajectories for seven labs (AA Progress Index v1)
<p>Upper: step lines are each lab's best available score by date; right-hand labels show the final values of 2026-12-27. Lower: one strip per lab, faint dots for every indexed model (best effort setting), bold dots for new frontier models, and the current top score at the end of each label. Data retrieved from artificialanalysis.ai on 2026-12-27.</p>
</figcaption>
</figure>

**How to read Figure 2.** Three features stand out. First, the step density of the three US labs increased markedly during September–December 2026, with Anthropic and OpenAI trading the lead above 350. Second, Google produced the steepest single jump in the sample in March 2025 (+54.9 points), then moved sideways for much of the second half of 2025 until Gemini 4 Argon arrived in September 2026. Third, the four Chinese labs generally climbed in flatter steps, yet MiniMax and Kimi reached 336–338 in October–December, the two highest-placed labs in the second tier.

Set against each lab's starting point, the net movement over the period is summarised in Table 3. One caveat applies: MiniMax, Kimi and Z.ai entered the Artificial Analysis index later than January 2025, so their "start" is their first indexed model rather than a value at the start of the year.

**Table 3　Frontier move from start to December 2026**

| Lab | Starting point (score) | Frontier in 2026-12 (score) | Net change |
|:--|:--|:--|--:|
| OpenAI | o1 227.9 (2024-12-05) | GPT-6.3 Astra 368.9 | +141.0 |
| Anthropic | Claude 3.5 Sonnet 170.3 (2024-10-22) | Claude Opus 5.6 366.8 | +196.5 |
| Google | Gemini 2.0 Flash 175.7 (2024-12-11) | Gemini 4 Neon 358.9 | +183.2 |
| DeepSeek | DeepSeek V3 178.0 (2024-12-26) | DeepSeek V4.1 Flash 1214 332.9 | +154.9 |
| MiniMax | MiniMax M1 80k 218.8 (2025-06-17) | MiniMax-M4 337.9 | +119.1 |
| Kimi | Kimi K2 212.0 (2025-07-11) | Kimi K3.1 Pro 336.8 | +124.8 |
| Z.ai | GLM-4.5 227.7 (2025-07-28) | GLM-5.4 328.8 | +101.1 |

## 5 Version trajectories by lab

**5.1 OpenAI (GPT).** OpenAI started 2025 from o1 (227.9). On 16 April, o3 lifted the frontier to 257.8 (+29.9), followed by GPT-5 (271.1), GPT-5.1 (274.9) and GPT-5.2 (294.4). The 2026 cadence accelerated: GPT-5.3 Codex (300.7, 02-05), GPT-5.4 (309.1, 03-05), GPT-5.5 (320.0, 04-23), GPT-5.6 Sol (331.7, 07-09), GPT-6 Astra (351.4, 09-03), GPT-6.2 Astra (362.5, 11-17) and GPT-6.3 Astra (368.9, 12-11). That amounts to seven frontier updates in 2026, with a median interval of 52 days. The instructive case is GPT-6.2: it still set a new within-lab record, yet early users complained that scores rose while day-to-day performance felt worse (NetEase Smart, 2026); the 6.3 release a month later was described as a substantial step up (OpenAI, 2026).

**5.2 Anthropic (Claude).** Claude 3.7 Sonnet moved the frontier from 170.3 to 206.8 on 2025-02-24 (+36.5), Anthropic's largest single jump in the window; Opus 4.5 (283.5, 11-24) closed the year above 280. In 2026 the Opus and Fable lines alternated: Opus 4.6 (295.0), 4.7 (311.3), 4.8 (317.3), Fable 5 (330.1, 06-09), Opus 5 (334.7, 07-24), Fable 5.1 (343.0, 09-01), Opus 5.5 (353.9, 09-22), Fable 5.2 (366.4, 11-09) and Opus 5.6 (366.8, 12-21). With nine updates and a 42-day median interval, Anthropic moved behind Google and DeepSeek among the seven. Controversy was not absent: after Opus 5.5 appeared in September, developers questioned a change in reasoning summaries and reported signs of weaker reasoning (Digital Today, 2026), yet Fable 5.2 in November lifted the frontier by a further 12.5 points (Anthropic, 2026), and Opus 5.6 added 0.4 points on 21 December.

**5.3 Google (Gemini).** Gemini 2.5 Pro (Mar) jumped from 190.8 to 245.7 on 2025-03-25, a +54.9 move that is the largest single step in the seven-lab sample; Gemini 3 Pro Preview (289.9, 11-18) then carried the line to 290. The 2026 pattern combined rapid Flash iterations with the Gemini 4 launch: 3.1 Pro (298.9), 3.5 Flash (304.4), 3.6 Flash (304.5), 3.7 Flash (316.7), 3.8 Flash (321.4), 4 Argon (344.8, 09-30), 4 Carbon (353.4, 10-28) and 4 Neon (358.9, 11-18). Eight updates and a 28-day median interval make Google the fastest mover of the seven. Element names did not always signal progress: 4 Hydrogen (346.7, 11-12) scored below Carbon from a month earlier, consistent with community reports of a speed-for-intelligence trade-off (Tencent Cloud Developer Community, 2026).

**5.4 DeepSeek.** After DeepSeek V3 (178.0) on 2024-12-26, R1 opened 2025 with a +31.0 jump to 209.0 on 2025-01-20. OpenAI's o1 stood at 227.9 at the same time, so R1 did not take the top spot; its "coronation" was a public-attention event rather than a first place on the scale. The rest of 2025 brought R1 0528 (230.9), V3.1 (233.7), V3.1 Terminus (247.6) and V3.2 (264.2, 12-01). In 2026 DeepSeek recorded six frontier updates: V4 Pro (291.5, 04-24), V4 Flash 0731 (307.7, 07-31), V4 Pro 0813 (309.0, 08-13), V4.1 Flash (318.1, 09-10), V4.1 Flash 1017 (321.1, 10-17) and V4.1 Flash 1214 (332.9, 12-14), with a 37-day median interval. DeepSeek's profile is not stagnation but a slower release cadence and smaller individual steps than the top three.

**5.5 MiniMax.** MiniMax entered with M1 80k (218.8) on 2025-06-17, and M2 (248.0) closed much of the gap with a +29.2 step on 10-26. In 2026 the sequence ran M2.5 (265.4), M2.7 (271.4), M3 (292.1, 06-01), M3.1 Flash (316.6, 10-19) and M4 (337.9, 12-03): five updates, 60-day median interval. M3 was described as a setback in the press, whereas M4, released on 3 December, was credited with a rebound in both reputation and share price (Economic Observer, 2026).

**5.6 Kimi (Moonshot).** Kimi began with K2 (212.0) on 2025-07-11, and K2 Thinking (264.1, 11-06) made a +43.1 leap. In 2026 the line moved through K2.5 (269.7), K2.6 (283.8), K2.7 Code (286.5), K3 (319.7, 07-16) and K3.1 Pro (336.8, 10-23). Five updates over a 68-day median interval make Kimi the slowest cadence of the seven; the steps themselves were large (+33.2 for K3, +17.1 for K3.1 Pro), a pattern of long waits followed by high jumps.

**5.7 Z.ai (GLM).** From GLM-4.5 (227.7) on 2025-07-28, the line advanced through GLM-4.6 (242.6), GLM-4.7 (267.0, 12-22), GLM-5 (280.0, 02-11), GLM-5.1 (284.7), GLM-5.2 (300.6, 06-16), GLM-5.3 (319.9, 08-18) and GLM-5.4 (328.8, 12-02): five updates, 66-day median interval. On the other yardstick, the Intelligence Index v5, GLM-5.4 (max) scores 42, below the 47 recorded for both MiniMax-M4 and Kimi K3.1 Pro (Zhou, 2026). The relative ordering is broadly the same across the two scales, but the numbers cannot be substituted for each other.

## 6 Comparison: four defensible observations

**6.1 The cadence is accelerating, but the paths differ.** In 2026 the seven labs refreshed their frontiers 45 times and added 78 indexed models (156 models and 72 frontier events since January 2025). Median intervals between frontier updates were: Google 28 days, DeepSeek 37, Anthropic 42, OpenAI 52, MiniMax 60, Z.ai 66 and Kimi 68. The fast end reflects parallel tiers and small iterations (Google's Flash line, OpenAI's Codex and Instant variants); the slow end behaves more like waiting for a major release (Kimi K3, GLM-5.4). Release-news frequency and frontier-score velocity are therefore not the same quantity.

**6.2 The open-weight gap reads more clearly in time than in points.** On 2026-12-27 the highest open-weight scores belonged to MiniMax-M4 (337.9) and Kimi K3.1 Pro (336.8), some 31–32 points (about 8.4–8.7%) below GPT-6.3 Astra (368.9). Raschka (2026) converted the same Progress Index v1 into a time measure: Kimi K3.1 Pro's 337 matched a level Claude Fable 5.1 had reached 93 days earlier, implying that the open-weight frontier trails by roughly three months (about six months for US open-weight models). On the Intelligence Index v5, the top ten of 2026-12-08 were held entirely by Anthropic, OpenAI and Google; MiniMax-M4 and Kimi K3.1 Pro shared 47 points at ranks 12 and 13, 18 points below the closed-source leader at 65 (OFweek, 2026; Zhou, 2026). Both readings point in the same direction: a gap of months to half a year, not of one night.

**6.3 Scores and user experience diverge, so a single label deserves caution.** Four cases appear in this year's data. GPT-6.2 Astra pushed the v1 frontier to 362.5 while users complained about the feel (NetEase Smart, 2026); Claude Opus 5.5 reached 353.9 in September and then drew questions about reasoning (Digital Today, 2026); Gemini 4 Hydrogen scored 346.7, below Carbon's 353.4, an explicit speed-for-capability trade-off (Tencent Cloud Developer Community, 2026); and MiniMax M3 was called a setback until M4 lifted 292.1 to 337.9 (Economic Observer, 2026). None of this invalidates a composite index; it shows that the index measures average ability on a fixed set of tasks and does not capture cost, latency, stability or task-specific preference. For practitioners, version differences also percolate into tooling: the built-in classifier in Claude Code, for instance, sends requests to the currently configured model and blocks actions when that model times out — a behaviour documented in [Why the local classifier matters](/en/posts/2026/12/local-classifier-necessity/).

**6.4 Naming inflation has become a reading cost of its own.** Names in the 2026 index mix product lines (Opus/Sonnet/Haiku, Fable, Sol/Terra/Luna, Pro/Flash/Codex/Instant), elements (Gemini 4's Argon, Carbon, Hydrogen, Neon), date suffixes (DeepSeek V4.1 Flash 1017 / 1214) and decimal inflation (GPT-5.3 → 5.4 → 5.5 → 5.6; Claude 4.6 → 4.7 → 4.8). Names neither order the models nor guarantee that a larger number is stronger — Fable 5.2 and Opus 5.5 belong to different tracks. The only reliable anchors are **a score on one scale, a release date and the effort tier**.

## 7 Criteria: four rules for reading capability leaderboards

1. **Read the index version and the snapshot date before the rank.** Scores are not comparable across major versions of the Artificial Analysis indices, and even within one version the date matters: the v5 ranking of 12-09 could not see GPT-6.3 Astra, released on 12-11 (Zhou, 2026).
2. **Use each lab's best score for the frontier; switch to the target tier for value.** Labs ship Pro/Flash, max/high and Codex/Instant variants; mixing tiers across labs reverses conclusions (Artificial Analysis, 2026a).
3. **Read trends from scores and experience from tasks.** A new record does not improve every workload, and a much-criticised release does not necessarily lower its score (§6.3).
4. **Express the open-weight gap in days, not across indices.** "Three months behind" (Raschka, 2026) and "18 points apart on v5" (Zhou, 2026) use different rulers; state which one is meant.

## 8 Scope and open questions

Four limits bound the conclusions. First, a **single-metric limit**: the Progress Index v1 is a composite and excludes price, latency, context length, safety alignment and generative multimodality; it does not represent any particular reader's workload. Second, **indexing lag and omissions**: the snapshot was fetched on 2026-12-27 and indexes models released through 2026-12-21; DeepSeek V4.1-Flash-1214 (12-14), missing from the previous edition, is now included at 332.9; release dates follow Artificial Analysis records and may differ by a day or two from vendor announcements. Third, **sample scope**: only seven labs are followed; Qwen, xAI, Meta and Mistral are also moving quickly and would add variables. Fourth, **open questions**: whether the roughly three-month open-weight gap keeps narrowing or stabilises, and whether the composite index still represents usefulness once agentic and multimodal capabilities carry more weight. The next update will watch whether Anthropic's Opus 5.6 (366.8) closes the 2.1-point gap to GPT-6.3 Astra (368.9), the v5 score of GPT-6.3, and whether any model overtakes GPT-6.3 Astra.

## 9 How this post stays updated

This post is continuously updated from its first publication on 2026-12-15. Each update follows the same procedure so that numbers remain traceable and figures reproducible:

1. Refresh the snapshot in the `AI模型进展追踪` tracker project (`data/raw/YYYYMMDD-aa_progress_index.json`);
2. Run `scripts/sync_blog_post.py` to recompute the seven-lab frontier and Table 2, and to redraw both figures in Chinese and English from the latest snapshot;
3. Run `blog_fig_origin.py` to regenerate the `.opju` source and web PNG for Figure 1;
4. Build the site locally, pass the publication gates, then push after review; append a row to Table 4 and update `lastmod` in the front matter.

**Table 4　Update log**

| Date | Change |
|:--|:--|
| 2026-12-15 | First publication: Progress Index v1 snapshot (indexed through 2026-12-11); seven-lab frontier, 151 models, 70 frontier updates; Figures 1–2 |
| 2026-12-27 | Snapshot refresh (indexed through 2026-12-21; 533 records, 156 models and 72 frontier updates across the seven labs): Anthropic's frontier becomes Claude Opus 5.6 (366.8, 12-21), DeepSeek's becomes V4.1 Flash 1214 (332.9), and six scores are recomputed; Table 2, Figures 1–2, abstract and narrative updated |

Readers can judge freshness from two fields: the retrieval date printed under Figures 1 and 2, and the last row of Table 4. If the snapshot is more than two weeks old, treat the post as a historical record or prompt the author for an update.

## References

- Anthropic. (2026). *Introducing Claude Opus 5*. https://www.anthropic.com/news/claude-opus-5
- Artificial Analysis. (2026a). *Artificial Analysis Progress Index v1* [Data set]. https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index
- Artificial Analysis. (2026b). *Announcing Artificial Analysis Intelligence Index v5*. https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5
- Digital Today. (2026). *Claude Opus 5.5 陷“推理能力下降”争议：开发者称思考摘要展示方式突变* [Claude Opus 5.5 faces a “reasoning decline” controversy]. https://www.digitaltoday.co.kr/cn/view/124100/claude-opus-55-suspected-drop-in-reasoning-performance
- Economic Observer [经济观察报]. (2026). *MiniMax 大反弹背后* [Behind MiniMax's big rebound]. QQ News. https://news.qq.com/rain/a/20261213A07J9J00
- Google. (2026). *Gemini model versions and lifecycle*. Google Cloud Documentation. https://docs.cloud.google.com/gemini/platform/models/model-versions
- NetEase Smart [网易智能]. (2026). *GPT-6.2 来了：跑分涨了，老用户却大呼失望* [GPT-6.2 arrives: benchmark scores rise while veteran users complain]. NetEase News. https://m.163.com/news/article/LC1A8L3S00097U7T.html
- OFweek [维科网]. (2026). *中国模型全部跌出前 10，中美的 AI 差距又拉大了？* [All Chinese models drop out of the top 10: has the AI gap widened again?]. https://iot.m.ofweek.com/2026-12/ART-132200-8420-30715834.html
- OpenAI. (2026). *Model release notes*. OpenAI Help Center. https://help.openai.com/en/articles/9624314-model-release-notes
- Raschka, S. (2026). *How far behind are open-weight models?* Sebastian Raschka's Blog, December 2. https://sebastianraschka.com/blog/2026/how-far-behind-are-open-weight-models.html
- Tencent Cloud Developer Community [腾讯云开发者社区]. (2026). *用完 Carbon 再切 Hydrogen：谷歌这次总算回归正常了* [After Carbon, switching to Hydrogen: Google finally returns to normal]. Tencent Cloud. https://cloud.tencent.cn/developer/article/2782955
- Z.ai. (2026). *New released*. https://docs.z.ai/release-notes/new-released
- Zhou, B. (2026). *Artificial Analysis Intelligence Index v5 scores*. Benchmark Almanac. https://www.benchmarkalmanac.com/benchmarks/artificial-analysis-intelligence-index/
