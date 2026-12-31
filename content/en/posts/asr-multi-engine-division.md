---
title: "There is no best ASR engine: split speed, terms, and timestamps across four models"
slug: asr-multi-engine-division
date: 2026-12-11T10:30:00+08:00
lastmod: 2026-12-31
aliases: ["/notebook/asr-hotwords-skew-numbers/"]
tags: ["Media", "Data Verification"]
categories: ["Tools"]
cover:
  image: /images/covers/en/asr-multi-engine-division.png
  hidden: true
  alt: ""
  caption: ""
summary: "Choosing a speech recognition engine is usually framed as picking the most accurate one. In practice speed, domain terms, punctuation, and word-level timestamps are four different capabilities, and no single engine wins all four. This article turns 'allocate compute by the cost of being wrong' into a reproducible local workflow, and contrasts it with ROVER, AutoMode-ASR, and related work."
---

> **Abstract**: Choosing a speech recognition engine is usually framed as picking the most accurate one. But speed, domain terms, punctuation, and word-level timestamps are four different capabilities, and no single engine wins all four. On the same five-minute difficult recording, SenseVoiceSmall produced text in three seconds with zero correct domain terms; Paraformer-large took four seconds with the fewest term errors; Qwen3-ASR-1.7B took 96 seconds and got ten terms right; Qwen3-ForcedAligner produced 11,990 word-level timestamps for a 48-minute meeting. This article turns "allocate compute by the cost of being wrong" into a reproducible local workflow: drafts need speed, minutes need correct terms, decision-critical numbers need cross-engine agreement, and quotations need timestamps. Unlike ROVER's fusion or AutoMode-ASR's system selection, it keeps several outputs and uses each for its intended purpose.
>
> **Keywords**: speech recognition; multiple engines; model division; term correction; timestamps

## 1 Introduction

Hand a recording to a single ASR engine and the two common disappointments are symmetric. The one fast enough to feel real-time gets almost every domain term wrong. The one that gets the terms right runs an order of magnitude slower.

I think the question "which one" is the wrong question. Accuracy, speed, domain terms, and timestamps are four different capabilities. Ranking engines on one score forces you to collapse the others. What actually matters is what the output is for, and what happens when it is wrong. A wrong word in a draft costs one edit. A wrong price in meeting minutes distorts the whole discussion. A transcript without word-level timing forces you to re-listen to the entire segment.

Multiple engines are not new. ROVER fused the outputs of several recognisers into one transcript back in 1997 (Fiscus, 1997), and recent work selects an ASR system by quality and cost (Gündüz et al., 2024; Xue et al., 2025). Section 2 sets out how this article differs.

This article proposes no new model. It puts measurements from four local engines side by side (the FunASR toolchain, Gao et al., 2023; SenseVoice, An et al., 2024) and describes a division of labour by task stage rather than a leaderboard choice. All numbers are local measurements; no cloud service was compared under the same protocol.

## 2 Relation to prior work

Prior work falls into four groups, and each differs from the situation this article addresses.

**Multi-system fusion.** ROVER aligns and votes over word strings from several recognisers to produce one output with lower WER (Fiscus, 1997; Schwenk, 2000). The goal is one best transcript.

**Quality- and cost-aware system selection.** AutoMode-ASR trains classifiers to choose among systems, reporting a 16.2% relative WER reduction, 65% lower cost, and 75% faster inference (Gündüz et al., 2024); SIMA judges input difficulty and invokes a larger model only when needed, reporting 18.7% lower WER and roughly half the invocation cost (Xue et al., 2025). Both answer "who should handle this clip".

**LLM post-hoc correction.** A recognised result is reranked, corrected, or distilled; a survey covers the design space (Peyghan et al., 2025). It repairs one existing output.

**Forced-alignment timestamps.** VAD plus phoneme forced alignment yields word-level timing for long audio, as in WhisperX (Bain et al., 2023). It answers "where exactly".

**Table 1　How this article differs from representative work**

| Work | Unit of processing | Objective | Output |
|:--|:--|:--|:--|
| ROVER (Fiscus, 1997) | Several system outputs for the same audio | Lowest WER | Fused into one |
| AutoMode-ASR (Gündüz et al., 2024) | Each clip or segment | Quality and cost | One system's output |
| SIMA (Xue et al., 2025) | Each clip or segment | WER and invocation cost | One system's output |
| LLM refinement (Peyghan et al., 2025) | One recognition result | Text accuracy | One corrected output |
| WhisperX (Bain et al., 2023) | One audio file | Word-level timing accuracy | One timed output |
| This article | Stages within the same audio | Task risk (terms, numbers, quotability) | Several outputs, used by purpose |

