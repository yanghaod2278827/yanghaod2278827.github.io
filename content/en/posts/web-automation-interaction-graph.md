---
title: Why AI web agents fail on the last mile
slug: web-automation-interaction-graph
date: 2026-11-30T11:40:00+08:00
lastmod: 2026-12-30
tags: ["Web Scraping", "Data Verification"]
categories: ["Tools"]
cover:
  image: /images/covers/en/web-automation-interaction-graph.png
  hidden: true
  alt: ""
  caption: ""
summary: "Split a web agent's failures into navigation and execution and the literature and my own field records agree: finding the page has a deterministic fix, filling and saving it still does not. This article gives a formal definition, a structured scan of 29 papers, eight failure modes from six recruitment portals, and five executable rules."
---

> **Abstract**: This article separates "AI operating a web page" into navigation and execution and gives a testable formalisation: state `s_t`, observation `o_t`, action `a_t`. A navigation error reaches the wrong state; an execution error reaches the right state but fails the postcondition `ψ`. A write action is defined as a transaction with a precondition, a scope, and a read-back check `v`. Methodologically it does two things: a structured scan of 29 papers from 2022–2026 (eight queries, 184 deduplicated, 166 screened, 29 included), and a case study of engineering records from six recruitment portals in October–November 2026, coded into eight execution failure modes. The results agree with WebNavigator's failure decomposition (12.4% retrieval, 58.7% execution) and with process-level evaluations: navigation has a retrieval-and-pathfinding solution; execution still lacks benchmarks and transactional semantics. No success rate is reported — the cases were not uniformly instrumented, so only failure types and mechanism mappings are claimed.
>
> **Keywords**: web agents; execution failure; interaction graph; read-back verification; form automation

## 1 Introduction

Making a program operate a web page is an old problem that LLMs have recently revived. Public discussion tends to stall at "is the model smart enough", yet a different class of failure keeps showing up in engineering: the element is on screen but the script clicks a hidden copy; the page reports a successful save but a refresh shows nothing changed; a field reads as empty, and writing into it overwrites the original text.

These are not reasoning failures. They are **incomplete observation, unstable element identity, and write actions without transactional semantics**. This article splits the problem into navigation and execution, cross-checks the literature against local engineering records, and aims not at a new model but at checkable criteria.

**Contributions**:

1. A state–action–postcondition formalisation that separates navigation errors from execution errors, and defines a write action as a transaction with a precondition, a scope, and read-back verification.
2. A reproducible structured scan of 29 papers that lifts "execution is the dominant bottleneck" from a single paper's observation to several independent lines of evidence.
3. A coding of eight execution failure modes from six recruitment portals, each mapped to a literature mechanism and an engineering guard — with an explicit statement of what this case study cannot claim.

## 2 Problem definition and terms

Model the web environment as a partially observable process. The true state `s_t` contains the URL, DOM, rendered pixels, and accessibility tree; the agent receives an observation `o_t = O(s_t)` that may be stale, incomplete, or occluded. Actions `a_t` come from a finite set (click, type, scroll, back, navigate, submit); the environment transitions asynchronously via `s_{t+1} ~ T(s_t, a_t)`.

Given a goal `g`, success is the terminal postcondition `Φ(s_T)`, with target state set `S_g`; each action also has a local postcondition `ψ_a(s_{t+1})` (the target state appears after a click; the field equals the intended value after a write). A policy `π(a_t | o_{≤t}, g)` chooses the next action. A **navigation error** means `s_t ∉ S_g`; an **execution error** means `s_t` is correct but the action's local postcondition `ψ_a(s_{t+1})` fails.

Two engineering predicates make execution concrete:

- **Readiness** `ρ(o_t, a)`: an observation condition that must hold before executing `a`, e.g. the target exists, has non-zero size, and is not covered. Replacing `ρ` with a fixed `sleep` treats time as state.
- **Read-back verification** `v(o_{t+1}, ψ)`: the local postcondition `ψ` of a write (a necessary condition with `ψ ⊆ Φ`: record persisted, field equals the intended value) must be confirmed by re-reading. **A write without `v` is not a transaction — only a click that may have been ignored.**

