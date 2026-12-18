---
title: 这个站点是怎么搭的：从 Hugo 到数据管线
slug: static-site-data-pipeline
date: 2026-11-20
lastmod: 2026-12-18
aliases: ["/posts/2026/10/how-this-site-is-built/"]
tags: ["建站", "自动化"]
categories: ["建站"]
cover:
  image: /images/covers/zh/static-site-data-pipeline.png
  hidden: true
  alt: ""
  caption: ""
summary: 页面上那些数字没有一个是手填的：Hugo + PaperMod 搭站点，九类内容按 section 组织，七类数据各有一条抓取链路，一条本机同步任务、一次构建时统计，以及一个必须提前堵住的自激循环。
---

> **摘要**：本文合并了原先的《这个站点是怎么搭的》与《静态站点的数据从哪来》两篇。上半篇讲站点骨架：以 Hugo 静态生成、以 PaperMod 为骨架，九类内容按 section 组织；主题 vendored 而非 submodule 的取舍、中英双语按「相同路径 + 相同 slug」配对、内容目录与部署方式。下半篇拆开数据管线：GitHub、豆瓣、动态、抖音、论文、影视榜单与访问统计七类数据各自怎么抓、有哪些坑；数据先落到本机，由两小时一次的计划任务在有变化时提交，构建时直接读 JSON，构建时唯一抓的访问统计失败就沿用上一份。文中还说明了一个必须提前堵住的自激循环：同步提交会产生 GitHub 动态，排除不当就每两小时转一圈。失败策略是抓不到就保留旧 JSON、正常退出。结论：抓取离线、提交按变化、构建纯静态。
>
> **关键词**：静态站点；Hugo；PaperMod；数据管线；GitHub Actions；网页抓取

## 1 引言

这个站点有九类内容：**博客**、**按主题拆的笔记**、**观影**、**动态时间线**、**论文**、**项目卡片**、**影视榜单**、**播出日历**、**访问统计**。全部用 Hugo 构建（Hugo, 2026），主题是轻改过的 PaperMod。

本文把两篇旧文合成一篇：原先的《这个站点是怎么搭的》讲结构、主题与部署，《静态站点的数据从哪来》把数据管线拆开。合起来正好是从站点骨架到数据新鲜度的完整一圈：前一半回答「页面是怎么长出来的」，后一半回答「页面上的数字从哪来、什么时候抓、抓失败怎么办」。

## 2 为什么是 Hugo

