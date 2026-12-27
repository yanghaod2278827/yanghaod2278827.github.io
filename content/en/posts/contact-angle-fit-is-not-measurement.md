---
title: "Contact Angle Measurement: A Good Fit Is Not a Valid Measurement"
slug: contact-angle-fit-is-not-measurement
date: 2026-12-14T10:30:00+08:00
tags: ["Automation", "Data Verification"]
categories: ["Tools"]
cover:
  image: /images/covers/en/contact-angle-fit-is-not-measurement.png
  hidden: true
  alt: ""
  caption: ""
summary: Contact angle measurement is usually framed as a curve-fitting problem. Across 309 real videos and roughly 1.22 million frames, the harder question was whether a given frame constitutes a measurement at all. This article describes a five-stage pipeline, a two-level validity gate, and a validation split into absolute accuracy (synthetic phantoms) and reproducibility (A/B against commercial software).
---

> **Abstract**: Contact angle measurement is often treated as curve fitting: extract the drop profile, take the tangent at the contact point. In real videos, the harder problem is deciding whether a frame constitutes a measurement at all. This article describes a pipeline with five stages—preprocessing, segmented baseline detection, profile extraction, arclength-parameterized fitting, and graded extrapolation—and a two-level gate that checks scene validity before fit quality; the order matters. Synthetic phantoms bound absolute error at about 2.2°. An A/B comparison against commercial software agrees within ±3°, but only demonstrates reproducibility. Across 309 videos and roughly 1.22 million frames, a UI-overlay frame produced a fit residual of 0.091 px—better than a real drop—and was still rejected by the validity gate.
>
> **Keywords**: contact angle; sessile drop; profile fitting; quality gate; reproducibility; image measurement

## 1 Introduction

Textbook contact angle measurement is short: photograph a drop, extract its profile, and measure the angle between the tangent at the contact point and the baseline. Commercial software compresses this into a button, which makes the task look like a fitting problem.

After running a full video archive, I reached the opposite conclusion. **Fitting is the easy part; deciding whether a frame is a measurement is the hard part.** A settings window may be recording into the frame, the drop may still hang from the needle, the substrate may move mid-recording, the drop may never land, or the video may be out of focus. In every one of these cases the fitter returns a number—sometimes with a residual so small that it looks more trustworthy than a real measurement.

This article documents an end-to-end pipeline. It proposes no new fitting theory. Its contributions are three:

1. A five-stage decomposition that states what **wrong answer** each stage produces when it fails, not just that it fails.
2. A **two-level gate** that checks scene validity before fit quality, with concrete evidence for why the order cannot be reversed.
3. A validation split into two distinct questions—**absolute accuracy** answered by synthetic phantoms with known ground truth, and **reproducibility** answered by a black-box A/B against commercial software—without passing the second off as the first.

The archive contains 309 videos (639 MB, 812×610 at 20 fps): about 1.225 million raw frames (full re-run records, 2026-10) and 1.220 million frames inside the measurement segments (recounted from the result table on 2026-12-14). Every number below comes from this pipeline.

## 2 Related Work and Position

Contact angle methods can be sorted by how much of the profile they use.

**Axisymmetric drop shape analysis (ADSA)** starts from the Young–Laplace equation and inverts the full profile for surface tension and contact angle (Rotenberg et al., 1983; Hoorfar & Neumann, 2006). It is the most physically rigorous approach, but it requires a visible apex and axisymmetry.

**Polynomial local fitting** uses only the arc near the contact line, which is more robust when the profile is truncated or the apex is hidden (Atefi et al., 2013). The trade-off is that it fits geometry and makes no claim about the underlying physics.

**Active contours (snakes)** use a B-spline to couple the local contact point with the global contour, improving stability under noise and broken edges (Stalder et al., 2006).

**Commercial software** typically packages edge detection and polynomial fitting into a black box, with manual adjustment of baseline and ROI. It is convenient, but the intervention is not reproducible, and its output is not ground truth.

**Table 1　Assumptions and failure modes of contact angle methods**