The difference comes down to three things: the **cost function** is task risk rather than average WER; the **unit** is a stage rather than a clip; and the **output** is not fused but kept as several versions for different uses.

## 3 Four questions

**Table 2　What the division-of-labour method has to answer**

| # | Question | Criterion | Section |
|:--|:--|:--|:--|
| Q1 | Where do the four engines actually differ? | characters, stutter rate, correct/wrong terms, time | §4–§5 |
| Q2 | Which kind of error is least acceptable? | price the error by intended use | §6 |
| Q3 | How is the work chained in practice? | two pipelines and a cost calculation | §7–§8 |
| Q4 | When does the division break down? | limits and open questions | §12 |

## 4 Definitions

The comparison holds only under these definitions:

- **Correct and wrong terms are counted by occurrence, not by distinct term.** Do not subtract one from the other.
- **Stutter rate** is the number of adjacent repeats such as "the the the" per 100 characters.
- **All scores use raw engine output**, with no corrected transcript on the table. An early version scored SenseVoice against its own corrected output and concluded, wrongly, that it handled terms better; the raw output got zero terms right.
- The main table is one **five-minute far-field difficult recording**; a second run on a **24-minute report recording** tests whether the conclusion transfers.

## 5 Measurements

**Table 3　Four engines on the same five-minute recording (2026-10-08)**

| Engine | Characters | Stutter/100 | Correct terms | Wrong terms | Time for 5 min | Punctuation |
|:--|--:|--:|--:|--:|--:|:--|
| SenseVoiceSmall | 1611 | 1.74 | 0 | 13 | **3 s** | yes |
| Paraformer-large | 1661 | 2.65 | 6 | **4** | **4 s** | no (local) |
| Qwen3-ASR-1.7B | 1679 | 2.38 | **10** | 6 | 96 s | yes |
| Fun-ASR-Nano (retired) | 1668 | 2.1 | 1 | 7 | ~35 s | no |

<figure>
<img src="/images/posts/asr-multi-engine-division/en/fig1-transcription-time.png" alt="Transcription time of four engines on the same five-minute recording">
<figcaption>Figure 1　Transcription time of four engines on the same five-minute recording (2026-10-08)
<p>SenseVoiceSmall 3 s, Paraformer-large 4 s, Qwen3-ASR-1.7B 96 s, and Fun-ASR-Nano (retired) about 35 s. Term metrics are in Table 3.</p>
</figcaption>
<!-- fig-values: 3,4,96,35 -->
</figure>

The point of this table is not an overall winner. It is that **the leader in every column is a different engine**: speed belongs to SenseVoice, fewest term errors to Paraformer, most correct terms to Qwen3. Fun-ASR-Nano's weights were deleted in October 2026; its row is kept only as a record.

**Table 4　Re-run on a 24-minute report recording (2026-10-22, 0–300 s excerpt)**

| Engine | Correct terms | Wrong terms | Stutter/100 | Time |
|:--|--:|--:|--:|--:|
| Qwen3-ASR-1.7B | **36** | 10 | 1.2 | ~42 s |
| SenseVoiceSmall | 16 | 14 | 1.48 | ~2 s |
| Paraformer-large | 6 | **25** | 8.26 | — |

This re-run matters because it **breaks the simple extrapolation that Paraformer is the best value**. On a report recording with fast speech, questions, and crosstalk, Paraformer degraded sharply: six correct terms and 25 wrong ones. The "fewest errors" result from Table 3 does not transfer to meetings.

The conclusion can only be: **engine choice depends on recording type and term density, not on a historical summary table.** The need to look at recording type at all is itself evidence that a single-engine setup cannot cover every case.

## 6 Four roles

If no engine is a champion on every axis, split the task by stage and give each stage its best engine.

### 6.1 Draft engine: SenseVoiceSmall

Its job is to turn audio into readable text fast. Three seconds per five minutes, a real-time factor around 0.004, built-in punctuation, and safe on 6 GB of VRAM when sliced into five-minute chunks. 67 files and 597 chunks finished in about 40 minutes. The price is that nearly every domain term is wrong; fine when only the gist matters.

### 6.2 Main engine: Paraformer or Qwen3

