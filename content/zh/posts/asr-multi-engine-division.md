---
title: ASR 没有"最好"的引擎：把快、准、术语和时戳拆给四个模型
slug: asr-multi-engine-division
date: 2026-12-11T10:30:00+08:00
lastmod: 2026-12-31
aliases: ["/notebook/asr-hotwords-skew-numbers/"]
tags: ["媒体处理", "数据核验"]
categories: ["工具"]
cover:
  image: /images/covers/zh/asr-multi-engine-division.png
  hidden: true
  alt: ""
  caption: ""
summary: 选型常被问成"哪个 ASR 引擎最准"，但准确、速度、术语和时间戳是四种不同能力，没有一个引擎同时占优。本文把本机四个引擎的实测摆在一起，把"按错的代价分配算力"组织成一套可复现的流程，并对照 ROVER、AutoMode-ASR 等已有工作说明差异。
---

> **摘要**：语音转写的选型问题常被问成"哪个引擎最准"。但速度、术语、标点和字级时间戳是四种不同的能力，实测里没有一列与另一列重叠。同一段 5 分钟难录音上，SenseVoiceSmall 3 秒出稿但领域术语 0 正确；Paraformer-large 4 秒、错认最少；Qwen3-ASR-1.7B 96 秒、术语 10 正确；Qwen3-ForcedAligner 为 48 分钟会议产出 11,990 个字级时间戳。本文把"按错的代价分配算力"组织成一套本地可复现的流程：草稿要快，纪要要术语准，上会数字要异构交叉验证，引用要时间戳。与 ROVER 的融合、AutoMode-ASR 的系统选择不同，本文不把输出压成一份，而是按阶段分工、按用途取用。
>
> **关键词**：语音识别；多引擎；模型分工；术语校正；时间戳

## 1 引言

把一段录音交给一个 ASR 引擎，最常见的两种失望是：快得像实时的那个，术语几乎全错；术语几乎全对的那个，慢一个数量级。于是"选哪个"成了反复出现的问题。

我的看法是这个问题被问错了。准确、速度、术语、时间戳是四个不同的能力，用一个分数去排它们，必然要把某几个维度压掉。真正要决定的是：**这段输出是拿来做什么的，错了会怎样**。草稿错了改一句就完；纪要里的价格错了，整场判断都会偏；引用定位不到秒，就得整段重听。

多引擎本身并不新：ROVER 在 1997 年就把多个识别器的输出融合成一份（Fiscus, 1997），近年也有按质量与成本选择 ASR 系统的研究（Gündüz et al., 2024；Xue et al., 2025）。本文与它们的差别在 §2 展开。

本文不提出新模型，只把本机四个引擎的实测摆在一起（FunASR 工具链见 Gao et al., 2023；SenseVoice 见 An et al., 2024），说明一套按任务阶段分工、而不是按排行榜选型的做法。文中的数字都来自本机实测，复测命令随文给出；没有做云端服务的同口径对比。

## 2 与已有工作的关系

已有工作大致分四类，每一类与本文要处理的情形都不同。

**多系统融合**：ROVER 把多个识别器的词串对齐、投票，融合成一份更低 WER 的输出（Fiscus, 1997；Schwenk, 2000）。目标是"合一份最好的"。

**按质量与成本选系统**：AutoMode-ASR 训练分类器在多个系统间选择，报告 WER 相对降 16.2%、成本降 65%、速度提升 75%（Gündüz et al., 2024）；SIMA 判断输入难度，只在必要时调用更大的模型，报告 WER 降 18.7%、调用成本约减半（Xue et al., 2025）。它们回答"这一条该交给谁"。

**LLM 后处理纠错**：对一条识别结果做重排、纠错或蒸馏，已有系统综述（Peyghan et al., 2025）。它修正一份既有的输出。

**强制对齐时间戳**：用 VAD + 音素强制对齐给长音频出字级时间戳，WhisperX 是代表（Bain et al., 2023）。它解决"定位到秒"。

**表 1　本文与代表性工作的差异**

