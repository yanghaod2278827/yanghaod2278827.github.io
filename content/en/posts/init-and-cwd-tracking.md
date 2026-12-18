---
title: Where does /init actually run?
slug: init-and-cwd-tracking
date: 2026-12-07T10:30:00+08:00
lastmod: 2026-12-18
tags: ["Claude Code"]
categories: ["Tools"]
cover:
  image: /images/covers/en/init-and-cwd-tracking.png
  hidden: true
  alt: ""
  caption: ""
summary: In a session started from home, cd-ing into a project and running /init still edits home's CLAUDE.md — the working directory is a session value, not the shell's cwd.
---

> **Abstract**: Claude Code's "working directory" is not the shell's current directory probed on demand; it is a session-level tracked value. Based on measurements with 2.1.319, this article describes three rules: a `cd` inside the working-directory subtree updates the tracked value; a `cd` outside it is reset after every Bash command (`Shell cwd was reset to ...`); and with `CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR` set, `cd` has no effect at all. That explains why `/init` run from a home-started session edits the wrong CLAUDE.md, and the article gives three ways to generate a CLAUDE.md in a specific directory.
>
> **Keywords**: Claude Code; /init; working directory; CLAUDE.md; session state

## 1 Introduction

I start Claude Code from my home directory, `cd` into a project inside the session, and run `/init`, expecting a CLAUDE.md for that project.

Instead it went and edited the global `CLAUDE.md` in my home directory. It nearly damaged the main rules file.

## 2 Symptom: /init edits the wrong file

`/init` is a built-in slash command. It does not probe a directory; it returns a fixed prompt (Anthropic, 2026a):

> Please analyze this codebase and create a CLAUDE.md file…

What actually decides which repository is analysed and where the file is written is the `Primary working directory` in context. And that value is not the shell directory you think it is.

## 3 Root cause: a session-level tracked value

In the 2.1.319 binary, the working directory is held in session state, initialised to the terminal directory where `claude` was started. After each Bash call, the tool decides whether to pull the shell back to that value.

So `cd` is not a plain in-process switch — it is a request to change the session working directory, and the rules decide whether to grant it.

## 4 Three rules

Measured on 2.1.319:

1. **`cd` inside the working directory**: the start directory's subtree, or a directory added with `/add-dir` / `--add-dir` → the tracked value updates and the environment block shows the new directory.
2. **`cd` outside it**: after every Bash command the shell is reset to the original directory. The tool output shows `Shell cwd was reset to <original>`.
3. **`CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR` set**: always resets to the project directory; `cd` has no effect (Anthropic, 2026b).

Rule 2 is the one most easily mistaken for a bug: the command itself succeeds, only the directory is restored afterwards.

## 5 Test: two commands

- Run `pwd` in the session
- Or check whether the Bash output contains `Shell cwd was reset to ...`

A reset message means your `cd` did not change the session working directory — and `/init` will still use the start directory.

## 6 Running /init in a specific directory

In order of reliability:

1. **Start a new session**: `cd <project> && claude`, then `/init`. The most reliable, no ambiguity.
2. **`/add-dir <absolute path>`, then `cd`**: the directory enters the allowed set and `cd` takes effect; but the primary directory is still the start directory, so `/init` may not use it.
3. **Skip `/init`**: say "create or update CLAUDE.md under `<absolute path>`". The model writes by absolute path, bypassing the working-directory logic.

For a one-off document, option 3 is the least work; if you will work in the project for a while, option 1 is cleanest.

## 7 Rule of thumb

`/init` does not use "wherever I just cd'd"; it uses "what this session's working directory is". The only test is `pwd`, or the presence of `Shell cwd was reset to ...`. When a project rule is worth writing, and when it is not, is covered in [Projects are not folder piles](/en/posts/2026/11/project-standardization-reuse-linkage/) under "when to /init".

## References

- Anthropic. (2026a). *Manage Claude's memory*. https://code.claude.com/docs/en/memory
- Anthropic. (2026b). *Settings*. https://code.claude.com/docs/en/settings