我参考了 [DIYgod](https://diygod.cc)（RSSHub、xLog 的作者）的个人站，结构上有三件事值得抄：把内容按主题拆成自定义集合、把页面上的数字交给脚本生成、主题源码直接放在仓库里而不是装成依赖。他现在的站用的不是 Jekyll 了，但那几条结构上的选择跟框架无关。

我没选带运行时的方案，原因是构建慢、本地预览还要等环境：Hugo 是单个 exe，改一个字秒级刷新，`data/` 目录也能直接放抓来的 JSON。

## 3 主题：PaperMod

2026-11 之前我用的是自己写的模板（方格虚线背景、双层虚线卡片），好看但功能要自己补。后来换成 [PaperMod](https://github.com/adityatelange/hugo-PaperMod)（Atelange, 2026），换来现成的搜索、归档（年 → 月分组）、文章目录、相关文章和暗色模式。第一次知道这个主题，是在[翁荔（Lilian Weng）的个人站](https://lilianweng.github.io/)上——她的站也是 Hugo + PaperMod，读得多了就觉得"个人站该是这个样子"。

主题是**直接放进仓库**的（`themes/PaperMod/`，不是 submodule）——CI 不用额外配置，升级就是重新下载覆盖一个目录。代价是主题自带的卡片风格更"文档站"，所以另写了七个页面（观影 / 动态 / 论文 / 项目 / 影视榜单 / 播出 / 浏览），另有一份 `custom.css`。

## 4 内容结构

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

## 5 数据是怎么来的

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

页面上的数字没有一个是我手填的。抓下来的 JSON 提交进仓库，站点构建时直接读——**抓取失败也不会让构建挂掉**，只是数字停留在上一次。影视评分的量纲处理见[豆瓣 10 分、IMDb 10 分、Letterboxd 5 分](/posts/2026/12/media-rating-scales/)；下面几节把每条管线的抓取频率、失败策略与自激循环拆开。

## 6 七类数据，各有各的麻烦

**GitHub（容易）**：Stars 和项目卡片来自 GitHub API。唯一要处理的是本机 `api.github.com` 被 HTTPS 中间人劫持、Python 的证书库不认——脚本里做了降级：urllib 报证书错误就自动改走 `gh api`（细节见[这篇笔记](/notebook/urllib-gh-api-fallback/)）。

**豆瓣（中等，要 cookie）**：观影记录要带登录态抓 `movie.douban.com/people/<id>/collect`。这里有两个坑：

- 豆瓣对连续翻页很敏感，实测过整页返回登录壳、抓到 0 条。所以抓取加了 4 小时节流，两次之间不重复翻
- 海报**不能热链**：`img*.doubanio.com` 直连返回 `418 I'm a teapot`，带 referer 也只给约 1KB 的反盗链页面。现在改成由脚本下载到仓库（约 25 KB/张，270×390），页面引用本地文件——缺图时才回退首字母方块

旧条目改分/改短评不会被时间窗口发现，检测办法见[改了十年前的豆瓣短评](/posts/2026/12/douban-edit-detection/)。

**动态（麻烦，要一个服务）**：豆瓣广播、GitHub 活动、B站投稿这些没有 RSS 的地方，靠[自建 RSSHub](https://docs.rsshub.app/)（Docker 一个容器，宿主 `127.0.0.1:12000` → 容器 1200；原来映射 1200，2026-11 被 Windows 的保留端口段吞掉后改的）转成 JSON 再抓。公共实例直接 403，必须自建（RSSHub, 2026）。豆瓣广播路由只认数字 uid，取 id 的办法见[这篇笔记](/notebook/rsshub-douban-numeric-uid/)。动态页另有两条非抓取来源：豆瓣短评改动 `douban_edits.json`，以及 12-17 新增的本站文章发布/更新记录（读 `content/` 的 `date` / `lastmod`，取最近 10 条）。

**抖音（最麻烦，要借页面）**：RSSHub 那条路由要求先跑 Chromium，标准镜像里没有；接口本身还带签名。最后走的路子是「让页面自己发请求」——Playwright 打开主页，拦它自己的 XHR 响应，签名和 cookie 都由页面处理（Microsoft, 2026）。细节写在这篇[笔记](/notebook/douyin-playwright-intercepted-api/)里。

**论文（反而是最省事的）**：ORCID 提供公开的 JSON 接口，按 ORCID iD 拉一次就有标题、期刊、年份和 DOI，不需要 cookie 也不要浏览器。只取有 DOI 的正式发表条目，投稿中的不会出现。

**影视榜单（中等，另开一个项目）**：15 个流媒体平台（2026-12-01 起，最初为 5 个）的热门/最新加上豆瓣口碑榜，由 `影视热榜监控` 项目每天抓取、写进 `data/media_charts.json`；本站只消费这份 JSON，不自己爬。三套评分的量纲与缺失值怎么处理，见[豆瓣 10 分、IMDb 10 分、Letterboxd 5 分](/posts/2026/12/media-rating-scales/)。

**访问统计（容易，但唯一在构建时抓）**：[GoatCounter](https://www.goatcounter.com/) 的聚合接口——近 30 天浏览量、每日趋势、热门页面。CI 构建时用仓库 Secrets 里的只读 token 抓一次；没有 cookie，也不采集个人信息。每篇文章底部的浏览量也来自这份数据（GoatCounter, 2026）。

## 7 什么时候抓

站点本身是静态的（Hugo, 2026），构建时基本不联网抓数据（唯一例外是访问统计，见下）——那样每次部署都要等、还可能因对方抽风而失败。做法是**数据先落到本机，再提交进仓库**：

```
本机计划任务 ──抓取──► data/*.json ──有变化才 commit──► GitHub ──push 触发──► 部署
```

现在是一条数据同步任务：`ActivitySync` 每 2 小时跑一次（依次抓豆瓣观影、老条目改动、抖音、各平台动态；豆瓣翻页自带 4 小时节流）。原来的每日兜底任务 `DoubanSync` 跑的是同一个脚本，2026-11-30 已并入它。另外 `MediaReleasesMonitor` 每天更新一次影视榜单。都是"数据实质内容没变就不提交"，所以频率再高也不会刷出一堆空 commit。

唯一的例外是访问统计：它的 token 放在 GitHub Secrets 里，由 CI 在构建时抓一次（GitHub, 2026）；抓失败就保留仓库里的上一份 `data/analytics.json`，构建照常。

## 8 一个必须提前堵的自激循环

第一版上线后出现了一个诡异现象：动态页里开始出现"`yanghaod2278827.github.io` 被推送"这类条目，而且越跑越多。

原因很直白——同步脚本每次提交 `data/activity.json`，就是一次 push；GitHub 活动源把这个 push 当成新动态；下一轮抓取于是有了"新数据"，又提交一次……**每 2 小时转一圈**。

堵法是把本站仓库从 GitHub 源里排除掉。这类循环在"自己观察自己"的系统里很常见，写的时候不容易想到，跑起来才现形。

## 9 抓失败怎么办

每个脚本都是"抓不到就保留上一份 JSON，打印警告后正常退出"。构建照常进行，页面只是数字停在上一轮——比让整次部署挂掉好得多，尤其是 CI 里那次抓取只是顺手刷新，真正的数据主力在本机。

cookie 会过期，豆瓣那边过期后抓取返回登录页；日志里能看到 `no items scraped`，重新从浏览器取一次 cookie 写进本地文件就行，代码不用动。

## 10 搜索与归档

站内搜索没有后端：构建时多输出一份 `index.json`（标题、摘要、正文前 800 字），`/search/` 用主题自带的 fuse.js 做纯前端过滤，中文按子串匹配。几十篇文章的索引只有几十 KB，不值当上 Elasticsearch。

归档页由主题按「年 → 月」分组；文章目录、相关文章与暗色模式都是 PaperMod 自带，前几节已经提过。

## 11 部署

推到 GitHub，Actions 自动构建并发布到 Pages（GitHub, 2026）：先跑 `fetch_data.py` 和 `fetch_analytics.py`，再 `hugo --minify --gc`。数据的新鲜度靠本机计划任务：`ActivitySync` 每 2 小时抓观影/动态/抖音，`MediaReleasesMonitor` 每天更新影视榜单，有变化才 commit + push，从而触发一次部署。访问统计是唯一在构建时抓的数据（token 在仓库 Secrets 里）。

---

这个页面本身就是一份文档：想改什么，去仓库里找对应的文件就行。

一句话总结这套设计：**抓取是离线的、提交是有变化的、构建是纯静态的**。三者分开，任何一环挂掉都不会连带另外两环。

## 12 边界与未解

1. **单机 + 自建 RSSHub 前提**：动态源依赖本机 Docker 与端口 12000，换机器或上云要重搭。
2. **新鲜度取决于任务是否真的在跑**：页面"看着正常"不代表在更新，判据是日志时间戳与产物 mtime（cookie 过期会静默停更）。
3. **访问统计是唯一构建时抓取**：依赖 GitHub Secrets 与 GoatCounter 可用；失败保留旧 JSON，数据会滞后一次构建。
4. **自激排除是仓库级规则**：任何会因本站提交而产生新动态的源都必须继续排除，否则循环会回来。
5. **搜索索引只取正文前 800 字**：长文后半段搜不到；文章量到几百篇后 fuse.js 的体验未验证。

## 参考文献

- Atelange, A. (2026). *PaperMod*. https://github.com/adityatelange/hugo-PaperMod
- GitHub. (2026). *GitHub Actions documentation*. https://docs.github.com/en/actions
- GoatCounter. (2026). *API documentation*. https://www.goatcounter.com/help/api
- Hugo. (2026). *Deploy to GitHub Pages*. https://gohugo.io/host-and-deploy/deploy-to-github-pages/
- Microsoft. (2026). *Playwright for Python*. https://playwright.dev/python/
- RSSHub. (2026). *RSSHub documentation*. https://docs.rsshub.app/
