---
title: Why AI web agents fail on the last mile
slug: web-automation-interaction-graph
date: 2026-11-30T11:40:00+08:00
lastmod: 2026-12-09
tags: ["AI Agents", "Web Automation", "Browser"]
categories: ["Tools"]
cover:
  image: /images/covers/en/web-automation-interaction-graph.png
  hidden: true
  alt: ""
  caption: ""
summary: When an agent drives a browser, the problem is usually blamed on the model. A recent paper splits it in two — finding the right page accounts for 12% of failures, executing on it for 59%. The first half can become a retrieval problem; the second half is still about state and verification.
---

> **Abstract**: When an agent drives a browser, failures are usually blamed on the model. This article applies the WebNavigator paper's interaction-graph framework, which separates finding a page from acting on it: offline graph construction turns navigation into retrieval, and of the reported failures only 12.4% are retrieval errors while 58.7% are execution errors. Drawing on four failures I hit automating enterprise forms — hidden duplicates, multi-level saves, asynchronous refills, and index drift — I generalise five transferable rules: readiness predicates, separating recall from selection, read-back verification on every write, blocking irreversible actions, and reusing a graph built once. The conclusion is that the hard part is not navigation but execution, and execution depends on state predicates and read-back verification.
>
> **Keywords**: web automation; AI agents; interaction graph; readiness predicate; read-back verification

## 1 Introduction

Making a program operate a web page is an old problem that LLMs have recently revived. Starting from one concrete research framework and my own failures on application forms, this article asks where the bottleneck actually sits.

## 2 Four questions first

Discussions of this topic tend to stall at "is the model good enough". Split the question first:

**Table 1　Four questions this post answers**

| # | Question | Test | Section |
|:--|:--|:--|:--|
| Q1 | Where do failures actually happen? | Share of retrieval vs execution errors | §3 |
| Q2 | Can navigation be made simpler? | Build the graph offline, turn navigation into retrieval | §4 |
| Q3 | What do the competing routes cost? | Search / structure / process evaluation | §5 |
| Q4 | What rules transfer to my own work? | Four failures mapped to five rules | §6–§7 |

The first two ask where the bottleneck is and how to route around it; the last two ask what others chose and what I can take away. The rule of thumb is in §8; scope is in §9.

## 3 Three symptoms and two ledgers

Whether it is a classic RPA script or an LLM agent, automating a web page tends to fail in one of three ways: **it cannot find** an element that is clearly on screen, **it clicks the wrong copy** of a same-named control, or **the save silently does not stick** — success toast, empty record.

The intuitive explanation is "the model is not smart enough". The WebNavigator paper (Zhang et al., 2026) offers a different split: **separate finding the page from acting on it.**

Two definitions first:

- **Navigation (retrieval)**: getting from the current page to the target page.
- **Execution**: performing an action on the target page and confirming that state actually changed.

Every failure share below is classified into these two buckets; readiness predicates and read-back verification both live in the execution bucket.

## 4 What the paper does: build the graph offline

The authors (Zhang et al., 2026) name the underlying condition *topological blindness*: the agent sees only the current screen and has no idea of the site's global structure, so it explores by trial and error.

Their fix is to crawl the site once and build an **interaction graph** — nodes are page states (screenshot + DOM + accessibility tree), edges are "performing action *a* in state A leads to state B". The graph is built entirely by rules, at **zero token cost**, and only explores *newly emerged* interactive elements from the DOM diff between a page and its parent. At inference time, navigation becomes three steps: retrieve candidate pages, let a multimodal model pick one, then compute the shortest path and teleport there. The agent only sees six actions; cross-site switching is folded into a single `navigate(domain, query)`.

The numbers are blunt: 72.9% success on multi-site tasks, and of the failures, **retrieval accounts for 12.4% while execution accounts for 58.7%** — the agent reached the right page and still filled it in wrong.

## 5 How the three routes compare

The literature runs in three strands: **online search**, **externalized structure**, and **process-level execution evaluation**. They are not substitutes; each answers a different question.

**Table 2　Trade-offs of the three routes**

| Route (representative work) | What it solves | Cost / limit |
|:--|:--|:--|
| Online search (MCTS, reflection) | Adapts to unseen sites | Slow; offline scores overstate |
| Structure (WebWalker, WebNavigator) | Navigation becomes retrieval | 2–317 min/site; redesigns need patching |
| Process evaluation (hierarchical analysis, WebStep) | Locates the execution bottleneck | Diagnoses only; no policy |

Benchmarks belong in the comparison too: WebArena set the reproducible standard, WorkArena moved it into enterprise software (Drouin et al., 2024), and Online-Mind2Web then showed across 136 live sites that offline scores overstate real capability — an "illusion of progress" (Xue et al., 2025).