| 工作 | 处理单位 | 优化目标 | 输出去向 |
|:--|:--|:--|:--|
| ROVER（Fiscus, 1997） | 同一段音频的多个系统输出 | 最低 WER | 融合成一份 |
| AutoMode-ASR（Gündüz et al., 2024） | 每条/每段音频 | 质量与成本 | 选一个系统的输出 |
| SIMA（Xue et al., 2025） | 每条/每段音频 | WER 与调用成本 | 选一个系统的输出 |
| LLM refinement（Peyghan et al., 2025） | 一条识别结果 | 文本正确率 | 修正后的一份 |
| WhisperX（Bain et al., 2023） | 一条音频 | 字级时间精度 | 带时间戳的一份 |
| 本文 | 同一段音频的不同阶段 | 任务风险（术语、数字、可引用性） | 保留多份，按用途取用 |

差异可以概括成三点：**代价函数**不是平均 WER，而是任务风险；**粒度**是阶段而不是样本；**输出**不融合，保留多份并按用途取用。

## 3 本文要回答的四个问题

**表 2　分工方法要回答的四个问题**

| # | 问题 | 判据 | 对应节 |
|:--|:--|:--|:--|
| Q1 | 四个引擎到底差在哪？ | 字数、结巴率、术语正确/错认、耗时 | §4–§5 |
| Q2 | 哪种错更不能接受？ | 按输出用途给错误定价 | §6 |
| Q3 | 分工具体怎么串？ | 两条真实链路 + 成本账 | §7–§8 |
| Q4 | 这套分工什么时候不成立？ | 边界与未解 | §12 |

## 4 先把口径定死

后面的比较只在以下口径内成立：

- **术语正确/错认按出现次数（处）计**，不是按不同术语个数计。两者不要直接相减。
- **结巴率**是每 100 字中"你你你你""然然然后"这类相邻重复的触发次数。
- **所有分数用引擎的原始输出**，不给任何引擎的校正稿"开卷"。早期曾拿校正后的稿子当 SenseVoice 的基线，得出过"SenseVoice 术语更准"的错误结论；真实情况恰恰相反。
- 主表是**同一段 5 分钟远场难录音**；另有一次 **24 分钟汇报录音**的复测，用来检查结论能不能外推。

## 5 实测：四个引擎各差在哪

**表 3　同一段 5 分钟难录音的四引擎实测（2026-10-08）**

| 引擎 | 字数 | 结巴率/100 字 | 术语正确 | 术语错认 | 5 分钟耗时 | 标点 |
|:--|--:|--:|--:|--:|--:|:--|
| SenseVoiceSmall | 1611 | 1.74 | 0 | 13 | **3 s** | 有 |
| Paraformer-large | 1661 | 2.65 | 6 | **4** | **4 s** | 无（本机） |
| Qwen3-ASR-1.7B | 1679 | 2.38 | **10** | 6 | 96 s | 有 |
| Fun-ASR-Nano（已弃） | 1668 | 2.1 | 1 | 7 | ~35 s | 无 |

<figure>
<img src="/images/posts/asr-multi-engine-division/zh/fig1-transcription-time.png" alt="四个引擎在同一段 5 分钟难录音上的转写耗时">
<figcaption>图 1　同一段 5 分钟难录音的四引擎转写耗时（2026-10-08）
<p>SenseVoiceSmall 3 s、Paraformer-large 4 s、Qwen3-ASR-1.7B 96 s、Fun-ASR-Nano（已弃）约 35 s；术语指标见表 3。</p>
</figcaption>
<!-- fig-values: 3,4,96,35 -->
</figure>

看这张表的方式不是找总分第一，而是看**每一列的首名都不是同一个引擎**：速度是 SenseVoice，错认最少是 Paraformer，术语正确最多是 Qwen3。Fun-ASR-Nano 的权重已在 2026-10-08 删除，这一行只作记录。

**表 4　24 分钟汇报录音上的复测（2026-10-22，0–300 s 片段）**

