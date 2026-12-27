---
title: "What AI project management does to AI tasks: evidence from 828 local sessions"
slug: ai-project-management-effect
date: 2026-12-13T21:10:00+08:00
lastmod: 2026-12-17
tags: ["Knowledge Management", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/ai-project-management-effect.png
  hidden: true
  alt: ""
  caption: ""
summary: A 32-day observational study of 828 local Claude Code sessions, asking how rules, memory, verification gates and scheduled automation change the shape, failure modes and performance of AI tasks; includes a read-only standardization and reuse check with six dimensions and three fix-priority tiers.
---

> **Abstract**: Individual users do not run a PMO for their AI assistants, yet they already practise project management: rule files, cross-session memory, verification scripts and scheduled jobs. Using 828 Claude Code sessions recorded on one machine over 32 days, this article measures task scale, project attribution, script reuse and cost, then decomposes management into standardization actions and four layers: rules, memory, verification and automation. The observed effect is not a smarter model but a different task: work moves from one-shot Q&A to multi-session engineering, failures move from visible mistakes to silent stalls, and the performance bottleneck moves from prompts to context and task boundaries. Every number carries its definition and a reproduction command, and the limits of observational evidence are stated explicitly.
>
> **Keywords**: AI tasks; project management; context management; automation; silent failure

## 1 Introduction

My use of AI has quietly changed shape over the past two months. Early on it was question-and-answer. Now a single figure revision in a paper spans several days and several sessions; a site-maintenance job runs unattended in the background; one script gets called across a dozen different sessions. A task is no longer a conversation. It has inputs, intermediate artifacts, acceptance checks and leftover failures.

What is odd is that I never installed project-management software. Management exists in another form: a `CLAUDE.md` loaded into every session, a few hundred cross-session memory entries, a set of `healthcheck.py`-style scripts, and sixteen jobs registered with Windows Task Scheduler. These are not documents. They are **executable configuration**: they enter the model's context, block a script from running, or change the file system while nobody is watching.

So the question becomes: what measurable effect does this management have on the AI tasks themselves? Does it make work better, or merely tidier? This article is an observational study of local session transcripts. It counts what can be counted and is explicit about what cannot be proved.

The article proposes no new tool and does not evaluate model capability. It answers four questions: whether management changes task shape, whether it reduces rework, whether it changes failure modes, and where the largest marginal return lies. Naur (1985) described programming as building and maintaining a theory of a program; externalising that theory into rules and memory is what this article calls project management.

## 2 Questions and definitions

**Table 1　Research questions, criteria and conclusions**

| Question | Criterion | Conclusion |
|:---|:---|:---|
| Does management change the shape of AI tasks? | Session depth, project attribution, cross-session artifacts | Yes: 20.3% of sessions touch a project; project sessions run deeper (small sample) |
| Does it reduce rework? | Reuse-audit hits, correction signals, script reuse | Directionally yes, not causal: 3 explicit complaints across 196 sessions, all in one session |
| Does it change failure modes? | Silent-failure duration, checkpoint calls | Yes: visible errors move earlier; silent stalls become the main residual risk (one 5-day outage) |
| Where is the largest marginal return? | Context–latency–correction curve | Context and task boundaries: within a session, ≥300K is 2.45× slower than <150K; correction rate rises from 0.1% to 1.8% |

**2.1 Definitions.** One **session** is treated as one AI task unit, one assistant response as a step, one `tool_use` block as an action. The three are not one-to-one: a task may span sessions and a session may mix tasks, so session count is only an order-of-magnitude proxy.

**Project management** means four layers of executable configuration: rules (global and per-project `CLAUDE.md`), memory (cross-session entries), verification (self-check and delivery-audit scripts), and automation (scheduled jobs). **Effect** is measured by six indicators: scale and depth, project attribution, script reuse, rework signals, failure visibility, and performance/cost.

**2.2 Sample and biases.** The sample is **828 transcript files** under `~/.claude/projects/C--Users-yanghao/*.jsonl`, spanning **2026-11-12 to 2026-12-13 (32 days)**, from one user, one machine and one model (`deepseek-flash[1m]`). Five biases must be stated up front:

1. **Observational, not controlled.** Every contrast is a within-sample grouping; better-managed projects are also the more important ones, so selection bias is present.
2. **The window is not the full history.** Transcripts start on 11-12; earlier sessions were rotated out. The 32 days are not "all AI usage".
3. **Parallel sessions make durations non-additive.** Several sessions can run at once, so the sum of session spans (3,448 hours) far exceeds wall-clock time. This article does not use that number.
4. **Project attribution is conservative.** Attribution scans tool inputs for project paths; sessions that only discuss a project without touching files are not counted.
5. **Correction rate is a keyword proxy.** Only phrases such as "wrong", "mistake" or "redo" are caught; real corrections often carry no keyword. It is a lower bound and useful only as a trend.

**2.3 Data and reproduction.** All figures come from two read-only scripts whose raw output lives in `个人网站维护/data/`: `analyze_ai_task_history.py` (deduplicated by `message.id` and `tool_use.id`) and `analyze_ai_task_projects.py` (scans tool inputs for `Projects/<name>`). Cost comes from `cc_cny_peak.py --date 2026-11` and `--date 2026-12` (deduplicated by `message.id`, peak/off-peak pricing). Task count is read live from `Get-ScheduledTask -TaskPath '\个人自动化\'`; memory count from `ls memory/*.md | wc -l`.

## 3 A profile of local AI tasks

**Table 2　Task scale over 32 days (measured 2026-12-13)**

| Metric | Value | Definition |
|:---|--:|:---|
| Sessions | 828 | Transcript files, including the one writing this article |
| User inputs | 5,031 | Deduplicated by `uuid`, excluding `tool_result` |
| Assistant turns | 49,490 | Deduplicated by `message.id` |
| Tool calls | 50,042 | Deduplicated by `tool_use.id` |
| Output tokens | 34.74M | Sum of `usage.output_tokens` |
| Cache-read tokens | 14.10B | Sum of `usage.cache_read_input_tokens` |
| Spend | ¥732.8 | Nov + Dec 2026, peak/off-peak pricing |
| Cost per session | ¥0.89 | Total spend ÷ 828 |

That is 25.9 sessions per day on average (median 26, maximum 40). Each session averages 6.1 user inputs, 59.8 assistant turns and 60.4 tool calls. Put differently: **every user sentence triggers about ten tool calls**. User input is only 9% of the interaction; the rest is reading files, running commands and editing.

**Table 3　Tool distribution (top 10 of 50,042)**

| Tool | Calls | Share |
|:---|--:|--:|
| Bash | 28,977 | 57.9% |
| Read | 7,739 | 15.5% |
| Edit | 5,500 | 11.0% |
| Write | 3,260 | 6.5% |
| TickTick batch update | 1,322 | 2.6% |
| TickTick completed query | 1,198 | 2.4% |
| ToolSearch | 879 | 1.8% |
| TickTick batch add | 344 | 0.7% |
| Ask user | 214 | 0.4% |
| Monitor | 154 | 0.3% |

Bash, Read, Edit and Write together account for **90.9%**. That is both a strength and a limit: the main battlefield is the command line and the file system, and any task not expressible in those two actions falls outside this dataset.

<figure>
<img src="/images/posts/ai-project-management-effect/en/fig1-tool-share.png" alt="Share of tool calls for Bash, Read, Edit, Write and two TickTick tools">
<figcaption>Figure 1　Share of tool calls (top 6 of 50,042)
<p>Bash and Read account for 73.4%, and the top four tools for 90.9%. Other common tools: ToolSearch 879 (1.8%), TickTick batch add 344 (0.7%), ask user 214 (0.4%), Monitor 154 (0.3%). Full list in Table 3.</p>
</figcaption>
<!-- fig-values: 57.9,15.5,11.0,6.5,2.6,2.4 -->
</figure>

**3.1 Project attribution: only one session in five lands in a project.** Of 828 sessions, **168 (20.3%)** touched a `~/Projects/<project>` path through tool input; **54** touched two or more projects, with a maximum of 12 in one session. **38 of 55 projects** were touched. The top ten:

**Table 4　Projects touched by sessions (top 10)**

| Project folder | Sessions | Project `CLAUDE.md` |
|:---|--:|:---:|
| Schedule archiving automation | 94 | yes |
| Windows system maintenance | 22 | yes |
| personal-site | 22 | yes |
| Site maintenance workspace | 20 | yes |
| File-organising toolkit | 17 | yes |
| Reference-library maintenance | 13 | yes |
| claude-statusline | 11 | yes |
| Automation hub (junction) | 11 | no |
| Personal notes | 8 | no |
| Origin figure automation | 6 | yes |

**31 of the 38 touched projects have a project-level `CLAUDE.md` (81.6%)**, versus 4 of 17 untouched projects (23.5%). This must not be read as "writing rules attracts usage": the more plausible explanation is that important projects receive both rules and usage. It shows **managed projects and used projects overlap heavily** — correlation, not causation.

The more important finding is the other side: **nearly 80% of sessions never land in a project**. They are one-off cleanups, ad-hoc queries, single-file jobs. Management covers one fifth of activity. That is both its boundary and its sharpest question: is the other 80% genuinely unmanageable, or does it repeat forever because nobody manages it?

**3.2 Cost.** The 32 days cost **¥732.8** (Nov ¥443.4, Dec ¥289.4), **55.2% at weekday peak rates**; that is ¥22.9 per day, ¥0.89 per session, ¥0.15 per user input. Each assistant turn reads about **285K cached tokens** (14.10B ÷ 49,490), meaning most work happens above 200K context. Section 5 turns that into a problem.

## 4 What project management actually does: an action inventory and four layers

**4.1 Standardization actions: management is a set of checkable actions, not four nouns.** Management sounds like four abstract nouns, but on this machine it is a set of actions that land on files and commands. Table 5 lists the actions, Table 6 groups them into four layers, and the detailed practices (five-part skeleton, reuse ladder, file contracts) are in [Projects are not folder piles](/en/posts/2026/11/project-standardization-reuse-linkage/); here I record only the observable traces they left.

**Table 5　Standardization actions currently in force (measured 2026-12-13)**

| Action | Layer | Local trace |
|:---|:---|:---|
| Flat project tree + one entry each | Structure | 55 projects; one start-menu entry per project |
| Five-part skeleton | Rules / verification | 35 project `CLAUDE.md`; 17 self-check scripts |
| Naming convention | Rules | Papers numbered `id-object-topic`; all 22 article slugs in English |
| Scripts live with their project | Structure | Project `scripts/`; 198 unowned scripts in `~/scripts/` |
| Dry-run + manifest | Verification / rollback | Batch operations preview by default; 8 `*.tsv` manifests |
| Delete via recycle bin | Verification | `futils.recycle()` wrapper; mistakes are recoverable |
| One self-check command | Verification | `healthcheck` / `selftest` / `check_*` / `audit` |
| Data contract | Linkage | Fixed `data/*.json` fields; failures keep old values and exit non-zero |
| Memory write-back | Memory | 226 entries classified feedback / project / reference |
| Idempotence and throttling | Automation | 16 jobs; locks, `IgnoreNew`, script-level throttles |
| Single source of truth | Reuse | Stable one-off scripts are not migrated; the reference workspace only inspects |
| Session boundary | Rules | New task, new session; 200K performance / 500K safety lines |

Three of these actions matter most for a single AI task: a self-check command turns "done" into an exit code; naming and placement let the next session find a script by path; manifests and the recycle bin make batch operations reversible. The rest mainly lower long-term maintenance cost rather than changing any one task.

**Table 6　Implementation and evidence for the four layers**

| Layer | Local implementation (scale) | Effect on tasks | Evidence |
|:---|:---|:---|:---|
| Rules | Global + project `CLAUDE.md`, 436 lines / 35 files | Cold start, shared definitions | Project-session depth; 31/38 overlap |
| Memory | `memory/` index, 226 entries (86 feedback / 53 project / 86 reference / 1 workflow) | Do not repeat mistakes | 191 added Oct to 13 Dec |
| Verification | Self-check and audit scripts, 17 | Turn "done" into an executable verdict | Document audit: 351 calls / 19 sessions |
| Automation | Scheduled jobs, 16 | Unattended execution | 163 entries/week; a 5-day outage |

**4.2 Rules: externalise what the next session must know.** Rule files are not documentation for humans; they are context injected into every session. The global file has 436 lines; 35 project files total 6,554 lines, averaging 187 per project. Parnas (1972) framed modular decomposition as deciding which decisions to hide; project boundaries do the same here. Project rules hold only that project's definitions and criteria, shared rules move up to the global layer, and project rules win on conflict.

The only measurable signal points in one direction: sessions started inside project folders are much deeper. The eight `personal-site` sessions carried 401 user inputs (50.1 each); the four reference-library sessions carried 129 (32.3); the 770 sessions started from the home folder averaged 5.2. The difference is large, but the samples are eight and four, and project sessions also correspond to heavier tasks. **Depth cannot be attributed to rules.** What can be said is that rules make such depth possible: a new session does not have to be re-taught what the project is.

**4.3 Memory: an error ledger.** Of 226 entries, 86 are feedback (corrections and preferences), 53 project state, 86 references, 1 workflow. By `metadata.modified`, October added 76, November 73, and the first 13 days of December 42. Feedback entries are an **error ledger**: each corresponds to a real rework or correction, recorded so the next attempt checks before acting.

This is the mechanism worth emphasising: memory does not change model capability; it changes the **default action**, from "do it" to "check whether this went wrong before". Bainbridge (1983) observed that automation removes the operator's routine involvement and calls the human back only at the anomaly. Memory does the reverse: it puts anomaly experience at the start of the next task.

**4.4 Verification: replace "I think it is done" with "the command exited 0".** The machine has 17 `healthcheck` / `selftest` / `check_*` / `audit` scripts covering the site, the reference library, the AI environment, file organisation and Word delivery. The clearest reuse evidence is the Word delivery audit `docx_pdf_text_audit.py`: **351 calls across 19 distinct sessions**. A check invoked repeatedly is no longer a task script; it is part of the delivery process.

The layer's job is to **turn negative claims into executable checks**. "No text was lost", "no black backgrounds", "every link resolves" cannot be established by eyeballing a sample; they require a full scan and an exit code. The price is coverage: 17 scripts for 55 projects is about 30%. Projects without a check still rely on a human noticing failure.

**4.5 Automation: unattended, and unwatched.** Sixteen jobs cover site-data sync, diary archiving, project statistics, open-source and model tracking, and weekly maintenance. The effect is visible in one series: after automation went live, weeks 45–49 produced **144–165 countable entries per week** (165, 144, 165, 164, 163); weeks 40–44 produced 43, 80, 71, 61 and 103. This is first of all an **observability** gain — tasks are split, timed and written to a diary — not evidence that workload doubled.

The price is a new failure mode. From 2026-11-25 to 11-30, a home-directory cleanup recycled the Douban cookie, and the RSSHub host port fell inside a Windows reserved range. Two silent faults stacked, and the movie page stopped updating for **five days**. The page "looked fine"; only `rc=1` and `carry over` in the log gave it away. This is Bainbridge's (1983) irony: once routine operation is delegated, the human loses the routine cues that would reveal failure. The levels-of-automation model of Parasuraman et al. (2000) makes the same point — high automation without matching monitoring is more fragile than partial automation. For long jobs, the cheapest remedy is a progress signal rather than reading logs afterwards; see [Do not just wait for a long task to finish](/en/posts/2026/12/monitor-long-running-tasks/).

**4.6 Standardization and reuse check: turning conventions and reuse into a reviewable list.** Sections 4.1–4.5 describe what management *contains*; they do not answer whether it has drifted. So after a large change — or before handing a project to a fresh session — I send a project session the prompt "standardization and reuse check" and let it run a read-only review: no file changes, fixed report structure — scope (scripts, task registration script, configuration, data and report outputs, and the registered task, taken from `Get-ScheduledTask` ground truth), overall assessment, what is already right, a prioritized issue list, and a reuse summary. The issue list is ordered by fix priority rather than by module: High for behavioural defects that are wrong now, Medium for refactorings that make reuse and relocation more expensive, Low for documentation and detail.

**Table 7　Six dimensions of the standardization and reuse check (measured 2026-12-17)**

| Dimension | What to look at | Typical smell |
|:--|:--|:--|
| Paths and config | Paths derived from the script location; config-driven | Hard-coded absolute path with a user name |
| Task registration | Registration script matches the live task | Script says `python.exe`, task runs `pythonw.exe` |
| Data safety | Dry-run by default, atomic writes, rotating backups | A debug flag overwrites the production snapshot |
| Failure visibility | Alerts reach a log when nobody is watching | A callee's `print` goes to devnull |
| Single source | One implementation per constant or capability | Two `gh` wrappers with different retry rules |
| Testable seams | Fetch and render injectable; render is pure | A render function also writes config |

In one observed run (2026-12-17, a GitHub tracker with three Python scripts and one registration script), the four High items fell into four failure classes: the registration script named `python.exe` while the live task ran `pythonw.exe`, with the root path hard-coded; `--only` without `--no-write` wrote a single-project report into production snapshots and the delta baseline; one `gh` wrapper retried three times and the other did not; alerts printed by callee modules vanished under the scheduler. The fix order was behavioural defects first, then reuse refactoring: every High item got a small offline test (temporary-directory checks for retry counts, no-retry on 404 and alert injection, plus `md5sum` before and after a dry run to prove production files were untouched), and one `common.py` then absorbed the `gh` call, path constants, atomic write and run lock, at which point in-project duplication became a single source of truth for the first time. The check extends Section 7's "a rule must come with a criterion command" from rules to standardization and reuse: the value of the report is not the overall assessment but the two lists — the prioritized fix list, and "reusable units / obstacles / relocation cost"; Medium and Low items left unfixed are marked "known, deliberately deferred".

## 5 Effects: which indicators actually moved

**5.1 Performance: context is the largest management lever.** A 2026-12-04 article on this site, [When should you compact?](/en/posts/2026/12/when-to-compact/), used 798 sessions and 44,402 turns over 90 days to estimate the curve. Three rows matter here.

**Table 8　Context, latency and correction rate (90 days, measured locally)**

| Context | Median latency | User correction rate |
|:---|--:|--:|
| <100K | 2.3 s | 0.1% |
| 200–300K | 5.7 s | 0.6% |
| 500–700K | 10.1 s | 1.6% |
| ≥700K | 14.8 s | 1.8% |

The within-session paired comparison is stronger: in 46 sessions that contain both "<150K, ≥10 turns" and "≥300K, ≥10 turns", median latency in the latter is **2.45×** the former, with 38 of 46 above 1.5×. Correction rate rises from 0.1% to 1.8%, but there are only 27 correction events in the whole sample; it is directional evidence. Tool-error rates stay flat (2.2–3.2%), so long context does not make tools dumber; it lets **stale information interfere with current judgement**.

The implication for management is direct: **the highest-leverage action is not prompt wording but task boundaries**. Starting a new session for a new task, compacting at task boundaries, and writing intermediate artifacts to files instead of leaving them in the conversation are all project management, not prompt engineering. Anthropic (2025b), Liu et al. (2023) and Hong et al. (2025) converge from engineering and empirical sides: longer context spreads attention, and degradation is continuous rather than a cliff. Sixteen of the 17 compactions on this machine happened above 545K (13 above 860K), leaving only 12–20K behind — the old "keep the long session" habit compacted at the moment the model was least able to summarise well.

**5.2 Reuse: scripts are management sediment.** Table 9 lists the most-reused scripts. The criterion is not total calls but **distinct sessions**: high calls with few sessions is a one-off batch; high calls across many sessions is an institution.

**Table 9　Cross-session script reuse (top 6)**

| Script | Calls | Sessions |
|:---|--:|--:|
| `docx_pdf_text_audit.py` (Word delivery text audit) | 351 | 19 |
| `ds_search.py` (search API wrapper) | 202 | 23 |
| `zotero_query.py` (reference-library query) | 189 | 11 |
| `check_x_updates.py` (X patrol) | 148 | 13 |
| `check_weibo_updates.py` (Weibo patrol) | 127 | 13 |
| `recent_releases.py` (media charts) | 126 | 4 |

Contrast `export_pdf_temp_20261030.py`: 254 calls but only 4 sessions — one large export, not reuse. **The denominator of reuse is independent tasks, not call count.** Without that distinction, "ran a lot" is easily mistaken for "accumulated well".

**5.3 Rework signals: lower bound only.** A reuse-audit script launched on 2026-12-12 scans for explicit user dissatisfaction about not reusing prior work. In a 7-day window it scanned **196 sessions, found 3 hits, all in one session**; the 30-day window scanned 846 sessions with the same 3 hits. Most sessions therefore contain no explicit "we already did this" complaint, but keyword matching only catches explicit language, so the true rework rate is higher. With only two audit runs, **no downward trend can be claimed**.

**5.4 Cost: long context is expensive in time, not money.** The ¥732.8 over 32 days is the visible cost; the cost of management itself (6,554 lines of rules, 226 memories, 16 jobs) is not separately priced and can only be amortised across 828 sessions. The marginal cost of long context is low — DeepSeek's cache-hit price is 1/50 of a miss, and the measured hit rate stays above 99%. What is expensive is waiting: over 90 days, ≥300K turns are 41% of turns but **65% of total waiting time**, and the top 10 sessions account for 54.5% of all waiting. Saving money is not a reason to compact; saving time and avoiding rework are.

## 6 Three management intensities

**Table 10　Three management intensities (local observation, not a controlled experiment)**

| Dimension | A: no project layer | B: rules + memory | C: plus verification + automation |
|:---|:---|:---|:---|
| Cold start | Re-explain every time | Read rules and memory | Read rules, run self-checks |
| Reuse | Copy or rewrite | Old scripts are findable | Multi-session calls, stable interface |
| Failure visibility | Visible in-session errors | Some errors move earlier | Silent stalls become the main residual risk |
| Maintenance cost | Low | Medium | High: rule drift, zombie jobs, expired credentials |
| New failure mode | Forgetting, duplication | Retrieval misses, stale rules | Silent automation stalls, dependency complexity |

Combining Table 10 with the previous sections yields a modest conclusion: the return on management is **not monotonic**. The concrete A-to-B practices — standardization, the reuse ladder and file contracts — are described in [Projects are not folder piles](/en/posts/2026/11/project-standardization-reuse-linkage/). A to B mainly buys "inheritable"; B to C mainly buys "unattended". C simultaneously introduces maintenance burden and new failure modes. "Unattended" also rests on an implicit precondition: when nobody is there to answer, the permission gate must be able to return a verdict on its own — measured on this machine over 34 days and 33,569 classifier decisions in [Why auto mode needs a local classifier](/en/posts/2026/12/local-classifier-necessity/). Sculley et al. (2015) called the analogous accumulation in ML systems hidden technical debt — data dependencies, glue code, pipeline configuration. The rules, memories and job definitions here are the same kind of debt with a different object.

Observational data cannot prove causation, but it can yield testable predictions. If the mechanism is real, three should hold in later data:

1. **P1**: after strictly starting a new session for each new task, the share of ≥300K turns should fall clearly below today's 41%, and the correction rate should follow.
2. **P2**: projects with verification scripts should show lower rework signals than those without — which requires planting the same check in both groups.
3. **P3**: adding heartbeats and watchdogs to automation should shorten mean time to detect silent failure; without them, stall duration should be proportional to how often a human happens to open the page.

## 7 Criteria

Compressed into reusable rules, there are six:

1. **Project criterion**: create a project only if the task spans two sessions or days and has a deliverable or reusable artifact; one-off work does not get one.
2. **Rule criterion**: a project `CLAUDE.md` records only what the next session must know; **every rule needs a criterion command**. Without a command it is a preference, not a rule.
3. **Reuse criterion**: promote from copy to shared library or standalone tool only when a second consumer appears and the interface is stable; stable one-off scripts are not migrated.
4. **Verification criterion**: completion must be computed by a script; negative claims need full scans; alpha images need white-background compositing; silent failure needs a heartbeat or timestamp fallback.
5. **Automation criterion**: a job without a heartbeat and observable output is not automation; a log timestamp is the only credible proof that it is alive.
6. **Session criterion**: new task, new session; 200K is the performance line, 500K the safety line; compact at task boundaries, not when the model is least able to summarise. Anthropic's (2025a) official best-practices guidance also lists "new task, new session" first.

One stop-loss rule: **delete any management artifact that no task has used for 30 days and that is not a safety net.** Rules and jobs drift; unmaintained management turns from asset into noise.

## 8 Limits and open questions

The scope is narrower than the title suggests:

1. **One person, one machine, one model.** The 828 sessions come from one user, one Windows machine and one DeepSeek model. Change any of the three and the numbers change, though the mechanism may not.
2. **A 32-day window, not a full history.** Transcripts begin on 2026-11-12; earlier sessions are absent. "828" is a file count within the window, not a lifetime total.
3. **Observational evidence.** Project attribution, session depth and reuse all carry selection bias; there is no randomisation and no counterfactual replay. Every "effect" should be read as "consistent with", not "caused by".
4. **Proxy metrics.** Correction rate uses keywords, the reuse audit uses explicit complaints, project attribution uses path strings; all three undercount.
5. **Cost is an estimate.** ¥732.8 is deduplicated by `message.id` and priced by peak/off-peak rates; it excludes per-call search and scraping tools, electricity and hardware depreciation.
6. **Parallel sessions.** Several sessions run at once, so spans cannot be added; only within-session comparisons are used.

At least four questions remain open: where the marginal return on management turns negative; whether 226 memories have crossed the point where keyword retrieval starts to miss; how to measure the silent-failure rate of automation over time; and whether "only one session in five lands in a project" reflects the true structure of work or insufficient management coverage. The next round of data should answer them.

## 9 Conclusion

Returning to the title: **the effect of AI project management on AI tasks is not a smarter model, but a different way for tasks to be organised, accepted and observed.**

It turns tasks from one-shot Q&A into cross-session engineering — 20.3% of sessions already land in projects, and scripts are reused across a dozen sessions. It pushes failure from "wrong answer" toward "silent stall" — checkpoints move visible errors earlier, while automation hands new blind spots to unattended nights. It moves the performance bottleneck from prompts to context and task boundaries — within a session, ≥300K is 2.45× slower than <150K, and the correction rate rises from 0.1% to 1.8%.

If only one conclusion survives: **the thing most worth managing is not the prompt but the boundary of the task.** When to start a new session, what counts as done, and who notices when it fails — these three decide whether an AI task is a one-off answer or an accountable execution.

## References

- Anthropic. (2025a). *Claude Code: Best practices for agentic coding*. https://www.anthropic.com/engineering/claude-code-best-practices
- Anthropic. (2025b). *Effective context engineering for AI agents*. https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Bainbridge, L. (1983). Ironies of automation. *Automatica, 19*(6), 775–779. https://doi.org/10.1016/0005-1098(83)90046-8
- Hong, K., Troynikov, A., & Huber, J. (2025). *Context rot: How increasing input tokens impacts LLM performance*. Chroma. https://research.trychroma.com/context-rot
- Liu, N. F., Lin, K., Hewitt, J., Paranjape, A., Bevilacqua, M., Petroni, F., & Liang, P. (2023). *Lost in the middle: How language models use long contexts*. arXiv. https://arxiv.org/abs/2307.03172
- Naur, P. (1985). Programming as theory building. *Microprocessing and Microprogramming, 15*(5), 253–261.
- Parasuraman, R., Sheridan, T. B., & Wickens, C. D. (2000). A model for types and levels of human interaction with automation. *IEEE Transactions on Systems, Man, and Cybernetics – Part A, 30*(3), 286–297. https://doi.org/10.1109/3468.844354
- Parnas, D. L. (1972). On the criteria to be used in decomposing systems into modules. *Communications of the ACM, 15*(12), 1053–1058. https://doi.org/10.1145/361598.361623
- Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., Chaudhary, V., Young, M., Crespo, J.-F., & Dennison, D. (2015). Hidden technical debt in machine learning systems. In *Advances in Neural Information Processing Systems 28* (pp. 2503–2511).