The daily default is Paraformer-large (Gao et al., 2022): four seconds and the fewest term errors. For term-dense meetings and reports, switch to Qwen3-ASR-1.7B, whose LLM decoder can recover acoustically ambiguous characters in a way a non-autoregressive model structurally cannot.

One configuration fact measured locally is worth repeating: the Paraformer model id contains `-vad-punc`, but punctuation is not stable on this local pipeline. Attaching only the VAD sub-model makes FunASR assemble the pipeline by hand and **drop the punctuation model**; and even passing both `vad_model` and `punc_model` explicitly, the local script's output still had no punctuation. That is why batches that need punctuation default to SenseVoice instead.

### 6.3 Term correction: a per-engine map

The two engines fail differently, so the correction map is per engine. SenseVoice needs a rescue pass covering nearly everything; Qwen3 needs only a handful of patches because most of its terms are already right. The script replaces only high-confidence entries and lists low-confidence ones at the top of the output for review. One local run replaced 88 occurrences with zero collateral changes.

The ceiling of this role is worth stating: **it can only fix known error patterns**. A new term that is not in the map will not be discovered; someone has to add it. It is not automatic correction, it is a set of codified common mistakes. This is also where it differs from LLM post-hoc correction (Peyghan et al., 2025): that line of work generalises to unseen errors, whereas this map prioritises zero collateral changes on known ones.

### 6.4 Timestamps: Qwen3-ForcedAligner

When you need to locate a quotation to the second, use the companion 0.6B forced aligner. It emits `(text, start_time, end_time)` per character, which the script aggregates into SRT cues by punctuation, length, and duration. On a 48-minute meeting it produced 11,990 timestamps in 281 cues, with alignment itself taking 29 seconds.

**It must run as a second pass** and cannot share the GPU with the 1.7B engine: together their weights total 6.5 GB against 6 GB of VRAM. Loaded together, every 60-second segment took 157–240 seconds and dragged the ASR pass down with it. Loaded alone after the main model is unloaded, it takes 0.7–4.1 seconds per segment, roughly 40 times faster. The script supports `--transcript` to reuse an existing transcript so the SRT corresponds exactly to the delivered text.

## 7 Two pipelines

**Pipeline A: a term-dense meeting or lecture**

```bash
# 1. Full run with the term-strong engine, 60 s per call
transcribe_qwen3.py talk.m4a --size 1.7b --seg 60 \
    --max-new-tokens 1024

# 2. Correct terms with the Qwen3-specific map
asr_term_fix.py talk.m4a_qwen3.txt --map qwen

# 3. Reuse the transcript; second pass loads only the aligner
transcribe_qwen3.py talk.m4a --size 1.7b --seg 60 \
    --transcript talk.m4a_qwen3.txt --aligner
```

The fourth step is not a command but a rule: **any number or term that will enter the minutes gets a 15–45 second clip re-run on a different engine**. "Different" means a different architecture and decoding strategy, not two sizes of the same model.

**Pipeline B: bulk drafts**

```bash
# Everything goes through the fastest engine
python3 transcribe_one.py recordings/ --engine sensevoice
```

This produces drafts only. Re-run the second engine solely on passages that will be quoted or used to draw a conclusion.

Both pipelines share one rule: **the cheap engine does everything, the expensive one does only the critical parts.** The cost of the division should be calculated over the share of critical segments, not over a full second run.

## 8 Cost calculation

Take a 60-minute recording and extrapolate linearly from Table 3:

- Full SenseVoice: about 36 seconds.
- Full Paraformer: about 48 seconds.
- Full Qwen3-1.7B: about 19 minutes.
- Divided run: 36 seconds for the full SenseVoice pass plus about 3.2 minutes of Qwen3 on 10 critical minutes, around four minutes total.

The division saves roughly 15 minutes over a full Qwen3 run. The price is aligning two outputs, maintaining a term map, and manually marking the critical segments. **If the entire recording is critical, the division is pointless: run Qwen3 throughout.** That is why §12 has a limits section. The division addresses a distribution where most content only needs the gist and a minority needs precision, not every recording.

## 9 Four traps that only appear once you divide

### 9.1 VAD segment length makes the model stutter

Paraformer's token count is predicted by a CIF predictor (Dong & Zhou, 2020): frame-level weights accumulate and fire a token when they cross a threshold. Continuous fast speech with few pauses gets segmented at up to 60 seconds, the accumulation drifts, and one character's acoustic span can emit four tokens, decoded as "the the the the". Capping segments at 30 seconds cut the stutter rate from 10.6 to 2.8 per 100 characters; 15 seconds gave no further gain. The model is not broken; the configuration is.