| Method | Key assumption | Typical failure |
|:--|:--|:--|
| ADSA | Visible apex, axisymmetry | Unidentifiable when apex is hidden |
| Polynomial local fit | Local arc fits a polynomial | Wrong band includes the needle |
| Active contour | Continuous, constrainable profile | Sensitive to initialization |
| Commercial software | Manual baseline and ROI | Intervention not reproducible |
| This work | Angle depends only on contact neighborhood | See Section 5 |

This work uses polynomial local fitting as the main fitter, ADSA only as a cross-check on pure sessile frames, and commercial software only for the A/B comparison.

The difference from prior work is not the fitter. It is treating **frame validity as a first-class output**: decide the scene before fitting, and set absolute thresholds before screening.

## 3 The Pipeline: Five Stages and Their Wrong Answers

**Table 2　Five stages and how each fails**

| Stage | What it does | What it returns when it fails |
|:--|:--|:--|
| 1 Preprocessing | Auto-levels to a common dynamic range | Broken edges and missing profile segments under low contrast |
| 2 Baseline detection | Sliding-window gradient cloud + RANSAC + interval merging, with segmentation | One line for the whole clip; a meaningless value after the substrate moves |
| 3 Profile extraction | Canny, then leftmost/rightmost per row, sorted by distance to the contact line | Needle, frame border, or substrate bump treated as drop edge |
| 4 Fitting | Arclength parameterization x(s), y(s); low-order polynomial over a fixed 60 px arc | Tangent mixed with the needle's vertical edge; systematic angle offset |
| 5 Extrapolation | Root-finding for the contact point; fall back to a linear tangent | Polynomial already distorted when extrapolating far on a flat drop |

Stage 2 is a concrete example. The substrate can be physically moved during recording: in one measured case, its upper surface sat at y≈509 at frame 78 and y≈329 at frame 789, a shift of 180 px. A single line fitted to the whole clip gives y≈479, which is wrong for both halves. Segment detection recovers the "adjustment → stable measurement" structure, and only the stable segment is used.

Stage 3 deliberately uses only the arc near the contact line, because that is what the contact angle is defined by. The needle, frame border, and substrate edge are irrelevant to that angle and are excluded by construction rather than by a region of interest.

Stage 5 needs a fallback. When the quadratic root is missing or lands unreasonably far away, the fitter drops to first order (a straight tangent) and marks the frame as "low-order". The proportion is not negligible, so the mark must be **visible** rather than a silent success.

## 4 Three Design Decisions

### 4.1 No region of interest

The natural approach is to locate the drop first, then fit inside the box. I tried three automatic ROI strategies: dark connected components, dark row width, and temporal standard deviation. All failed for the same reasons:

- The dark drop and the dark substrate are connected, so connected components cannot separate them.
- A black border spans the entire top of the frame.
- The dispensing needle is pixel-connected to the drop.

The final design skips ROI entirely: run Canny on the full frame, take the leftmost and rightmost edge per row, and rebuild the profile. **The contact angle depends only on a few dozen pixels near the contact line**, and that definition already excludes the needle and the border more reliably than any ROI.

### 4.2 Arclength, not y(x)

Writing the profile as y(x) works below 90°. As the angle approaches or exceeds 90°, the tangent at the contact point becomes vertical or overhanging, and one x maps to several y values. In practice, y(x) swaps 60° and 120° outright. This is not a precision issue; it is a branch-selection issue.

With x(s) and y(s), the tangent is given by dx/ds and dy/ds, and vertical or overhanging contact points are unambiguous.

### 4.3 An absolute fitting band, not a fraction of the profile

This is the least intuitive decision. When the needle remains inserted, the extracted profile includes the needle, inflating the total arclength. A band defined as "45% of total arclength" then reaches the needle's vertical edge, and the tangent becomes a mixture of needle and drop. In one measured frame, the local tangent ranged from 9.5° to 18.4°, while the proportional-band engine reported 26.5°.

Switching to a fixed 60 px band brought the same frames back into agreement. The cost: the mean difference from commercial software moved from −0.92° to +1.92°, while the fit residual dropped from 0.312 px to 0.186 px. **I chose the smaller residual and the correct definition.** The contact angle is the tangent at the contact point; the earlier "agreement" with the software was an artifact of the needle contaminating the tangent.

## 5 Two-Level Quality Control

### 5.1 The order cannot be reversed

