---
title: "/init 到底在哪个目录跑？"
slug: init-and-cwd-tracking
date: 2026-12-07T10:30:00+08:00
lastmod: 2026-12-18
tags: ["Claude Code"]
categories: ["工具"]
cover:
  image: /images/covers/zh/init-and-cwd-tracking.png
  hidden: true
  alt: ""
  caption: ""
summary: 在 home 启动的会话里 cd 到项目目录敲 /init，它改的仍是 home 的 CLAUDE.md——工作目录不是 shell 的 cwd，而是会话跟踪值。
---

> **摘要**：Claude Code 的「工作目录」不是每次现探的 shell cwd，而是一个会话级受跟踪值。本文用 2.1.319 的实测说明三条规则：cd 到工作目录子树内会更新跟踪值；越界 cd 会在每条命令后被重置回原目录（`Shell cwd was reset to ...`）；设置 `CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR` 后 cd 完全不生效。由此解释为什么在 home 启动的会话里 `/init` 会去改错的 CLAUDE.md，并给出三种在指定目录生成 CLAUDE.md 的做法。
>
> **关键词**：Claude Code；/init；工作目录；CLAUDE.md；会话状态

## 1 引言

我从 home 目录启动 Claude Code，然后在会话里 `cd` 到某个项目，敲 `/init`，想给这个项目补一份 CLAUDE.md。

结果它去改了 home 那份全局 `CLAUDE.md`。差点把主规则文件改坏。

## 2 现象：/init 改错了文件

`/init` 是内置斜杠命令，它本身不探测目录，只返回一段固定提示词（Anthropic, 2026a）：

> Please analyze this codebase and create a CLAUDE.md file…

真正决定「分析哪个仓库、把文件写在哪」的，是上下文里的 `Primary working directory`。而那个值不是你以为的当前 shell 目录。

## 3 根因：工作目录是会话级跟踪值

在 2.1.319 的二进制里，工作目录由会话状态维护，初始值等于启动 `claude` 时的终端目录。Bash 工具每次执行完，会按一套规则决定是否把 shell 拉回这个值。

所以 `cd` 不是简单的进程内切换，而是「请求变更会话工作目录」——批不批，由规则决定。

## 4 三条规则

实测（2.1.319）：

1. **cd 到工作目录范围内**：启动目录的子树，或通过 `/add-dir`、`--add-dir` 加进来的目录 → 跟踪值更新，环境块显示新目录。
2. **cd 到范围外**：每条 Bash 命令执行完，shell 被打回原目录。工具输出里会出现 `Shell cwd was reset to <原目录>`。
3. **设置 `CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR`**：永远重置回项目目录，cd 完全不生效（Anthropic, 2026b）。

第 2 条最容易被误判成 bug：命令本身执行成功了，只是执行完目录回去了。

## 5 判据：两条命令

- 会话里跑 `pwd`
- 或者看 Bash 输出里有没有 `Shell cwd was reset to ...`

出现重置提示，说明你刚才的 `cd` 没有改变会话工作目录——此时跑 `/init`，认的仍是启动目录。

## 6 怎么在指定目录跑 /init

按可靠性排序：

1. **新开会话**：`cd <项目> && claude`，再 `/init`。最稳，没有歧义。
2. **`/add-dir <绝对路径>` 再 cd**：目录进了范围，cd 能生效；但 primary 仍是启动目录，`/init` 未必认。
3. **不用 `/init`**：直接说「在 `<绝对路径>` 下生成/更新 CLAUDE.md」。模型会按绝对路径 Write，绕开工作目录的判断。

对单个项目补文档，第 3 种最省事；要长期在这个项目里工作，第 1 种最干净。

## 7 判据

`/init` 认的不是你「现在 cd 到哪」，而是「这个会话的工作目录是什么」。判断方法只有一条：看 `pwd`，或者看有没有 `Shell cwd was reset to ...`。至于项目规则该不该写、什么时候写，见[项目不是文件夹堆](/posts/2026/11/project-standardization-reuse-linkage/)的「/init 的时机」一节。

## 参考文献

- Anthropic. (2026a). *Manage Claude's memory*. https://code.claude.com/docs/en/memory
- Anthropic. (2026b). *Settings*. https://code.claude.com/docs/en/settings