A write transaction is therefore a five-tuple `w = (a, σ, ρ, ψ, v)`: action `a`, scope `σ` (item/section/global), readiness `ρ`, local postcondition `ψ`, and read-back `v`.

Hence the core criterion:

> An action is executable iff `ρ` holds; a write succeeds iff `ψ` holds and `v` returns true.

## 3 Research questions

**Table 1　Four questions this article answers**

| # | Question | Test | Section |
|:--|:--|:--|:--|
| RQ1 | Do failures happen in navigation or execution? | Failure decomposition and process-level evaluation | §5–§6 |
| RQ2 | What navigation routes exist, and at what cost? | Online search / external structure / process evaluation | §5 |
| RQ3 | Which execution failures do local forms expose? | Coding of six portal families | §7 |
| RQ4 | Which rules transfer, and within what evidence boundary? | Rule–mechanism–evidence map plus threats | §8–§10 |

## 4 Method and materials

### 4.1 Literature scan

Search ran against the arXiv API, restricted to items after 2022-01-01, with eight queries:

```text
all:"web agent" AND all:navigation
all:"web navigation" AND all:"large language model"
all:"GUI agent" AND all:benchmark
all:"form filling" AND all:agent
all:"enterprise" AND all:"web agent"
all:"interaction graph" AND all:web
all:"web traversal"
all:"web agent" AND all:benchmark
```

Up to 40 records per query yielded 184 after deduplication; title and abstract screening kept 166; a relevance and representativeness review included 29; three later additions (FormFactory, ClawBench, WebFovea) were appended after the scan, and 20 papers are cited in total. Every entry's title, authors, date, and identifier were checked against the arXiv metadata API; venue information follows the arXiv comment or the seed paper's formal citation.

This is a **structured scan, not a systematic review**: arXiv only, no ACM DL, IEEE Xplore, or CNKI; single reviewer, no dual blind screening or PRISMA flow; several 2026 entries are preprints. These limits are collected in §10.

### 4.2 Local cases

The case window is October–November 2026 and covers six family types of corporate recruitment portals (consumer electronics, manufacturing, an EV maker, a multi-tenant portal, and two general job boards; all portal names are anonymised). Evidence includes on-site screenshots, full field-inventory audits, API read-back records, platform-specific pitfall notes, and the `site_graph` template (nodes = page states with readiness predicates; edges = actions with scope, precondition, and verification).

Coding procedure: record the symptom, attribute it to a mechanism (visibility, scope, observation timing, element identity, frame boundary, state pollution, irreversibility, semantic ambiguity), then map it to a literature construct. **No failure rate is computed**: platforms were not uniformly instrumented and session lengths and task counts are not comparable. The article reports which failure types occurred and why, not their proportions.

### 4.3 Data and ethics

Case records contain personal application data and employer names; raw logs and screenshots are not published. What is reproducible is the method and the criteria, not the data. Platform names appear only to explain interface mechanisms, not to evaluate product quality.

## 5 Related work

### 5.1 Evaluation: from static sites to the live web

Early evaluation relied on static snapshots or purpose-built sites. WebArena became a de facto standard with five reproducible sites and 812 tasks (Zhou et al., 2024); Mind2Web targeted generality with 137 real websites and over 2,000 tasks (Deng et al., 2023); WorkArena moved the setting into enterprise software (Drouin et al., 2024); WebVoyager evaluated end-to-end behaviour on live sites (He et al., 2024).

Critiques of the evaluation itself followed. Online-Mind2Web found across 136 live sites that offline scores systematically overstate online performance — an "illusion of progress" (Xue et al., 2025); Odysseys used 200 long-horizon cross-site tasks to show that binary success hides process quality (Jang et al., 2026). On forms, FormFactory reported a sharper result: with many fields, click success falls below 10% and end-to-end form completion below 2% (Li et al., 2025); ClawBench placed 153 everyday tasks on 144 platforms and intercepted the final submission request as a safety gate (Y. Zhang et al., 2026a).