Commercial output includes left and right RMSE, so it is tempting to use RMSE as the quality metric. But a low residual does not imply a valid measurement. The border of a settings window is a straight rectangle, and it fits better than a real drop: one such frame produced a spurious 90.20° with a residual of **0.091 px**.

Quality control therefore has two levels, in a fixed order:

1. **Scene validity**: is there a drop? Is it on the substrate? Is a UI overlay recorded into the frame? Is the video out of focus?
2. **Fit quality**: is the profile complete? Does confidence pass the threshold? Is the residual anomalous?

Doing level 2 first admits the worst cases, because a better-fitting false target passes more easily.

### 5.2 Failure modes and detectors

**Table 3　Failure modes observed across the archive and their detectors**

| Failure mode | Detector | Videos hit |
|:--|:--|:--|
| UI overlay | 57–161 small components (normal 1–8) | 1 |
| Pendant / not landed | Gap of hundreds of px; width ≈ needle | 7 |
| Defocus | Median confidence 4.56 (archive 0.264) | 13 |
| Baseline offset | >3 px from the true substrate edge | 3 |
| Segment-head settling | Per-frame head validation | 244 |
| Baseline step mid-segment | No reliable detector; manual | 2 |
| Confidence scale anomaly | Whole-segment conf median high | 7–9 |

Segment-head trimming has a median of 14 frames (about 0.7 s).

<figure>
<img src="/images/posts/contact-angle-fit-is-not-measurement/en/fig1-failure-modes.png" alt="Failure modes observed across the archive and segments flagged">
<figcaption>Figure 1　Segments flagged by failure mode (309 videos)
<p>Confidence scale anomaly was 7–9 segments, plotted as 8; segment-head settling (244) is trimmed after per-frame validation, not a rejected bad segment. Detectors are in Table 3.</p>
</figcaption>
<!-- fig-values: 1,7,13,3,244,2,8 -->
</figure>

Baseline offset is a sensitive lever: **2 px is worth about 2.7°**. This is not a few bad frames; **every frame is offset**. Neither the fit residual nor the per-frame anomaly screen can catch it, so it needs a separate column in the aggregation layer.

### 5.3 Absolute thresholds, not percentiles

The confidence gate initially rejected the bottom 15% of each video. The problem: if the second half of a video is entirely bad, a percentile still removes only 15%, and the bad values enter the equilibrium-angle statistics. Four videos once reported equilibrium angles of 129°–172° this way; an absolute threshold of 1.5 sent all four to zero.

The absolute threshold is correct for 302 of 309 videos; the remaining 7 are the known scale anomaly. An adaptive threshold **must not** be used here: the 13 defocused videos have a median conf of 4.56 and would all pass.

## 6 Validation: Absolute Accuracy and Reproducibility Are Different Questions

### 6.1 Synthetic phantoms answer absolute accuracy

A synthetic phantom has known ground truth: draw a drop with a prescribed contact angle, then add noise and edge blur. Mean angular error on this phantom is **2.2°**. The same phantom also validates the ADSA inversion:

**Table 4　Validation on synthetic phantoms**

| Target | Ground truth | Result |
|:--|:--|:--|
| Young–Laplace integration at Bo=0 | Unit circle | Maximum deviation 1.9×10⁻¹⁰ |
| ADSA inversion, Bo=1.0 | θ=40° | Fitted Bo=0.926, θ=39.89° |
| ADSA inversion, Bo=3.0 | θ=40° | Fitted Bo=2.896, θ=39.78° |
| Full engine, including edge extraction | Known θ | Mean error 2.2° |

### 6.2 A/B against commercial software answers reproducibility

Feeding the same videos to commercial software gives its output CSVs. In six comparable pairs, five agree within ±3°; after removing one segmentation error, the mean difference is −0.92°. The custom fit residual is 0.312 px versus 0.523 px for the software; angular confidence is 0.07°–0.36° versus about 0.52°.

These numbers demonstrate **reproducibility**, not absolute accuracy. The reason is straightforward: both systems share the same lineage—Canny edges followed by polynomial fitting—and the commercial side includes manual baseline and ROI adjustments. Agreement between two systems from the same family does not show that either is closer to the truth.

This deserves repeating: **a black-box comparison can show that you can reproduce it, not that it is right.** Absolute accuracy requires a phantom with known truth, or an independent physical consistency check.