### 9.2 A parameter in the wrong place fails silently

`vad_model` and `vad_kwargs` must be passed to the `AutoModel()` constructor. Passing them to `generate()` raises no error but recognises only a fraction of each segment: 127 characters on a five-minute chunk where about 1,600 is normal. There is no exception to notice; the only symptom is a conclusion that the model is bad.

### 9.3 Hotwords pull numbers sideways

With hotword biasing, homophone candidates get pulled toward neighbours in the hotword list, which is especially dangerous for amounts and session numbers — the output reads fluently, never errors, and still bends the conclusion. The full case and verification flow are in Section 10. The division's answer is cross-engine agreement: run the same segment through two architecturally different engines and trust only what they agree on, marking disagreements as unresolved.

### 9.4 Small models hallucinate fluently

The 0.6B Qwen3 replaces domain terms with fluent but wrong common words on difficult audio. This is more dangerous than repeated syllables: a repeat is obvious on sight, while a fluent error gets believed. That is why 1.7B is the floor for the main engine.

## 10 Hotwords pull numbers sideways: a case

### 10.1 Symptom: reads better than the truth

I transcribed a talk with a local ASR model and a domain hotword list. The numbers came out perfectly readable — grammatical, in context, plausible — and wrong. Wrong enough that I concluded the speaker's own figures contradicted each other. The recognition did not fail; it succeeded in the wrong direction. With "eighty" in the hotword list, the word actually spoken — "twenty" — was transcribed as eighty; under context bias, the hotword prior is enough to flip the decision.

What makes this nasty is the total absence of a signal:

- no error, no warning, nothing in the log;
- the output reads **better** than reality — "eighty" plus the rest of the sentence produced a coherent, self-consistent, completely wrong set of numbers;
- small models show it most, larger ones are not immune.

The usual silent failure loses information. This one corrupts it. You act on a conclusion that looks reasoned, which is far harder to catch than garbled text — garbled text sends you looking, a fluent mistake gets adopted.

### 10.2 The check

For any number that feeds a decision — money, duration, cohort year, quota, date — do three passes:

```bash
# 1. locate the passage with word-level timestamps
grep -n "eighty" transcript.srt

# 2. cut 15–45 s around it: enough context, no extra noise
ffmpeg -ss 00:12:30 -to 00:12:58 -i audio.wav clip.wav

# 3. rerun the same model with hotwords removed
python transcribe.py clip.wav --no-hotwords
```

Then run the same clip through a **structurally different** engine — Qwen3-ASR versus SenseVoice, or Paraformer (which engine suits which stage is in Sections 5–6). Different architecture and decoding, not the same model at another size.

**Trust only what both engines agree on.** When they disagree, mark the number "unresolved" instead of picking the one you like better — they can both be wrong in different ways, but at least you now know this is not a fact yet.

### 10.3 One layer further

Even unanimous agreement only means the transcript is right. The number is still something someone said out loud, with slips of the tongue, later corrections and unspoken qualifiers. For decisions, go to the written source; ASR's job is to tell you **which sentence to read**.

## 11 Criteria

The method has one sentence: **allocate compute by the cost of being wrong, not by model score.**

Five rules follow:

1. If the output is only for the gist, the fastest engine plus term post-processing is enough; no second pass.
2. If the output enters minutes or a quotation, use the term-strong engine throughout, add the term map, and cross-check critical segments.
3. If you need to locate the original wording, you need word-level timestamps, and the aligner must run as a separate second pass.
4. If a number will drive a decision, re-run without hotwords and require cross-engine agreement; even agreement is not enough, because the speaker may have misspoken.
5. Hotwords are not free accuracy — they buy recognition rate by biasing the decoder toward a list. **A number endorsed by one engine has not been verified**; whenever the list contains numbers, budget for the extra no-hotword pass.

## 12 Limits and open questions