### 5.2 Navigation: online search versus external structure

One route is **online search**: ReAct established the reason–act baseline (Yao et al., 2023), LATS added MCTS with reflection (Zhou et al., 2023), ExACT internalised reflective search experience (Yu et al., 2025), and WebPilot used multi-agent strategic exploration (Y. Zhang et al., 2025).

The other route is **externalised structure**: WebWalker traverses multi-level subpages with an explore–critic loop (Wu et al., 2025); WebNavigator goes further by building an interaction graph offline and solving retrieval–selection–pathfinding online (X. Zhang et al., 2026).

**Table 2　Trade-offs of the three routes**

| Route (representative work) | What it solves | Cost / limit |
|:--|:--|:--|
| Online search (MCTS, reflection) | Adapts to unseen sites | Slow; offline scores overstate |
| External structure (WebWalker, WebNavigator) | Navigation becomes retrieval | 2–317 min/site; redesigns need patching |
| Process evaluation (hierarchical analysis, WebStep) | Locates the execution bottleneck | Diagnoses only; no policy |

### 5.3 Execution and forms: the closest work to engineering practice

Aghzal et al. split web agents into high-level planning, low-level execution, and replanning for process-level evaluation, and conclude that low-level execution dominates failures (Aghzal et al., 2026); WebStep uses a semantic MDP over 1,800 tasks to show that methods with the same final success rate differ sharply in process quality (Chung et al., 2026). This independently corroborates WebNavigator's execution share.

Form filling remains thin: CRAFT studies template awareness, slot grounding, and local repair for spreadsheet-style forms (Gu et al., 2026); FormBharo combines an LLM with deterministic validation (Dalmia et al., 2026); FormFactory supplies an interactive benchmark and the low completion rates above (Li et al., 2025). But tasks combining **multi-page forms, attachments, and submission freeze**, and transactional semantics such as **read-back after save** and **a human gate before irreversible actions**, are still largely absent from the public literature.

### 5.4 Safety and irreversible actions

DUDE studies misclicks caused by deceptive interfaces (Y. Zhang et al., 2026b); ClawBench intercepts the terminal request to avoid real submissions (Y. Zhang et al., 2026a). The engineering counterparts are direct: exclude dangerous actions during exploration, require human confirmation during execution.

## 6 Result 1: the failure structure in the literature

WebNavigator reports 72.9% success on multi-site WebArena tasks and decomposes failures into four classes (X. Zhang et al., 2026):

**Table 3　WebNavigator's failure structure and key metrics**

| Metric | Value | Meaning |
|:--|--:|:--|
| Multi-site task success | 72.9% | Gemini-2.5-Pro backbone |
| Retrieval/navigation failure | 12.4% | Never reached the right page |
| Execution failure | 58.7% | Right page, wrong local action |
| Step budget exhausted | 9.1% | Ran out of steps |
| Annotation/environment error | 19.8% | Outside the agent's control |
| Recall@30 | >95% | The answer is among candidates |
| Top-1 accuracy | 22.97–63.83% | Taking the first hit is unreliable |
| Selector accuracy | 75.82–96.72% | Choosing among candidates is much steadier |
| Graph build cost | 2.1–316.8 min/site | One-off, reusable |

