---
title: 这个站点是怎么搭的
slug: how-this-site-is-built
date: 2026-10-30
lastmod: 2026-12-18
tags: ["建站"]
categories: ["建站"]
cover:
  image: /images/covers/zh/how-this-site-is-built.png
  hidden: true   # 方形设计封面不适合当 PaperMod 横幅；保留给 og:image
  alt: ""
  caption: ""
summary: Hugo + PaperMod，数据全部由脚本抓，站点本身就是仓库里的一份文档。
---

> **摘要**：本文记录本站的构建方式：以 Hugo 静态生成、以 PaperMod 为骨架，九类内容按 section 组织；页面上的统计数字全部由脚本抓取并提交为 JSON，构建时直接读取，抓取失败只让数字停留在上一次而不使构建失败。文章说明了主题 vendored 而非 submodule 的取舍、中英双语按「相同路径 + 相同 slug」配对的方式，以及由 GitHub Actions 与本机计划任务共同维持的数据新鲜度。
>
> **关键词**：静态站点；Hugo；PaperMod；数据管线；GitHub Pages

## 1 引言

这个站点有九类内容：**博客**、**按主题拆的笔记**、**观影**、**动态时间线**、**论文**、**项目卡片**、**影视榜单**、**播出日历**、**访问统计**。全部用 Hugo 构建（Hugo, 2026），主题是轻改过的 PaperMod。

## 2 为什么是 Hugo

我参考了 [DIYgod](https://diygod.cc)（RSSHub、xLog 的作者）的个人站，结构上有三件事值得抄：把内容按主题拆成自定义集合、把页面上的数字交给脚本生成、主题源码直接放在仓库里而不是装成依赖。他现在的站用的不是 Jekyll 了，但那几条结构上的选择跟框架无关。

我没选带运行时的方案，原因是构建慢、本地预览还要等环境：Hugo 是单个 exe，改一个字秒级刷新，`data/` 目录也能直接放抓来的 JSON。

## 3 主题：PaperMod

2026-11 之前我用的是自己写的模板（方格虚线背景、双层虚线卡片），好看但功能要自己补。后来换成 [PaperMod](https://github.com/adityatelange/hugo-PaperMod)（Atelange, 2026），换来现成的搜索、归档（年 → 月分组）、文章目录、相关文章和暗色模式。第一次知道这个主题，是在[翁荔（Lilian Weng）的个人站](https://lilianweng.github.io/)上——她的站也是 Hugo + PaperMod，读得多了就觉得"个人站该是这个样子"。

主题是**直接放进仓库**的（`themes/PaperMod/`，不是 submodule）——CI 不用额外配置，升级就是重新下载覆盖一个目录。代价是主题自带的卡片风格更"文档站"，所以另写了七个页面（观影 / 动态 / 论文 / 项目 / 影视榜单 / 播出 / 浏览），另有一份 `custom.css`。

## 4 数据是怎么来的

**表 1　页面数字的来源**

| 数字 | 来源 |
|:--|:--|
| 文章数、笔记数、分类标签计数 | Hugo 构建时自己数 |
| 仓库 stars、项目卡片 | `scripts/fetch_data.py` 调 GitHub API |
| 观影数、短评 | `scripts/fetch_douban.py` 抓豆瓣（带 cookie） |
| 动态时间线 | `scripts/fetch_activity.py` 抓本机自建的 RSSHub（豆瓣广播 / GitHub / B站）+ `fetch_douyin.py` 抓抖音；另含豆瓣短评改动 `douban_edits.json` 与本站文章的发布/更新记录（读 `content/` 的 `date` / `lastmod`） |
| 论文列表 | `scripts/fetch_orcid.py` 读 ORCID 公开记录 |
| 影视榜单 | 由 `影视热榜监控` 项目每日写入 `data/media_charts.json` |
| 浏览量、热门页面 | 构建时由 CI 调 GoatCounter API（只读 token），写 `data/analytics.json` |

页面上的数字没有一个是我手填的。抓下来的 JSON 提交进仓库，站点构建时直接读——**抓取失败也不会让构建挂掉**，只是数字停留在上一次。整条管线的抓取频率、失败策略与自激循环，见[静态站点的数据从哪来](/posts/2026/11/static-site-data-pipeline/)；影视评分的量纲处理见[豆瓣 10 分、IMDb 10 分、Letterboxd 5 分](/posts/2026/12/media-rating-scales/)。

## 5 内容结构

```
content/zh/     中文（根路径）
content/en/     英文（/en/ 前缀）
  ├── posts/      博客
  ├── notebook/   技术笔记
  ├── movies/     观影
  ├── activity/   动态时间线
  ├── publications/ 论文
  ├── projects/   项目卡片
  ├── charts/     影视榜单
  ├── schedule/   播出日历
  └── browse/     访问统计
```

每个 section 都有自己的 `_index.md`，中英两份靠「相同路径 + 相同 slug」对应。

## 6 搜索与归档

站内搜索是纯前端的：构建时多输出一份 `index.json`，`/search/` 用主题自带的 fuse.js 过滤，中文按子串匹配，不需要后端。

## 7 部署

推到 GitHub，Actions 自动构建并发布到 Pages（GitHub, 2026）：先跑 `fetch_data.py` 和 `fetch_analytics.py`，再 `hugo --minify --gc`。数据的新鲜度靠本机计划任务：`ActivitySync` 每 2 小时抓观影/动态/抖音，`MediaReleasesMonitor` 每天更新影视榜单，有变化才 commit + push，从而触发一次部署。访问统计是唯一在构建时抓的数据（token 在仓库 Secrets 里）。

---

这个页面本身就是一份文档：想改什么，去仓库里找对应的文件就行。

## 参考文献

- Atelange, A. (2026). *PaperMod*. https://github.com/adityatelange/hugo-PaperMod
- GitHub. (2026). *GitHub Pages documentation*. https://docs.github.com/en/pages
- Hugo. (2026). *Hugo documentation*. https://gohugo.io/documentation/