## 7 When ADSA Applies

ADSA is the most rigorous route, but it has three preconditions, and each must be checked on this apparatus.

**Apex visibility.** With the needle inserted, the drop apex is completely hidden and only about 90 px of arc above the contact line remains visible. The fitted Bo is then identically 0.0000. This is not an optimizer failure: Bo requires the full profile, and a single arc reduces the problem to a circle fit.

**Axisymmetry.** Advancing and receding angles can legitimately differ, so the left and right sides are not strictly symmetric. This violates the axisymmetric assumption independently of apex occlusion.

**Magnitude of Bo.** Calibrating pixels to millimeters with a 104 px needle width gives Bo≈0.12. At this magnitude, the Bo=0 circular approximation is not unreasonable, so a fitted Bo of zero on pure sessile frames is a plausible approximation rather than an obvious error.

The conclusion is conditional. **Pure sessile frames**—needle withdrawn, apex visible—can use ADSA; measured angles run parallel to the polynomial result, systematically higher by 1°–3°. **Needle-inserted frames** are not identifiable and stay on the polynomial fit. The experiment type must be classified per frame, and the detector cannot be "is the needle band dark?"—the specular highlight inside the drop sits directly under the needle and causes false positives. Use "does the row contain dark pixels" and mask the frame border.

## 8 Per-Frame Screening: From 0.076% Sampling to Targeted Review

The archive has about 1.225 million raw frames. The old QC preview sampled three frames per video—927 frames in total, a sampling rate of **0.076%**, or three frames per thousand. Every defect caught by manual review was hit inside that tiny window.

The replacement screens by machine first and sends only suspects to a human. Eight criteria—angle jump, residual jump, confidence, order degradation, contact-line width jump, and others—read the per-frame cache directly; the whole archive screens in about 2 seconds. Frames crossing the display gate are about **0.66%**, yielding 504 image candidates; **170 of 309** videos have at least one suspect frame, and the other 139 have none.

The first version produced 636 images, about 20% of which had no structural corroboration at all—only a 3°–5° angle deviation, often with Δθ pinned at the −3.0° floor. That is edge quantization noise, not a defect. The fix was a **structural corroboration gate**: a frame is shown only if the total score passes **and** at least one strong criterion fires (angle jump, residual jump, width jump) or |Δθ|≥10°.

Three lessons are methodological:

1. **Predict from linear interpolation between adjacent valid frames, not a neighborhood median.** Spreading and contact-line advance are fast and smooth; a median lags and produces mass false positives.
2. **Measure "whole-segment instability" by roughness (local median of the second-difference residual), not dispersion (MAD).** Dispersion is also inflated by fast smooth motion: it flagged 281 of 309 videos, which is no screen at all. Roughness reduced that to 105.
3. **Screen only frames that already passed the absolute gate.** Frames the gate removed do not need a second look; the target is the set that passed the gate but is still wrong.

One boundary must be stated plainly: **the output is a candidate set, not a verdict.** It cannot rewrite data automatically. It reduces human review from 1.22 million frames to a few hundred.

## 9 Engineering: Two 180× Differences

Two implementation details determined whether the pipeline could finish the archive at all.

**Sequential reads versus random seeks.** `cap.set(CAP_PROP_POS_FRAMES)` followed by `read` measured 36.6 ms per call, while sequential `grab()` took 0.2 ms—roughly 180× faster. Baseline detection samples 600–1400 frames per video, and routing all of them through the slow path cost 33–50 s per video; eight processes seeking randomly also made the disk thrash. Switching to sequential `grab()` with `retrieve()` only for needed frames cut each video to 10–20 s, and the full archive went from "21 videos in 13 minutes" to "309 videos in 59 minutes".

**Vectorizing the per-row Python loop.** Profile extraction started at about 100 ms per frame and dropped to 8.7 ms per frame after vectorization.

Two further rules concern verification tools: **a verification tool must reproduce the full computation chain it verifies.** The QC renderer has to use exactly the same preprocessing and measurement-segment start as the pipeline; otherwise it draws a different fit (one measured case: pipeline 9.16°, QC rerun on raw grayscale 54.6°). And after segment-head trimming, the per-frame CSV row index is no longer the absolute frame index; a renderer that indexes by row shifts every QC image and anomaly entry by 40 frames across 244 videos. Missing one step means verifying something else entirely.