<figure>
<img src="/images/posts/web-automation-interaction-graph/en/fig1-failure-decomposition.png" alt="Decomposition of failed WebNavigator tasks by source">
<figcaption>Figure 1　Decomposition of failed WebNavigator tasks (X. Zhang et al., 2026)
<p>Execution failures account for 58.7%, retrieval/navigation for 12.4%, annotation/environment errors for 19.8% (outside the agent's control), and step-budget exhaustion for 9.1%. Metrics in Table 3.</p>
</figcaption>
<!-- fig-values: 12.4,58.7,9.1,19.8 -->
</figure>

Two readings matter. First, **navigation is no longer the main problem**: retrieval failure is only 12.4%, and graph construction turns navigation into a deterministic problem. Second, **execution failure is close to 60%**, and it agrees with independent process-level evaluations (Aghzal et al., 2026; Chung et al., 2026) — this is not one team's incidental observation.

## 7 Result 2: eight execution failure modes in local cases

Coding events from six portal families by mechanism yields eight failure modes. They are not mutually exclusive statistical categories but mechanisms that need different guards:

**Table 4　Mechanism mapping of local execution failures**

| # | Symptom | Mechanism | Literature counterpart | Guard |
|--:|:--|:--|:--|:--|
| 1 | Clicks a same-named "Save" inside `display:none` | Visibility / grounding error | Only explore elements new in the parent–child DOM diff (X. Zhang et al., 2026) | Candidate must satisfy `width>0 && height>0` and bind to its container |
| 2 | Item saved but page not, or vice versa | Missing action scope and precondition | Edges need scope and precondition (X. Zhang et al., 2026) | Declare item/section/global and ordering for every write |
| 3 | Long text reads as 0 chars; writing overwrites it | Observation before asynchronous refill | Incomplete harness observation (X. Zhang et al., 2026; Han, 2026) | Readiness predicate; abort on empty or a sharp length drop |
| 4 | Adding a row breaks every "nth element" locator | Element identity drift | BID invalidation / XPath structural fingerprint (X. Zhang et al., 2026) | Recompute the structural key before each action; ban `.first` |
| 5 | Element is inside an iframe and not found in the main document | State space partitioned by frames | Incomplete node coverage (X. Zhang et al., 2026) | Node id includes the frame path; enumerate frames first |
| 6 | A leftover dialog silently blocks the save | Unknown-state pollution | Actions require a known state (X. Zhang et al., 2026) | Precondition invariant: no visible modal before saving |
| 7 | After submission the snapshot freezes; editing saved information changes nothing | Irreversibility and transaction boundary | Block list + human-in-the-loop (X. Zhang et al., 2026; Y. Zhang et al., 2026a) | Finalise before submission; require human confirmation |
| 8 | "Direction" may mean a programme or a research topic | Semantic grounding, not localisation | Form slot alignment is hard (Li et al., 2025; Gu et al., 2026) | Enumerate candidates and ask a human; do not free-generate |

Three cases carry the argument:

**The hidden duplicate.** One form had two "Save" buttons: a visible one and a template copy inside `display:none`. A selector that takes the first hit usually lands on the hidden copy, producing "saved successfully", duplicate records, and unchanged content. This is not a reasoning failure; the candidate set contains an invisible element. It is the engineering version of "recall, then select by visibility".

**Three save scopes.** The form saved at item, section, and page level; item-level save submits only that item, page-level save submits everything. Reverse the order and the UI reports success while the item is never written. In graph terms, every edge must declare its scope and precondition; a graph that only says "click Save" yields legal paths with the wrong semantics.

**Reading an empty field.** Opening a long-text editor returned zero characters — not empty, just not yet refilled asynchronously. Appending at that moment overwrites the original text. The paper itself notes that observations may be captured before a page fully loads (X. Zhang et al., 2026); WebFovea's engineering conclusion is that actions must report their actual result rather than assume success (Han, 2026). Only a readiness predicate and an abort policy fix this; a larger model does not.

## 8 Discussion

### 8.1 Three bottlenecks; model scale touches only one

- **Topological blindness**: no global site structure, so the agent explores by trial and error. An offline graph turns this into retrieval plus shortest path.
- **Grounding errors**: the target is seen but the wrong element or state is chosen. Visibility, identity, and container constraints are the engineering fix.
- **Missing transactions**: the action ran, but the postcondition cannot be confirmed, or an irreversible action has already taken effect. Read-back, scope, and a human gate are the engineering fix.

Model scale improves local reasoning but does not change whether observations are complete, identities stable, or submissions reversible. **Attributing execution failure to "the model is too small" mistakes an observability problem for a reasoning problem.**

### 8.2 Verification asymmetry: generate less, select more

WebNavigator's numbers suggest a transferable structure: candidate recall above 95%, top-1 accuracy only 23–64%, selection from candidates 76–97%, and an 8B selector approaching GPT-4o (X. Zhang et al., 2026). **Verification is easier than generation**; turning open-ended generation into discrimination over a finite candidate set is a cheap reliability win.

The engineering counterpart is "recall widely, then select by visibility and container", plus read-back after writes: read-back is a discrimination problem, not a generation problem.

### 8.3 The benchmark gap: forms and transactions still lack a metric

FormFactory reports click success below 10% and end-to-end completion below 2% on forms with many fields (Li et al., 2025); ClawBench moves evaluation onto live platforms and intercepts the final submission (Y. Zhang et al., 2026a). Yet no public benchmark covers the full task of **multi-page form + attachments + submission freeze**, nor systematically measures whether a save persisted, whether the snapshot stayed consistent, or whether an error could be rolled back. This is exactly what the local cases can illustrate but cannot replace.

## 9 Engineering criteria

**Table 5　Five rules, mechanisms, and evidence**

| Rule | Targeted mechanism | Evidence |
|:--|:--|:--|
| Readiness from DOM facts, not sleeps | Incomplete observation, async refill | Paper's own harness limitation (X. Zhang et al., 2026); action results in WebFovea (Han, 2026) |
| Separate recall from selection | Grounding errors, hidden duplicates | Recall@30 >95% vs top-1 23–64% (X. Zhang et al., 2026) |
| Every write carries scope, precondition, read-back | Scope errors, silent failures | Execution dominates failures (Aghzal et al., 2026; Chung et al., 2026) |
| Block dangerous actions; require human confirmation | Irreversible submission, deceptive UI | Block list (X. Zhang et al., 2026); terminal interception (Y. Zhang et al., 2026a) |
| Build the graph once, reuse it | Topological blindness, repeated exploration | 2–317 min/site, zero tokens (X. Zhang et al., 2026) |

In one sentence: **define the state before the action; a save you have not read back is not a save.**

## 10 Threats to validity and scope

1. **Construct validity**: the article reports failure *types*, not failure *rates*. Cases were not uniformly instrumented and session lengths and task counts are not comparable; any percentage would manufacture false precision.
2. **Internal validity**: no control group and no randomisation. The rules are products of engineering iteration; an improvement after a change cannot be attributed to one rule alone.
3. **External validity**: cases concentrate on Chinese recruitment portals and desktop browsers, with UI frameworks including Ant Design, Element Plus, Phoenix, and layui. Results may not transfer across industries, frameworks, or mobile.
4. **Conclusion validity**: a single coder, with evidence from retrospective notes and screenshots, so recall bias is possible; platform redesigns invalidate old conclusions and require re-verification.
5. **Literature validity**: arXiv only, single reviewer, several preprints; ACM, IEEE, and CNKI are not covered, so industry reports may be missed.
6. **Method scope**: canvas-rendered pages expose no parseable structure; the interaction graph solves "where to act", not "what to enter"; graph cost is not worthwhile for low-frequency tasks.

## 11 Conclusion

The focus of web-agent research is shifting from "can it find the page" to "can it do the right thing once there". Navigation now has a deterministic solution — external structure, retrieval, pathfinding. Execution is still prompt engineering and folklore, without benchmarks or transactional semantics. For practice, the reliable route is: **externalise environment knowledge into a checkable structure, turn every write into a transaction that can be read back, and hand irreversible actions back to a human.** The cases and the scan support this route, but they cannot replace a controlled benchmark — that remains open.

## References

- Aghzal, M., Stein, G. J., & Yao, Z. (2026). *Why do LLM-based web agents fail? A hierarchical planning perspective*. ACL 2026. https://arxiv.org/abs/2603.14248
- Chung, J., Byun, J., Vineet, V., & Kim, S. J. (2026). *Where did it go wrong? Process-level evaluation of web agents with semantic state tracking*. COLM 2026. https://arxiv.org/abs/2606.15673
- Dalmia, A., Midha, S., & Doshi, J. (2026). *FormBharo: Designing and evaluating a voice agent for conversational form filling in rural India*. arXiv. https://arxiv.org/abs/2608.06027
- Deng, X., Gu, Y., Zheng, B., et al. (2023). *Mind2Web: Towards a generalist agent for the web*. NeurIPS 2023 Datasets and Benchmarks. https://arxiv.org/abs/2306.06070
- Drouin, A., Gasse, M., Caccia, M., et al. (2024). *WorkArena: How capable are web agents at solving common knowledge work tasks?* ICML 2024. https://arxiv.org/abs/2403.07718
- Gu, L., Xiong, Y., Tang, Z., et al. (2026). *CRAFT: An agentic spreadsheet form filling system with template awareness*. arXiv. https://arxiv.org/abs/2610.04437
- Han, J. (2026). *WebFovea: When the model is right but the click is wrong — Reliable round trips for vision-based web agents on live websites* (Technical report). arXiv. https://arxiv.org/abs/2610.03036
- He, H., Yao, W., Ma, K., et al. (2024). *WebVoyager: Building an end-to-end web agent with large multimodal models*. ACL 2024. https://arxiv.org/abs/2401.13919
- Jang, L. K., Koh, J. Y., Fried, D., et al. (2026). *Odysseys: Benchmarking web agents on realistic long horizon tasks*. arXiv. https://arxiv.org/abs/2604.24964
- Li, B., Wang, Y., Fei, H., et al. (2025). *FormFactory: An interactive benchmarking suite for multimodal form-filling agents*. In Proceedings of the 33rd ACM International Conference on Multimedia (MM '25). https://doi.org/10.1145/3746027.3758285
- Wu, J., Yin, W., Jiang, Y., et al. (2025). *WebWalker: Benchmarking LLMs in web traversal*. ACL 2025. https://arxiv.org/abs/2501.07572
- Xue, T., Qi, W., Shi, T., et al. (2025). *An illusion of progress? Assessing the current state of web agents*. COLM 2025. https://arxiv.org/abs/2504.01382
- Yao, S., Zhao, J., Yu, D., et al. (2023). *ReAct: Synergizing reasoning and acting in language models*. ICLR 2023. https://arxiv.org/abs/2210.03629
- Yu, X., Peng, B., Vajipey, V., et al. (2025). *ExACT: Teaching AI agents to explore with reflective-MCTS and exploratory learning*. ICLR 2025. https://arxiv.org/abs/2410.02052
- Zhang, X., Han, Y., Qi, J., et al. (2026). *WebNavigator: Global web navigation via interaction graph retrieval*. NeurIPS 2026. https://arxiv.org/abs/2603.20366
- Zhang, Y., Ma, Z., Ma, Y., et al. (2025). *WebPilot: A versatile and autonomous multi-agent system for web task execution with strategic exploration*. AAAI 2025. https://arxiv.org/abs/2408.15978
- Zhang, Y., Wang, Y., Zhu, Y., et al. (2026a). *ClawBench: Can AI agents complete everyday online tasks?* arXiv. https://arxiv.org/abs/2604.08523
- Zhang, Y., Hua, Y., Wei, C., et al. (2026b). *Don't click that: Teaching web agents to resist deceptive interfaces*. ACL 2026. https://arxiv.org/abs/2605.09497
- Zhou, A., Yan, K., Shlapentokh-Rothman, M., et al. (2023). *Language agent tree search unifies reasoning, acting, and planning in language models*. arXiv. https://arxiv.org/abs/2310.04406
- Zhou, S., Xu, F. F., Zhu, H., et al. (2024). *WebArena: A realistic web environment for building autonomous agents*. ICLR 2024. https://arxiv.org/abs/2307.13854