| 引擎 | 术语正确 | 术语错认 | 结巴率/100 字 | 耗时 |
|:--|--:|--:|--:|--:|
| Qwen3-ASR-1.7B | **36** | 10 | 1.2 | ~42 s |
| SenseVoiceSmall | 16 | 14 | 1.48 | ~2 s |
| Paraformer-large | 6 | **25** | 8.26 | — |

这次复测的意义是**推翻了"Paraformer 性价比最高"的简单外推**：在带快语速、提问和串话的汇报录音上，Paraformer 明显退化，术语正确只有 6、错认 25。上一张表里的"错认最少"不能直接搬到会议场景。

所以结论只能是：**模型选择看录音类型与术语密度，不能只看历史总表**。而"看录音类型"这件事本身，说明单引擎方案从原理上就够不着所有场景。

## 6 分工：四个角色

既然没有单一冠军，就把任务按阶段拆开，每个阶段用最合适的那个。

### 6.1 角色一：草稿机（SenseVoiceSmall）

定位是"先把内容变成可读文本"。5 分钟音频 3 秒、RTF 约 0.004、自带标点，在 6 GB 显存上按 5 分钟切片跑，67 个文件、597 个片段约 40 分钟跑完。代价是领域术语几乎全错，适合只抓大意的场景。

### 6.2 角色二：主转机（Paraformer 或 Qwen3）

日常默认是 Paraformer-large（Gao et al., 2022）：4 秒、术语错认全场最少。术语密集的会议与汇报改用 Qwen3-ASR-1.7B：它靠 LLM 解码器把声学模糊的字纠回来，这是非自回归模型结构上做不到的。

注意一个本机实测的配置事实：Paraformer 的模型名带 `-vad-punc`，但标点在本机流水线上并不稳定——只挂 VAD 子模型时 FunASR 会手工组装流水线并**丢掉标点模型**；即使把 `vad_model` 和 `punc_model` 都显式传进去，本机脚本的实测输出仍没有标点。所以需要标点的批量任务，默认反而走 SenseVoice。

### 6.3 角色三：术语校正（asr_term_fix）

两个引擎的错法不同，所以映射表按引擎分开：SenseVoice 是"抢救式"全量映射，Qwen3 只需要少量修补，因为它大部分术语本来就对。脚本只做高置信替换，低置信项照做但在输出头部列出来供复核。本机一次实测 88 处替换、0 处误改。

这个角色的上限要说清楚：**它只能修已知的错法**。遇到表里没有的新术语，它不会自己发现，只能人工补表。它不是"自动纠错"，是"把常见错法固化成规则"。这也正是 LLM 后处理纠错（Peyghan et al., 2025）与本方法的差别：那类方法追求泛化到未见错误，这里优先保证已知错误零误改。

### 6.4 角色四：时间戳（Qwen3-ForcedAligner）

需要按原话定位到秒时，用配套的 0.6B 强制对齐器。它逐字输出 `(text, start_time, end_time)`，再按句读、长度和时长聚合成 SRT。48 分钟会议实测：11,990 个时间戳、281 条字幕、对齐本身 29 秒。

**它必须走第二趟**，不能和 1.7B 主模型同时驻留：两者权重合计 6.5 GB，超过 6 GB 显存，同载时每 60 秒段要 157–240 秒（连 ASR 段本身也被拖慢）；卸载主模型后单独跑只要 0.7–4.1 秒/段，快约 40 倍。脚本支持 `--transcript` 复用已有转录，保证 SRT 和已经交付的文本严格对应。

## 7 两条实际链路

**链路 A：术语密集的会议或讲座**

```bash
# 1. 术语强引擎全量转写，60 s 一段
transcribe_qwen3.py talk.m4a --size 1.7b --seg 60 \
    --max-new-tokens 1024

# 2. 按 Qwen3 的错法表校正术语
asr_term_fix.py talk.m4a_qwen3.txt --map qwen

# 3. 复用转录，第二趟只加载对齐器出 SRT
transcribe_qwen3.py talk.m4a --size 1.7b --seg 60 \
    --transcript talk.m4a_qwen3.txt --aligner
```

第四步不是命令，是纪律：**要进纪要的数字和术语，抽 15–45 秒片段用另一个引擎复核**。异构的意思是模型架构与解码策略不同，不是同一个模型的两个尺寸。