- All measurements were taken on Windows 11 with a 6 GB RTX 3060 Laptop GPU. More VRAM removes the need for two passes, but not the reason to divide by error cost.
- No cloud ASR service (e.g. Alibaba's Tingwu or Feishu Minutes) was compared under the same protocol; their hotword handling could change the cost balance.
- The term map is domain-specific and must be rebuilt for a new domain. It is not a general corrector.
- Whisper (Radford et al., 2023), a common multilingual option, was not measured under this protocol; no comparison with it is claimed.
- Engine versions drift. Tables 3 and 4 correspond to the models and scripts of October 2026; re-run with `asr_model_bench.py "<audio>" --start 600 --dur 300 --engines sensevoice,paraformer`.
- The pipelines are chained manually by stage, not orchestrated end to end. AutoMode-ASR and SIMA have already shown that automatic system selection works (Gündüz et al., 2024; Xue et al., 2025); the criteria here are manual, and the two can be combined — an automatic selector decides which segments deserve an upgrade, while the pipeline decides how to chain them.

## 13 Update log

**Table 5　Update log**

| Date | Update |
|:--|:--|
| 2026-12-31 | Added a re-test on a 9-minute Chinese popular-science video dense in English terms (Rust, Python, JavaScript, Codex, Copilot): Qwen3-ASR-1.7B produced 3,116 characters and spelled Rust correctly in all 28 occurrences; SenseVoiceSmall produced 3,102 characters with 0 correct spellings of Rust (24 variant forms such as rust / rat / rast / rustt / russt), misrecognised Python as pyython / pyon 3 times, and left 50 emotion tags in the text; Paraformer-large ran for 10 minutes with no output under `transcribe_one.py` (terminated) and produced 5,334 characters of repetition garbage under the default configuration without explicit VAD/punc (§9.1). The conclusion is unchanged: Qwen3 remains the most accurate on term-dense audio, while the fast engines keep their speed and cross-check value; the division criteria (§11) do not change |

This re-test does not change the conclusion of §5; it extends "Qwen3 leads on terms" from the two recordings of October 2026 to a new oral-video setting. The speed gap and Paraformer's sensitivity to configuration (§9.1, §9.2) are also unchanged, so the division of labour in §11 still applies instead of falling back to a single engine.

## References

- An, K., Chen, Q., Deng, C., Du, Z., Gao, C., Gao, Z., ... & Zhang, Z. (2024). *FunAudioLLM: Voice understanding and generation foundation models for natural interaction between humans and LLMs*. arXiv:2407.04051.
- Bain, M., Huh, J., Han, T., & Zisserman, A. (2023). *WhisperX: Time-accurate speech transcription of long-form audio*. In Proc. Interspeech 2023.
- Dong, L., & Zhou, S. (2020). *CIF: Continuous integrate-and-fire for end-to-end speech recognition*. In ICASSP 2020.
- Fiscus, J. G. (1997). *A post-processing system to yield reduced word error rates: Recognizer Output Voting Error Reduction (ROVER)*. In Proc. IEEE Workshop on Automatic Speech Recognition and Understanding (ASRU 1997), 347–354.
- Gao, Z., Zhang, S., McLoughlin, I., & Yan, Z. (2022). *Paraformer: Fast and accurate parallel transformer for non-autoregressive end-to-end speech recognition*. arXiv:2206.08317.
- Gao, Z., Li, Z., Wang, J., Luo, H., Shi, X., Chen, M., ... & Li, J. (2023). *FunASR: A fundamental end-to-end speech recognition toolkit*. In Proc. Interspeech 2023.
- Gündüz, A., Kim, Y., Yuksel, K. A., Al-Badrashiny, M., Castro Ferreira, T., & Sawaf, H. (2024). *AutoMode-ASR: Learning to select ASR systems for better quality and cost*. In Speech and Computer (SPECOM 2024), LNCS 15299, 92–103. Springer.
- Peyghan, M. R., Rajabi, F., Soleimani Roudi, S., Zouashkiani, S., Amini, S., & Ghaemmaghami, S. (2025). *A survey on non-intrusive ASR refinement: From output-level correction to full-model distillation*. In Proc. Interspeech 2025. arXiv:2508.07285.
- Radford, A., Kim, J. W., Xu, T., Brockman, G., McLeavey, C., & Sutskever, I. (2023). *Robust speech recognition via large-scale weak supervision*. In ICML 2023.
- Schwenk, H. (2000). *Combining multiple speech recognizers using voting and language model information*. In Proc. ICSLP 2000.
- Xue, H., Tang, Y., Zhang, J., Geng, X., & Xie, L. (2025). *Selective invocation for multilingual ASR: A cost-effective approach adapting to speech recognition difficulty*. In Proc. Interspeech 2025, 2580–2584. arXiv:2505.16168.
