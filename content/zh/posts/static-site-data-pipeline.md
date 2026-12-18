---
title: 静态站点的数据从哪来
slug: static-site-data-pipeline
date: 2026-11-20
lastmod: 2026-12-18
tags: ["建站", "自动化"]
categories: ["建站"]
cover:
  image: /images/covers/zh/static-site-data-pipeline.png
  hidden: true
  alt: ""
  caption: ""
summary: 页面上那些数字没有一个是手填的：七类数据、一条本机同步任务、构建时抓一次统计，以及一个必须提前堵住的自激循环。
---

> **摘要**：本站数字没有一个是手填的。本文拆开数据管线：GitHub、豆瓣、动态、抖音、论文、影视榜单与访问统计七类数据各自怎么抓、有哪些坑；数据先落到本机，由两小时一次的计划任务在有变化时提交，构建时直接读 JSON；访问统计是唯一在构建时抓的，失败就沿用上一份。文中还说明了一个必须提前堵住的自激循环：同步提交会产生 GitHub 动态，排除不当就每两小时转一圈。失败策略是抓不到就保留旧 JSON、正常退出。结论：抓取离线、提交按变化、构建纯静态。
>
> **关键词**：静态站点；Hugo；数据管线；GitHub Actions；网页抓取

## 1 引言

这是[建站那篇](/posts/2026/10/how-this-site-is-built/)的续集。上次只说了"数字由脚本生成"，这次把整条链路拆开：数据从哪抓、什么时候抓、抓失败怎么办。

## 2 七类数据，各有各的麻烦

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

## 3 什么时候抓

站点本身是静态的（Hugo, 2026），构建时基本不联网抓数据（唯一例外是访问统计，见下）——那样每次部署都要等、还可能因对方抽风而失败。做法是**数据先落到本机，再提交进仓库**：

```
本机计划任务 ──抓取──► data/*.json ──有变化才 commit──► GitHub ──push 触发──► 部署
```

现在是一条数据同步任务：`ActivitySync` 每 2 小时跑一次（依次抓豆瓣观影、老条目改动、抖音、各平台动态；豆瓣翻页自带 4 小时节流）。原来的每日兜底任务 `DoubanSync` 跑的是同一个脚本，2026-11-30 已并入它。另外 `MediaReleasesMonitor` 每天更新一次影视榜单。都是"数据实质内容没变就不提交"，所以频率再高也不会刷出一堆空 commit。

唯一的例外是访问统计：它的 token 放在 GitHub Secrets 里，由 CI 在构建时抓一次（GitHub, 2026）；抓失败就保留仓库里的上一份 `data/analytics.json`，构建照常。

## 4 一个必须提前堵的自激循环

第一版上线后出现了一个诡异现象：动态页里开始出现"`yanghaod2278827.github.io` 被推送"这类条目，而且越跑越多。

原因很直白——同步脚本每次提交 `data/activity.json`，就是一次 push；GitHub 活动源把这个 push 当成新动态；下一轮抓取于是有了"新数据"，又提交一次……**每 2 小时转一圈**。

堵法是把本站仓库从 GitHub 源里排除掉。这类循环在"自己观察自己"的系统里很常见，写的时候不容易想到，跑起来才现形。

## 5 抓失败怎么办

每个脚本都是"抓不到就保留上一份 JSON，打印警告后正常退出"。构建照常进行，页面只是数字停在上一轮——比让整次部署挂掉好得多，尤其是 CI 里那次抓取只是顺手刷新，真正的数据主力在本机。

cookie 会过期，豆瓣那边过期后抓取返回登录页；日志里能看到 `no items scraped`，重新从浏览器取一次 cookie 写进本地文件就行，代码不用动。

## 6 搜索索引也是构建时生成的

站内搜索没有后端：构建时多输出一份 `index.json`（标题、摘要、正文前 800 字），`/search/` 用它做纯前端过滤。几十篇文章的索引只有几十 KB，不值当上 Elasticsearch。

---

一句话总结这套设计：**抓取是离线的、提交是有变化的、构建是纯静态的**。三者分开，任何一环挂掉都不会连带另外两环。

## 7 边界与未解

1. **单机 + 自建 RSSHub 前提**：动态源依赖本机 Docker 与端口 12000，换机器或上云要重搭。
2. **新鲜度取决于任务是否真的在跑**：页面"看着正常"不代表在更新，判据是日志时间戳与产物 mtime（cookie 过期会静默停更）。
3. **访问统计是唯一构建时抓取**：依赖 GitHub Secrets 与 GoatCounter 可用；失败保留旧 JSON，数据会滞后一次构建。
4. **自激排除是仓库级规则**：任何会因本站提交而产生新动态的源都必须继续排除，否则循环会回来。
5. **搜索索引只取正文前 800 字**：长文后半段搜不到；文章量到几百篇后 fuse.js 的体验未验证。

## 参考文献

- GitHub. (2026). *GitHub Actions documentation*. https://docs.github.com/en/actions
- GoatCounter. (2026). *API documentation*. https://www.goatcounter.com/help/api
- Hugo. (2026). *Deploy to GitHub Pages*. https://gohugo.io/host-and-deploy/deploy-to-github-pages/
- Microsoft. (2026). *Playwright for Python*. https://playwright.dev/python/
- RSSHub. (2026). *RSSHub documentation*. https://docs.rsshub.app/