**链路 B：批量草稿**

```bash
# 全量用最快的引擎
python3 transcribe_one.py recordings/ --engine sensevoice
```

这一步只产生草稿。之后只对"要引用、要下结论"的段落跑第二引擎，其余不重跑。

两条链路的共同点是：**便宜引擎做全量，贵的只做关键段**。分工的成本应该按"关键段比例"算，而不是按"全量重跑一遍贵引擎"算。

## 8 成本账

以 60 分钟录音为例，按表 3 的耗时线性外推：

- 全量 SenseVoice：约 36 秒；
- 全量 Paraformer：约 48 秒；
- 全量 Qwen3-1.7B：约 19 分钟；
- 分工方案：SenseVoice 全量 36 秒 + 其中 10 分钟关键段跑 Qwen3 约 3.2 分钟，合计约 4 分钟。

分工比全量 Qwen3 省约 15 分钟，代价是两套输出要按时间对齐、术语表要维护、关键段要人工圈定。**如果整段录音都是关键内容，分工没有意义，直接全量 Qwen3**。这也是为什么 §12 要写边界：分工解决的是"大部分内容只需大意、少数段落要精确"这种分布，不是所有录音。

## 9 四个分工才踩得到的坑

### 9.1 VAD 段长会让模型"结巴"

Paraformer 的 token 数由 CIF predictor（Dong & Zhou, 2020）预测：帧级权重累加过阈值就发射一个 token。连续快语速、少停顿的段落会被切成最长 60 秒的段，权重累加漂移，一个字的声学区间可能发射出 4 个 token，解码成"你你你你"。实测把段长压到 30 秒，结巴率从 10.6/100 降到 2.8/100；再压到 15 秒没有进一步收益。这不是模型坏了，是配置问题。

### 9.2 参数传错位置会静默失效

`vad_model` 和 `vad_kwargs` 必须传给 `AutoModel()` 构造函数。传给 `generate()` 不报错，但每段只识别出零头——5 分钟段实测 127 字，正常约 1600 字。这类失败没有任何异常信号，只会让你以为"模型不行"。

### 9.3 热词会把数字拉偏

带热词的回写会把同音候选拉向热词表里的邻居，金额、届别这类数字尤其危险——它通顺、不报错，却能把结论带偏。完整实例与核验流程见第 10 节。分工的应对是异构交叉：同段用架构不同的两个引擎跑，只采信一致的结果，不一致的标"存疑"。

### 9.4 小模型会幻听，且看起来通顺

0.6B 的 Qwen3 在难音频上会把术语替换成通顺的假词，比如把专业名词换成一个语义像但完全错误的常用词。比复读伪影更危险：复读一眼能看出来，通顺的错误会被直接采信。这也是 1.7B 作为主转机下限的原因。

## 10 热词会把数字拉偏：一个实例

### 10.1 现象：读起来比错误还顺

用本地 ASR 转写一段讲座录音，热词表里放了领域词汇。转写出来的数字看着完全正常——句子通顺、语法对、上下文也搭——但**金额错了**，错到足以让人得出"对方自相矛盾"的结论。问题不在识别失败，而在识别"太成功"：热词表里有「八十万」这类词时，录音里实际说的**二十万**会被识别成八十万；两者声母韵母相近，在有 context bias 的解码里，热词先验足以翻盘。

危险之处在于它**没有任何信号**：

- 不报错、不警告；
- 输出读起来比错误还顺——"八十万"配上后面的数字，能推出一整套自洽但完全错误的账；
- 小模型尤其明显，大模型也不是免疫。

静默失败的一般形态是"少了东西"，而这里错的是**内容本身**。你拿它去做判断，得到的是一个**看起来有逻辑的结论**，比直接乱码更难发现——乱码你会去查，通顺的错误你会直接采信。

### 10.2 核验流程

对任何要进决策的数字（金额、年限、届别、名额、日期），走三步：

