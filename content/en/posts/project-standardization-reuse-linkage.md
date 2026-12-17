---
title: Projects are not folder piles — standardization, reuse, linkage, and when to /init
slug: project-standardization-reuse-linkage
date: 2026-11-30T13:05:00+08:00
lastmod: 2026-12-17
tags: ["Knowledge Management", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/project-standardization-reuse-linkage.png
  hidden: true
  alt: ""
  caption: ""
summary: How 53 projects avoid becoming 53 islands — standardization makes a project inheritable, reuse stops the same work being written twice, and linkage connects projects through file contracts instead of memory; plus a six-dimension, three-tier check for standardization and reuse, and when /init-style tools help or do not.
---

> **Abstract**: Project management apps separate data from execution: tasks in one app, files on disk, scripts elsewhere. This article describes putting files, rules, memory and execution into one plain-folder tree, built on three ideas. Standardization makes a project inheritable through a five-part skeleton anchored by a self-check command. Reuse follows three tiers — copy, shared library, standalone tool — promoted only when a second consumer appears and the interface has stabilized. Linkage allows just three coupling strengths (file contracts, path conventions, in-project strong coupling), each with a documented data format and failure policy. It also covers when /init-style tools and scaffolds help, a read-only standardization and reuse check with six dimensions and three fix-priority tiers, and five ways the setup breaks.
>
> **Keywords**: project management; standardization; reuse; linkage; Claude Code

## 1 Introduction

Once there are enough projects, the expensive part is rarely writing code — it is remembering where each one stopped and what comes next. This article records how I put files, rules, memory and execution into the same tree, and what standardization, reuse and linkage look like after that.

## 2 Why not a project management app

I have tried kanban boards, note apps and task managers. They all fail the same way: **the data and the execution live apart**. Tasks in one app, files on disk, scripts somewhere else; making a program do the work means reconciling all three first.

My current setup puts four things in the same tree: **files, rules, memory and execution**. Everything is plain folders, Markdown and Python — greppable, diffable, reversible, and readable by my own agents.

Numbers as of 2026-11-30 (each with its counting command): 53 project folders (`ls -d ~/Projects/*/ | wc -l`), 32 project-level `CLAUDE.md` files (`find ~/Projects -maxdepth 2 -name CLAUDE.md | wc -l`), 200 memory files, and 15 scheduled tasks.

Once you pass a few dozen projects, the hard part is not remembering which folder holds what. It is three other things: **can someone else take it over**, **will the same work be written twice**, and **what actually connects two projects**. That is standardization, reuse and linkage.

## 3 Five layers

1. **Index**: `~/CLAUDE.md` — global rules, entry points, precedence; loaded every session.
2. **Project rules**: `~/Projects/<project>/CLAUDE.md` — conventions, data sources, chains; read right after `cd`.
3. **Memory**: 200 files + `MEMORY.md` index — pitfalls, preferences, earlier conclusions; search before unfamiliar work.
4. **Executables**: project `工具脚本/`, `~/scripts/` — "how did I do this last time"; check before building a wheel.
5. **Automation**: scheduled tasks + a generated index — what runs when, and why it stopped.

The layers are both a reading order and a precedence order: project rules beat the global index, which beats memory. Memory records what was true when written; verify before repeating.

## 4 Standardization: make a project inheritable

Standardization is not about looking tidy. It is about **cold-start cost**: anyone — including me in a different session — should be able to answer four questions in ten minutes: what is this, where is the data, how do I run it, how do I know it worked.

The minimum skeleton has five parts:

1. **README** — one sentence on the problem it solves.
2. **CLAUDE.md** — conventions, chains, pitfalls with one-line tells, current state with a date.
3. **An executable directory** — scripts take arguments, default to dry-run, write to fixed output paths.
4. **Outputs and logs** — reports and logs; failures must leave a trace.
5. **One self-check command** — `healthcheck.py`, `selftest.py`, `--dry-run`; the exit code is the verdict.

Part five is the one people skip, and it matters most: **standardization has to land on a check a machine can run**, otherwise the document is a manifesto. My media archive has an "archive consistency" check; my form-automation kit has a validator that refuses any write action without read-back. If the check fails, the script does not run.

The other half is **naming**. Projects sit flat under one directory with start-menu entries; paper sub-projects are numbered `id-object-topic`, so sorting equals priority; every move writes a manifest (source, destination, size, MD5); deletes go to the recycle bin. Names and layout stay stable so scripts can depend on them.

## 5 Reuse: three tiers, do not skip a level

Writing the same work twice is the most expensive waste. Abstracting it too early is the second most expensive. Reuse has three tiers:

- **L1 Copy**: copy the script and edit it. For one-off cleanups and probes — once, or expected to change a lot.
- **L2 Shared library**: a project `lib/` imported by several scripts. Examples: `futils.recycle()` (recycle-bin delete, used by 8 scripts); a `common.py` shared by 60 scripts for paths and ledger. For ≥2 users inside one project with a stable interface.
- **L3 Standalone tool**: its own entry point, tests and version. Examples: statusline, site data fetchers, config validator. For cross-project use with a clear boundary.

**The only promotion rule: a second consumer appears and the interface has stabilized.** Otherwise copy it, and write "source + date + what changed" at the top of the file so the two copies can be reconciled later. Conversely, if two implementations of the same logic already exist, merge them instead of relying on "remember to change both".

Reuse is not only code: **experience** (cross-session memory), **skeletons** (the fixed sections of a project CLAUDE.md), **data structures** (a JSON schema for platform interaction graphs), and **checklists** (field inventories, application material lists). These often pay more than extracting a function.

One hard boundary: **stable one-off scripts must not be migrated.** My reference-library workspace only inspects; it does not absorb the organizing scripts, because moving them would split one behaviour into two drifting copies. Reuse needs a single source of truth, not a tidy-looking folder.

## 6 Linkage: contracts, not memory

Between projects I allow exactly three coupling strengths:

- **Weak (default)**: file-output contracts. Upstream writes JSON/TSV, downstream reads per schema, and on failure keeps the old data and exits non-zero. The site pipeline works this way: fetchers produce `data/*.json`, CI consumes them, and a failed fetch never empties the site.
- **Medium**: path and entry conventions. Five paper sub-projects are exposed through directory junctions — no data moves, one entry point appears; the automation index is generated from `Get-ScheduledTask` ground truth rather than hand-written status (Microsoft, 2026).
- **Strong (within a project only)**: direct imports and shared memory. Cross-project script calls are forbidden; one side changes an interface and the other fails silently.

Every linkage point must document **the data format** and **the failure policy**. An incident I just fixed is the counterexample: a page on my site had been frozen for five days while everything *looked* alive. A home-directory cleanup had recycled the Douban cookie, and Windows' reserved port range had swallowed the RSSHub port. Both linkage points — a credential file and a port convention — were broken, and nothing raised an error: one log showed `rc=1` with an empty message, the other showed "all sources failed, carrying over old data".

## 7 Memory and automation

Cross-session memory is 200 Markdown files, one fact each, tagged `user`, `feedback`, `project` or `reference`. For `feedback` and `project`, two lines are mandatory: **Why** and **How to apply**. A conclusion without a reason gets ignored next time as an unfounded preference.

`MEMORY.md` is the only entry point: **a memory without an index line does not exist.** The index has 152 lines because entries are grouped; more files than lines is grouping, not a gap.

The 15 scheduled tasks cover three rhythms: every few hours (session and file activity into a task app), daily (journal archiving, data sync), and weekly (weekly summary, post-candidate scan, OSS and model tracking). Most triggers are daily + logon + sleep-wake, so a sleeping laptop catches up; the real cadence is a throttling grid inside each script.

Three rules: the index is generated from ground truth; runs are idempotent; health is the **last-success timestamp**, not a page that looks alive.

## 8 When to /init

[`/init`](/en/posts/2026/12/init-and-cwd-tracking/)-style tools (project-rule initialization, scaffolds, templates) exist to freeze a structure you have already thought through. Their value depends on thinking first (Anthropic, 2026).

**Project before global.** Almost all new knowledge in a session belongs to a specific project — data sources, script chains, platform pitfalls. It belongs in that project's `CLAUDE.md`, which is loaded precisely when you `cd` in. The global file is injected into every session; stuffing project details there taxes every conversation. So the order is: update the project rules, then ask whether the knowledge is reusable across projects, and only then promote it — otherwise leave at most a pointer.

**When a new project is warranted:**

- the same kind of task reaches its third occurrence (a third "one-off" script means it was never one-off);
- it needs a scheduled task to keep running;
- data, scripts and documentation must live together;
- two or more sessions or people will touch it.

**When to write project rules (init):**

- the project will be used by ≥2 sessions;
- there are ≥3 conventions that cannot be inferred from the code;
- one silent failure has already happened (writing it down prevents the second).

**When to extract a shared library:** a second consumer appears and the interface is stable; otherwise copy.

**When to write a memory:** a fact that will recur across sessions and does not belong to a single project document. One fact per file, index line included.

**When to build a template or scaffold:** the same skeleton has appeared three times or more. That is how the "scripts + reports + logs + entry point" maintenance workspace got fixed. `init` freezes structure; it is not a way to start an empty folder and figure out the purpose later.

Anti-patterns are just as clear: init before there is anything to standardize; project details in the global rules; memory used as a diary; abstraction justified by "maybe we will reuse it later".

## 9 Standardization and reuse check

The previous sections describe what a project should look like. Projects drift, however: the registration script names an interpreter different from the one the task actually runs, a debug switch can overwrite production data, and the same capability exists in two copies with different reliability. None of that is visible in documentation. So after a large change — or before handing a project to a fresh session — I run a **standardization and reuse check**: read-only, no file changes, with a fixed report structure.

The check covers five objects: **scripts, the task registration script, configuration, data and report outputs, and the registered scheduled task** (taken from `Get-ScheduledTask` ground truth, not from the docs). The report has five parts: scope, overall assessment, what is already right, a prioritized issue list, and a reuse summary. The first two set the tone; the third records what already meets the standard, so the review does not read as a bare list of defects; the fourth says what to fix; the fifth answers what could be carried out of the project.

**Table 1　Six dimensions of the standardization and reuse check**

| Dimension | What to look at | Typical smell |
|:--|:--|:--|
| Paths and config | Paths derived from the script location; config-driven | Hard-coded absolute path with a user name |
| Task registration | Registration script matches the live task | Script says `python.exe`, task runs `pythonw.exe` |
| Data safety | Dry-run by default, atomic writes, rotating backups | A debug flag overwrites the production snapshot |
| Failure visibility | Alerts reach a log when nobody is watching | A callee's `print` goes to devnull |
| Single source | One implementation per constant or capability | Two `gh` wrappers with different retry rules |
| Testable seams | Fetch and render injectable; render is pure | A render function also writes config |

The issue list is ordered by **fix priority**, which matters more than grouping by module:

1. **High (behavioural defects)**: things that are wrong now. In one real run the four high items were: the registration script named `python.exe` while the live task ran `pythonw.exe`, with the root path hard-coded (re-running it would have reintroduced the pop-up window bug); `--only` without `--no-write` wrote a single-project report into production snapshots and the delta baseline; one `gh` wrapper retried three times and the other did not; alerts printed by callee modules vanished under the scheduler. All four were small fixes, so they came first.
2. **Medium (reuse refactoring)**: duplicated implementations (the `gh` wrapper, window constants and a 160-character truncation each written two or three times), hard-coded user paths, a render function with side effects (fetching, translation and config writes all inside one `build_section()`), non-atomic config writes, a table header that hard-coded "7-day", and no concurrency lock. None fails immediately, but each makes reuse and relocation more expensive.
3. **Low (docs and details)**: a stale docstring signature, an unused import, an output file missing from the directory tree, a stdout guard that does not check for `None` and would raise `AttributeError` under `pythonw`. Record them and fix them in passing.

The **reuse summary** stands on its own and answers only three questions: which units can be reused as-is (standalone module, injectable paths, pure functions); where the obstacles are (coupling to `main()`, module globals, and fetch / config-write side effects); and what must be extracted before moving the code elsewhere. In the observed run, extracting one `common.py` to hold the `gh` call, path constants, atomic write and run lock left the three scripts with only their own business logic. In the tiers of Section 5 this is not a jump to L3; it is first collapsing in-project duplication into L2 — duplication that already exists in two or three copies would only be carried along if the code were moved before extraction.

**Criterion**: the value of the report is not the overall assessment but the two lists — the prioritized fix list, and "reusable units / obstacles / relocation cost". Every High item must come with an offline command or small test that reproduces the check (the observed run used temporary-directory tests for retry counts, no-retry on 404 and alert injection, and `md5sum` before and after a dry run to prove production files were untouched); Medium and Low items left unfixed are marked "known, deliberately deferred". A check report without criteria stops being read within a week. The full write-up of this run (four high-priority defects and their fixes) is in [What AI project management does to AI tasks](/en/posts/2026/12/ai-project-management-effect/), Section 4.6.

## 10 Where it breaks

1. **Silent failure is the expensive kind.** Investigate the errors with no error message and the green indicators first. "Carrying over old data" means every source failed.
2. **Credentials are live files.** Allowlists must include cookies, keys and env files; they look like clutter and take the whole pipeline down.
3. **Indexes must come from reality.** Hand-written status drifts, and once it drifts nobody trusts it.
4. **Negative claims need full scans.** Scroll to the end and see "no more" yourself.
5. **Hard-coded paths die on relocation.** Moving a project directory means changing at least five classes of references: settings, scheduled tasks, script constants, shortcuts, and docs.

## 11 Closing

Standardization makes a project inheritable; reuse makes the same work happen once; linkage connects projects through contracts rather than memory. `/init` and scaffolds only pay off after the structure is already clear in your head.

The point is making the **next cold start cheap**. Project management is not about recording work; it is about driving the cost of re-understanding it toward zero.

## 12 Limits and open questions

The setup rests on narrower assumptions than the article suggests:

1. **One person, one machine, plain files.** The five-part skeleton assumes a single maintainer, a local file system, and sessions that can read files. With a team, enforced CI, or multiple machines, the rules must become versioned configuration and code review.
2. **The promotion rule is a heuristic.** "A second consumer appears and the interface is stable" has no numeric threshold; the rework risk of extracting early is still a judgment call.
3. **The numbers drift.** 53 projects, 32 `CLAUDE.md` files, 200 memory files and 15 scheduled tasks are a snapshot from 2026-11-30, not constants.
4. **Linkage assumes shared ownership.** File contracts require both sides to be able to edit files; across organizations or third-party repositories, only public APIs or mirrors work.
5. **Long-term cost was not measured.** Standardization takes time; with few projects or one-off work, the skeleton can cost more than it saves. A later observational study of 828 local sessions measures what this regime does to AI tasks themselves: see [What AI project management does to AI tasks](/en/posts/2026/12/ai-project-management-effect/).

## References

- Anthropic. (2026). *Claude Code documentation*. https://code.claude.com/docs/en/overview
- Dida365. (2026). *Dida365 Open API*. https://developer.dida365.com/
- Microsoft. (2026). *Task Scheduler*. https://learn.microsoft.com/en-us/windows/win32/taskschd/task-scheduler-start-page
