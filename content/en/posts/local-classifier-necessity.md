---
title: "Why Auto Mode Needs a Local Classifier: 33,569 Decisions over 34 Days"
slug: local-classifier-necessity
date: 2026-12-15T13:30:00+08:00
lastmod: 2026-12-30
tags: ["Claude Code", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/local-classifier-necessity.png
  hidden: true
  alt: ""
  caption: ""
summary: This machine reaches Claude Code through a DeepSeek gateway, where the server-side safety check is unavailable and auto mode runs on the built-in classifier enabled by CLAUDE_CODE_AUTO_MODE_SERVER=0. Across 34 days and 53,599 permission decisions, that classifier resolved 33,569 (62.6%). This article compares the three paths left without it—deny on no verdict, manual approval, or bypass—and concludes that efficiency, continuity and autonomy cannot all be preserved; the built-in check is scheduled to end on 2027-02-16.
---

> **Abstract**: Before Claude Code's auto mode runs a command or edits a file, a classifier decides whether the action is safe. This machine accesses Claude Code through a DeepSeek gateway, where the server-side review is unavailable, so auto mode depends on the client-side built-in classifier switched on by `CLAUDE_CODE_AUTO_MODE_SERVER=0`. Over 34 days and 53,599 permission decisions, the classifier handled 33,569 (62.6%) and covered 90.6% of Bash calls; it blocked 36 actions and could not decide 19 times because the model timed out. Comparing the three alternatives without it, the article argues that denial on no verdict breaks continuity, manual approval restores roughly 987 daily confirmations, and bypass discards the gate entirely. The built-in check ends by 2027-02-16.
>
> **Keywords**: auto mode; local classifier; permission gate; unattended operation; Claude Code

## 1 Introduction

Under the default permission mode, every file write and shell command waits for a human click. Auto mode substitutes another model for that person: a classifier reviews each action before it runs, lets safe actions through, and blocks risky ones with a reason sent back to the model (Anthropic, 2026b). Since v2.1.283 (for sessions on third-party providers or with telemetry off) and v2.1.284 (for every plan and provider), interactive sessions without a configured permission mode start in auto mode (Anthropic, 2026c).

On a machine connected directly to the Anthropic API this mechanism is invisible. Mine is not: it reaches Claude Code through DeepSeek's Anthropic-compatible gateway with telemetry disabled. The server-side review cannot get through, so auto mode works only because the client sends its own classifier requests through the built-in classifier, enabled by `CLAUDE_CODE_AUTO_MODE_SERVER=0` (Anthropic, 2026a). It is easy to overlook, yet it sits in front of almost every action with side effects.

That raises a counterfactual worth answering seriously: **without a local classifier, can efficiency, continuity and unattended automation all still hold?** This is not a hypothetical exercise. On 2026-11-08 a version upgrade moved the safety check to the server; auto mode on this machine refused every write and command for the rest of that day, and the only fix was to roll the version back. On 2026-12-14, upgrading to 2.1.346 brought a runtime warning, and strings in the binary set a date: the built-in safety check ends by 2027-02-16. The local classifier has both failed once and received an expiry date.

This article answers the question with 34 days of local Claude Code transcripts: it quantifies how much work the classifier actually carries, compares the three paths that remain without it, and ends with reusable criteria and limits. A broader portrait of sessions and jobs on this machine is in [What AI project management does to AI tasks](/en/posts/2026/12/ai-project-management-effect/).

## 2 Questions and definitions

**Table 1　Four questions this article answers**

| Question | Criterion | Answer |
|:--|:--|:--|
| What paths remain without the local classifier? | Official mechanism and failure direction | Deny on no verdict, manual approval, bypass |
| How much work does it actually carry? | Permission decisions in 34 days of transcripts | 62.6% of decisions, 90.6% of Bash |
| How much efficiency, continuity and autonomy is lost? | Past incidents and hourly distribution | Actions refused or wait for a human; about 987 daily confirmations |
| What are its own costs and limits? | Latency, timeouts, retirement date | One extra model round trip; not offline; ends by 2027-02-16 |

**2.1 Definitions.** A **permission decision** is a tool-result record in a transcript carrying a `permissionDecision` field, which records who allowed or refused the call: `reasonType=classifier` means the built-in classifier; `mode`, `rule`, `subcommandResults` and `none` mean a permission mode, a command-line rule, or the read-only allowlist. "Local classifier" throughout means the former, the built-in path in which the Claude Code client sends its own classifier requests. It is **not** an offline model: a debug log from 2026-12-15 shows the request going out as `source=side_query` to the configured API endpoint with the model `deepseek-flash[1m]`. For where that model sits among the seven labs' frontiers, see [Reading AI model progress](/en/posts/2026/12/ai-model-progress-tracker/).

**Server-side review** is the other path: the review travels inside the session's own model requests and Anthropic's server returns verdicts in `safeguard_results`; if a gateway cannot forward the request field or the response field, no verdict arrives (Anthropic, 2026a).

The three criteria are defined by what can be observed. **Efficiency** is the extra wait per action plus the number of times a human must step in. **Continuity** is whether work spanning hours or night-time hours proceeds without interruption. **Autonomy** is the share of actions that need no attendant, and whether non-interactive runs can finish.

**2.2 Data and sample.** The data are **865 transcript files** under `~/.claude/projects/C--Users-<user>/`, covering **2026-11-12 through 2026-12-15 (34 days)**, with **53,885 tool calls** and **53,599 permission decisions**. The read-only script `个人网站维护/scripts/analyze_classifier_decisions.py` produced them; the outputs live in `data/classifier_decisions_stats.{json,md}` in the same workspace. The snapshot was taken at 13:49 on 2026-12-15 and can be regenerated under the same definitions.

Four biases must be stated. One user, one Windows machine, one model (`deepseek-flash[1m]`) and one gateway; observational counts rather than a controlled with/without comparison; transcripts start only on 11-12; and workload is counted in decisions, which is not the same as risk weight.

**2.3 Where the verdict sits.** The documented order is: allow/ask/deny rules first, then read-only actions and file edits inside the working directory are approved without review, and everything else goes to the classifier (Anthropic, 2026f). Read-only operations such as reading files or searching code therefore never call the classifier, which is why the failure message explicitly notes that read-only work is still available. The engineering post describes two stages: a single-token allow/block filter, followed by chain-of-thought reasoning only when the action is flagged (Anthropic, 2026e). In a probe on 2026-12-15, a `curl` command went through classifier stage `xml_s1` in 1,708 ms, with `permissionDecisionMs=1,715`; the upgrade probe the day before took 4,268 ms.

## 3 What the classifier actually carried

<figure>
<img src="/images/posts/local-classifier-necessity/en/fig1-classifier-by-tool.png" alt="Share of calls passing the classifier for Bash, Edit, Write and other tools">
<figcaption>Figure 1　Share of tool calls that pass through the classifier (34 days)
<p>Calls / classified calls: Bash 31,197 / 28,271; Edit 6,053 / 3,026; Write 3,590 / 1,845; other tools 13,045 / 427. Definitions as in Section 2.2.</p>
</figcaption>
<!-- fig-values: 90.6,50.0,51.4,3.3 -->
</figure>

The classifier made **33,569 decisions**, **62.6%** of all permission decisions, across **226 sessions on all 34 days**, averaging about 987 per day. The tool mix is concentrated: Bash accounts for 28,271 (84.2%), Edit and Write for 4,871 together (14.5%), and Monitor, web search and fetch, the ticketing tools and everything else for 427 (1.3%). The 90.6% classification rate on Bash shows that, in this workflow, the classifier is not an occasional safety prompt but the routine doorway for the command line.

Verdicts are sharply asymmetric: 33,514 approvals and 55 refusals. The 55 fall into two groups.

- **Thirty-six are genuine safety blocks**, reason code `classifier:auto-mode`, spanning 14 policy categories. The largest groups are interfering with running workloads (6), irreversible local destruction (4), weakening TLS or certificate verification (4) and disabling security settings (3), followed by credentials on the command line, materializing credentials, sending personal data out and unauthorized persistence (2 each), six single-category blocks and five uncategorized. Two telling examples: running a PowerShell script with `-ExecutionPolicy Bypass`, flagged as bypassing a safety gate; and inlining a live API token in a command-line argument, flagged as credential leakage. In both cases the classifier returned a concrete fix.
- **Nineteen are "no verdict" rather than "dangerous"**, reason code `classifier:auto-mode:unavailable`, spread over eight days, nine of them on 2026-12-14. The message is a model timeout: the classifier calls the configured model, so when the gateway or the model is overloaded it cannot answer, and the harness fails closed and blocks the action.

Thirty-six real blocks are only 0.11% of classifier decisions. The number looks small, yet those blocks are the only remaining checkpoint on side effects in an otherwise unattended pipeline. The nineteen timeouts show that "local" describes where the verdict is made, not which resources the reasoning depends on.

## 4 What remains without a local classifier

Remove the built-in classifier and three substitutes remain: let the server review and accept denials when no verdict arrives, fall back to manual approval, or skip the check entirely. Each breaks at least one of efficiency, continuity and autonomy.

**Table 2　Four permission paths compared**

| Path | Who decides | On no verdict | Unattended | Usable here |
|:--|:--|:--|:--|:--|
| Local classifier | Client asks current model | Action refused, retryable | Yes | Yes (`=0`) |
| Server review | Anthropic server | Refused, without asking | No | No: gateway drops it |
| Manual approval | The user | Waits at a prompt | No | Yes |
| Bypass | Nobody | Runs directly | Yes | Yes, with no gate |

**4.1 Deny on no verdict: continuity breaks first.** The documentation states that when the server gives no verdict for an action, Claude Code denies it rather than run it unreviewed (Anthropic, 2026f). The incident on 2026-11-08 followed exactly this rule. Version 2.1.319 moved the safety check to the server; the DeepSeek gateway did not forward the request and response fields needed for review, so every action requiring a check returned "was not run." Worse, because the settings held deny rules that only the automatic check could enforce, the harness would not hand the decision to a human and did not even prompt (Anthropic, 2026c). Between 12:05 and 12:11 that day, 13 refusals arrived in a row, with another outage at 12:20 and recovery at 12:45: reads and searches worked, while writes and commands stopped. The same evening I rolled back to 2.1.318 and saw `Allowed by auto mode` again in an interactive session; the next day I reinstalled 2.1.319 with `CLAUDE_CODE_AUTO_MODE_SERVER=0` to bring the built-in classifier back.

The damage goes beyond interactive sessions. From 2.1.337, a `claude -p` or SDK run in auto mode ends with `is_error: true` and exit code 1 when an action cannot be checked (Anthropic, 2026c): unattended scripted calls fail outright instead of degrading.

**4.2 Manual approval: autonomy collapses into confirmation.** Returning to the default mode puts a human click on every action the classifier used to decide. At the observed rate that means about 987 confirmations a day, and the classifier is just as active at night: 17.0% of decisions fall between 22:00 and 08:00, and 7.7% between 00:00 and 08:00.

<figure>
<img src="/images/posts/local-classifier-necessity/en/fig2-hourly-decisions.png" alt="Classifier decisions by hour of day (UTC+8)">
<figcaption>Figure 2　Classifier decisions by hour of day (UTC+8, n = 33,569)
<p>08:00–22:00 accounts for 27,876 decisions (83.0%); 22:00–08:00 for 5,693 (17.0%), of which 00:00–08:00 accounts for 2,587 (7.7%).</p>
</figcaption>
<!-- fig-values: 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,720,1026,272,135,101,62,57,214,878,1220,2672,3240,2482,1802,1656,2732,2701,1833,1142,1652,2143,1723,1525,1581 -->
</figure>

If those 5,693 night-time decisions required someone at the keyboard, long-running tasks would stop wherever a prompt appeared. Approval fatigue is one of the stated reasons auto mode exists (Anthropic, 2026b), and human-factors research has long treated excessive routine confirmation as a source of automation breakdown (Parasuraman & Riley, 1997). In efficiency terms, one human confirmation costs far more than the classifier's 1.7–4.3 s; in continuity terms, work cannot proceed while nobody is there.

**4.3 Bypass: efficiency and autonomy survive, the gate does not.** `bypassPermissions` runs every action directly without a classifier and does allow unattended work. The price is that none of the 36 real blocks would have happened: a live credential in a command line, an execution-policy override, weakened certificate verification—all would pass. The documentation restricts this mode to isolated containers and virtual machines (Anthropic, 2026f). A `-p` probe on 2026-11-09 also found that, in auto mode, `permissions.deny` rules themselves are not enforced (it read a probe file matching `**/secrets/**`). The classifier is the decision-maker that actually works in this defence; it is not an optional extra.

**Table 3　Three local records of the classifier unavailable or about to be (2026)**

| Date | Trigger | Observable behaviour | Response |
|:--|:--|:--|:--|
| 10-15 | DeepSeek backend overload and timeouts | 13 classifier timeouts; median latency rose from 2 s to 130–390 s | Wait or switch to manual |
| 11-08 | 2.1.319 moves the check to the server | Checked actions refused without asking; 13 consecutive denials 12:05–12:11 | Roll back to 2.1.318 |
| 12-14 | Upgrade to 2.1.346 | Warning that the built-in check ends by 2027-02-16 | Pin the version; re-verify each upgrade |

The last row is not a failure but a countdown. The 2.1.327 changelog announced that an upcoming release removes the fallback; 2.1.339 added the warning that the built-in safety check is ending; the 2.1.346 binary carries the date 2027-02-16. The documentation also calls `CLAUDE_CODE_AUTO_MODE_SERVER` a temporary setting (Anthropic, 2026d). "Without a local classifier" is therefore not a hypothetical for this machine; it is a scheduled state about two months away.

## 5 The efficiency account

The local classifier is not free, on either side. A classifier request is more than a boolean: the documentation says it sends part of the transcript together with the pending action and adds a round trip before execution (Anthropic, 2026f). In the probe on 2026-12-15, one request carried `classifierChars=148,520` (148,297 of them system prompt and only about 135 the current action) and counts toward token usage (Anthropic, 2026a). At 33,569 calls over 34 days and 1.7 s each, the rough total is about 16 hours, under half an hour a day, and only on actions that need a verdict. For comparison, 33,569 human approvals at three seconds of attention each would take about 28 hours, before counting the interruptions.

The other side is availability. When the model side wobbles, the classifier times out. On 2026-10-15, each blocked command waited about 70 s only to receive "`deepseek-flash[1m]` is temporarily unavailable, so auto mode cannot determine the safety": the 19 no-verdict refusals in this window all came from timeouts. They are not evenly spread; nine fell on 12-14, the day of the version upgrade and network-path changes.

## 6 Continuity and automation: who the classifier really replaces

Taken together, the local classifier replaces not a faster approval but **the act of approval itself**. It changes the permission gate from "is a human present?" to "has the model returned a verdict?" Over 34 days it handled 62.6% of permission decisions, 90.6% of Bash calls passed through it, and 226 sessions relied on it to keep moving. Without it, auto mode on this machine has two options: stop when no verdict arrives (continuity goes to zero), or hand about 987 daily confirmations back to the user (autonomy goes to zero). The third option, bypass, throws away the 36 blocks along with the risk, which cannot be called "preserving" anything.

Automation has two layers. Most jobs in this machine's Windows Task Scheduler are standalone Python or PowerShell scripts that never touch Claude Code's permission system; they keep running if the local classifier stops. What depends on the classifier is automation that includes model decisions: long interactive sessions, scripted `claude -p` calls and bridge sessions. Decisions entered through `sdk-cli` numbered 407, or 1.2% of classifier decisions—a small share, but after 2.1.337 that path fails hard when no verdict arrives, which makes it the most fragile automation path of all.

## 7 Criteria

Four rules generalise beyond this machine and this gateway:

1. **Look first at which way the mechanism falls when it cannot decide.** Fail-closed stops work; fail-open loses the guardrail. Behind a third-party gateway that cannot reach server review, the client's built-in classifier is the only path that keeps a verdict in the loop. Weight this above average latency when choosing a permission scheme.
2. **"Local" describes location, not offline operation.** The built-in classifier sends `side_query` requests to the configured API endpoint and cannot return a verdict when the model times out or is overloaded (19 local cases). Judge its reliability by the backend availability of the model it calls, not by the word "local".
3. **Account for automated efficiency in human interventions, not milliseconds.** A 1.7 s surcharge per action looks like a cost in isolation; compressing roughly 987 daily confirmations to zero buys back interruptions and attention.
4. **Treat a safety net with an expiry date as a dependency.** Pin the version, disable auto-updates, run a classifier probe after every upgrade, and keep a rollback version. The vendor has stated that `=0` stops working after 2027-02-16.

## 8 Limits and open questions

- **One machine, one model, one gateway.** All 34 days come from one user, one Windows machine and one DeepSeek model. A gateway that forwards the server-review fields unchanged, or a direct connection to the Anthropic API, could yield a completely different comparison.
- **Observational, not controlled.** "What losing the classifier costs" rests on the mechanics of three alternatives and local incident records, not a randomised measurement.
- **The classifier bill is unmeasured.** Token estimates in the probe log are redacted; this article confirms the character scale and latency of each request, but cannot say what 33,569 decisions actually cost.
- **The blocks have no independent labels.** The 36 blocks look reasonable, but nobody audited whether the classifier also missed or falsely blocked actions elsewhere; 19 of the 55 refusals are timeouts, not safety judgements.
- **Small sample on `-p` and SDK paths.** Only 407 classifier decisions came through `sdk-cli`, and no comparison exists for the post-2.1.337 non-interactive failure behaviour.
- **The deny-rule probe predates the current version.** "`permissions.deny` is not enforced in auto mode" was measured on 2026-11-09 under 2.1.319 via the non-interactive path; interactive sessions on 2.1.346 have not been re-tested.
- **Alternatives depend on platform.** The official Bash sandbox is listed for macOS, Linux and WSL2 only (Anthropic, 2026f). On this Windows machine the "manual approval plus sandbox auto-allow" path does not exist, so the comparison omits it.
- **What happens after 2027-02-16 is open.** Whether a pinned old version can run long-term, whether to switch gateways, or whether to return to manual approval needs another round of the same probes before the date.

## 9 Conclusion

Back to the opening question: without a local classifier, can efficiency, continuity and unattended automation all hold? On this machine—DeepSeek gateway, telemetry off, auto mode by default—they cannot hold together. Server review without a verdict denies the action and continuity goes to zero; manual approval hands roughly 987 confirmations a day back to a person and autonomy goes to zero; bypass preserves the first two but removes the gate behind which 36 real blocks occurred in 34 days.

The local classifier is inconspicuous and not free: it adds a model round trip to each action and still blocks commands when the model times out. But it moves the permission gate off the human, letting 226 sessions and 33,569 decisions proceed through unattended hours. The question is urgent because it now has an expiry date: the built-in safety check ends by 2027-02-16, and this machine will have to answer the same question again.

## References

- Anthropic. (2026a). *Auto mode classifier request charges*. Claude Code documentation. https://code.claude.com/docs/en/auto-mode-classifier-billing
- Anthropic. (2026b). *Auto mode for Claude Code*. https://claude.com/blog/auto-mode
- Anthropic. (2026c). *Claude Code changelog*. https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md
- Anthropic. (2026d). *Environment variables*. Claude Code documentation. https://code.claude.com/docs/en/env-vars
- Anthropic. (2026e). *How we built Claude Code auto mode*. https://www.anthropic.com/engineering/claude-code-auto-mode
- Anthropic. (2026f). *Permission modes*. Claude Code documentation. https://code.claude.com/docs/en/permission-modes
- Parasuraman, R., & Riley, V. (1997). Humans and automation: Use, misuse, disuse, abuse. *Human Factors, 39*(2), 230–253. https://doi.org/10.1518/001872097778543886