WebNavigator sits on the "structure" side, and its self-reported execution share agrees with independent process-level evaluations (Aghzal et al., 2026; Chung et al., 2026) — **low-level execution is the dominant bottleneck.** That also explains why simply switching to a bigger model often turns "cannot find" into "clicks the wrong thing".

## 6 My failures, mapped

Every pitfall I hit automating a large enterprise form fits a section of that paper.

**The hidden duplicate.** One form had two "Save" buttons: a visible one, and a template copy inside `display:none`. Selector-based clicking hit the hidden copy, producing "saved successfully", duplicate records, and unchanged content. The paper (Zhang et al., 2026) only acts on elements new in the parent-child DOM diff — the hidden copy is inherited from the parent and never becomes a candidate.

**Three save scopes.** The form saved at item level, section level, and page level. Save in the wrong order and the UI reports success while nothing is written. In graph terms, every edge needs a **scope** and a **precondition**.

**Reading an empty field.** A long-text editor returned zero characters — not empty, just not yet filled asynchronously. The paper itself lists this limitation: observations may be captured before a page has fully loaded. It is a readiness problem, not an intelligence problem.

**Drifting indices.** Adding one row invalidated every positional selector. The paper grounds elements by their XPath, and hashes structure so any DOM change is simply a new node.

## 7 Five transferable rules

Independent of any particular site:

1. **Define readiness with DOM facts, not sleeps** — an element exists and has non-zero size, or the DOM diff shows a new interactive element.
2. **Separate recall from selection.** Retrieve candidates widely (print visibility, coordinates, container), then choose. In the paper, recall@30 exceeds 95% while top-1 accuracy is only 23–64%; picking the first hit is the common mistake.
3. **Every write action carries scope, preconditions, and read-back.** Reload the page or read the API after saving; a save without verification is not a save.
4. **Block irreversible actions** — delete, submit, pay — during exploration, and require human confirmation at execution. This is the paper's block list and human-in-the-loop, in practice.
5. **Build the map once, reuse it.** Graph construction takes 2–317 minutes per site but is deterministic and reusable. Worth it for recurring workflows, not for one-off tasks.

## 8 Rule of thumb

**Define state first; never trust a save you have not read back.** The hard part of web automation is not navigation but execution, and execution is about readiness predicates and verification — not a bigger model.

## 9 Limits and open questions

The method has a clear failure zone:

1. **Canvas-rendered pages expose no parseable structure.** Neither the interaction graph nor DOM predicates apply; the fallback is coordinate clicking or a vision model.
2. **It solves "where to act", not "what to enter".** Field semantics — whether "direction" means a programme name or a research topic — remain human work.
3. **The paper's numbers were not reproduced here.** 72.9%, 12.4% and 58.7% come from its evaluation environment; I only mapped my experience qualitatively and did not run the same benchmark.
4. **Graph cost and freshness.** 2–317 minutes per site is not worth it for low-frequency tasks, and after a site redesign the old nodes and edges go stale and need patching.
5. **Offline scores overstate real capability** (Xue et al., 2025). Validate on live sites before deployment; a benchmark score alone is not enough.

## References

- Aghzal, M., Stein, G. J., & Yao, Z. (2026). *Why do LLM-based web agents fail? A hierarchical planning perspective*. ACL 2026. https://arxiv.org/abs/2603.14248
- Chung, J., Byun, J., Vineet, V., & Kim, S. J. (2026). *Where did it go wrong? Process-level evaluation of web agents with semantic state tracking*. COLM 2026. https://arxiv.org/abs/2606.15673
- Drouin, A., Gasse, M., Caccia, M., Laradji, I. H., Del Verme, M., Marty, T., Boisvert, L., Thakkar, M., Cappart, Q., Vázquez, D., Chapados, N., & Lacoste, A. (2024). *WorkArena: How capable are web agents at solving common knowledge work tasks?* ICML 2024. https://arxiv.org/abs/2403.07718
- Wu, J., Yin, W., Jiang, Y., Wang, Z., Xi, Z., Fang, R., Zhang, L., He, Y., Zhou, D., Xie, P., & Huang, F. (2025). *WebWalker: Benchmarking LLMs in web traversal*. ACL 2025. https://arxiv.org/abs/2501.07572
- Xue, T., Qi, W., Shi, T., Song, C. H., Gou, B., Song, D., Sun, H., & Su, Y. (2025). *An illusion of progress? Assessing the current state of web agents*. COLM 2025. https://arxiv.org/abs/2504.01382
- Zhang, X., Han, Y., Qi, J., Liu, X., Meng, K., Xie, M., Wu, Z., & Dai, X. (2026). *WebNavigator: Global web navigation via interaction graph retrieval*. arXiv. https://arxiv.org/abs/2603.20366