```bash
# 1. 用字级时间戳定位含目标数字的片段
grep -n "八十" transcript.srt        # 找到大致位置

# 2. 切出 15–45 秒，保留上下文但不引入无关噪声
ffmpeg -ss 00:12:30 -to 00:12:58 -i audio.wav clip.wav

# 3. 同一模型去掉热词重跑
python transcribe.py clip.wav --no-hotwords
```

再换一个**异构引擎**跑同一段（比如 Qwen3-ASR 对 SenseVoice，或对 Paraformer；各引擎擅长什么见第 5–6 节）。异构的意思是模型架构和解码策略不同，不是同一个模型的两个尺寸。

**只采信两个引擎一致的结果**；不一致的标"存疑"，不要二选一硬猜——两边各错一次的概率不低，但你至少知道这里不能下结论。

### 10.3 还有最后一层

就算两个引擎都说是二十万，那仍然是**一次口述**。口头给的条件会有口误、有补丁、有"我说的是税前"。决策级的数字最终要以书面材料为准，ASR 只负责帮你**定位到该看哪一句**。

## 11 判据

分工的判据只有一句：**按"错的代价"分配算力，不按模型分数**。

具体拆成五条：

1. 输出只用来抓大意 → 最快引擎 + 术语后处理即可，不必跑第二遍。
2. 输出要进纪要或引用 → 术语强的引擎全量，加术语表校正，关键段异构复核。
3. 要按原话定位 → 必须有字级时间戳，且对齐器单独第二趟。
4. 数字要用来下结论 → 去热词重跑 + 异构引擎一致；只一致一次还不够，口述本身仍可能口误。
5. 热词不是免费的准确率 → 它是用"往热词表靠"换来的识别率。**一个数字只有一个引擎背书，就等于没有验证**；热词表里含数字时，必须把去热词重跑的代价算进去。

## 12 边界与未解

- 所有实测在 Windows 11 + RTX 3060 Laptop 6 GB 显存上完成，换成更大显存时"两趟"的必要性会消失，但"按错的代价分工"的理由不变。
- 没有做云端 ASR（通义听悟、飞书妙记）的同口径对比；云端的术语热词能力可能改变分工的性价比。
- 术语映射表是领域专用的，换领域要重建。它不是通用纠错器。
- 多语言备选 Whisper（Radford et al., 2023）未纳入本机同口径实测，本文不对它做比较。
- 引擎版本会漂。表 3、表 4 的数字对应 2026-10 的模型与脚本版本；复测用 `asr_model_bench.py "<音频>" --start 600 --dur 300 --engines sensevoice,paraformer`。
- 这套分工目前靠脚本按阶段手动串，不是全自动编排器。AutoMode-ASR 与 SIMA 已经证明"自动判断该调用哪个系统"可行（Gündüz et al., 2024；Xue et al., 2025）；本文的判据是人工的，二者可以叠加——自动选择器决定哪段值得升级，本文的链路决定升级后怎么串。

## 13 更新记录

**表 5　更新记录**

| 日期 | 更新内容 |
|:--|:--|
| 2026-12-31 | 增加一条 9 分钟中文科普口播视频的复测（Rust、Python、JavaScript、Codex、Copilot 等英文术语密集）：Qwen3-ASR-1.7B 3,116 字，Rust 28 处全部拼对；SenseVoiceSmall 3,102 字，Rust 24 处无一拼对（rust / rat / rast / rustt / russt 等变体），Python 误作 pyython / pyon 3 处，正文夹带 50 个情感标签；Paraformer-large 用 `transcribe_one.py` 跑 10 分钟无输出（挂起终止），未显式传 VAD/punc 的默认配置输出 5,334 字复读乱码（§9.1）。结论与 §5 一致：术语密集的音频上 Qwen3 仍最准，快引擎的速度与交叉校验价值不变，§11 的分工判据不变 |

这次复测不改变 §5 的结论，只把"Qwen3 术语领先"从 2026-10 的两段录音延伸到一段新的口播视频；速度差距与 Paraformer 的配置敏感性（§9.1、§9.2）同样没有变化，所以仍然按 §11 的判据分工，而不是退回单引擎。

## 参考文献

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