Long-running batch jobs also need progress and heartbeat conventions; see [Don't just wait for the completion notice](/en/posts/2026/12/monitor-long-running-tasks/). This pipeline ran the full archive under those conventions before it was clear where checkpoints belonged.

## 10 Rules

Six rules generalize beyond this apparatus:

1. **Check validity before fit quality; the order cannot be reversed.** A better-fitting false target passes a quality gate more easily.
2. **A low residual only means the profile resembles some shape; it does not mean that shape is a drop.**
3. **A black-box comparison proves reproducibility; absolute accuracy needs a known-truth phantom or independent physical consistency.**
4. **The contact angle is the tangent at the contact point, so the fitting band is an absolute arclength, not a fraction of the profile.**
5. **Use absolute thresholds, not percentiles.** A percentile fails exactly when a whole segment goes bad.
6. **Screening produces a candidate set, not a verdict.** Automation shrinks what a human must inspect from millions to hundreds; it does not decide for them.

## 11 Limits and Open Problems

- **Single apparatus**: backlit imaging, dark substrate and dark drop, top-mounted needle, 812×610 at 20 fps. Transparent substrates, side views, or a tilting stage would require revalidating all three design decisions in Section 4.
- **Absolute accuracy rests on phantoms alone.** The phantom validates geometric inversion; it does not include real optical aberrations, refraction through the drop, or camera response. No independent physical calibration with a reference liquid of known surface energy has been done. This is the largest gap in the pipeline.
- **Seven to nine videos have a uniformly inflated confidence scale.** The mechanism is unknown. Flat drops and order degradation have been ruled out as sufficient explanations. The adaptive gate cannot be used as a workaround because it would admit the defocused videos.
- **Baseline steps within a segment have no reliable detector.** Two cases were verified manually; steps of ≤6 px get merged into one averaged line, offsetting each half by about half the step. They are handled case by case.
- **ADSA is used only as a cross-check on pure sessile frames**, not in production. Apex visibility and axisymmetry fail on most frames from this apparatus.
- **No same-protocol comparison with deep-learning segmentation.** Such methods might improve Stage 3, but they do not automatically solve the scene-validity problem in Section 5.

## References

- Atefi, E., Mann, J. A., & Tavana, H. (2013). A robust polynomial fitting approach for contact angle measurements. *Langmuir, 29*(19), 5677–5688. https://doi.org/10.1021/la4002972
- Canny, J. (1986). A computational approach to edge detection. *IEEE Transactions on Pattern Analysis and Machine Intelligence, 8*(6), 679–698.
- Eral, H. B., 't Mannetje, D. J. C. M., & Oh, J. M. (2013). Contact angle hysteresis: A review of fundamentals and applications. *Colloid and Polymer Science, 291*(2), 247–260.
- Fischler, M. A., & Bolles, R. C. (1981). Random sample consensus: A paradigm for model fitting with applications to image analysis and automated cartography. *Communications of the ACM, 24*(6), 381–395.
- Hoorfar, M., & Neumann, A. W. (2006). Recent progress in axisymmetric drop shape analysis (ADSA). *Advances in Colloid and Interface Science, 121*(1–3), 25–49.
- International Organization for Standardization. (2017). *ISO 19403-2:2017 Paints and varnishes — Wettability — Part 2: Determination of the surface free energy of solid surfaces by measuring the contact angle*. ISO.
- Kwok, D. Y., & Neumann, A. W. (1999). Contact angle measurement and contact angle interpretation. *Advances in Colloid and Interface Science, 81*(3), 167–249.
- Rotenberg, Y., Boruvka, L., & Neumann, A. W. (1983). Determination of surface tension and contact angle from the shapes of axisymmetric fluid interfaces. *Journal of Colloid and Interface Science, 93*(1), 169–183.
- Stalder, A. F., Kulik, G., Sage, D., Barbieri, L., & Hoffmann, P. (2006). A snake-based approach to accurate determination of both contact points and contact angles. *Colloids and Surfaces A: Physicochemical and Engineering Aspects, 286*(1–3), 92–103.
