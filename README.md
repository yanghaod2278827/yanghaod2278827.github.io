# personal-site

个人站：博客 + 技术笔记 + 观影 + 动态时间线 + 论文 + 项目卡片 + 访问统计。

**Hugo + [PaperMod](https://github.com/adityatelange/hugo-PaperMod) 主题**构建，GitHub Pages 托管；站内数据（GitHub 仓库信息、豆瓣观影、各平台动态）全部由脚本抓取，没有手填的数字。

站点是双语的：中文在根路径，英文在 `/en/`。

## 本地跑

```bash
hugo server -D          # http://localhost:1313，改文件秒级刷新
hugo --gc --minify      # 生产构建到 public/
```

Hugo 需要 **extended 版**（主题用到 SCSS 处理），版本与 CI 一致（当前 0.169.0）。

抓取脚本除标准库外只依赖 Playwright（抖音、封面生成、截图预览会用到）：

```bash
pip install -r requirements.txt
python -m playwright install chromium     # 首次约 150 MB；CI 不跑这些脚本，不需要
```

## 数据脚本

`data/` 下的 JSON 全部由脚本生成、**随仓库提交**（没有数据时站点用旧数据照常构建）：github / projects（`fetch_data.py`）、douban（`fetch_douban.py`）、douban_edits（`scan_douban_edits.py`）、activity（`fetch_activity.py`）、douyin（`fetch_douyin.py`）、publications（`fetch_orcid.py`）、analytics（`fetch_analytics.py`）各有产出脚本；`media_charts.json` 与 `tv_schedule.json` 由外部项目 `Projects/影视热榜监控` 的每日任务写入；另有 `profile.json` 为早期遗留、当前无模板引用。

```bash
python3 scripts/fetch_data.py      # GitHub 仓库 → data/github.json + data/projects.json
python3 scripts/fetch_douban.py    # 豆瓣「看过」→ data/douban.json（需要豆瓣 cookie）
python3 scripts/scan_douban_edits.py --pages 8   # 轮转扫描全量书影音改动 → data/douban_edits.json（需要豆瓣 cookie）
python3 scripts/fetch_activity.py  # 各平台动态 → data/activity.json（需要本机 RSSHub）
python3 scripts/fetch_orcid.py     # ORCID 公开记录 → data/publications.json
python3 scripts/fetch_douyin.py    # 抖音主页作品 → data/douyin.json（Playwright + cookie）
python3 scripts/fetch_analytics.py # GoatCounter 访问统计 → data/analytics.json（需要 API token）
python3 scripts/make_covers.py     # 生成文章/项目封面 PNG → static/images/covers/
```

- **豆瓣**：cookie 走环境变量 `DOUBAN_COOKIE` 或 `~/douban_cookie.txt`（不进仓库）
- **动态**：读本机自建的 RSSHub（**宿主 `127.0.0.1:12000` → 容器 1200**；1200 落在 Windows Hyper-V 保留段，publish 不进去），源包括豆瓣广播、GitHub、B站；**本站仓库的 push 被排除**，否则「同步脚本提交数据 → 部署 → 新 push 事件 → 再提交」会自激
- **抖音**：不能在 RSSHub 里跑（该路由要 Puppeteer），改由 `fetch_douyin.py` 用 Playwright 打开主页、拦截页面自己发出的作品接口；cookie 放 `~/douyin_cookies.txt`（Netscape 格式，不进仓库）
- **论文**：`fetch_orcid.py` 读 ORCID 公开记录，只会有正式发表、带 DOI 的条目
- **抓取失败**会保留旧 JSON：CI 跑的 `fetch_data.py` / `fetch_analytics.py` 失败时退出 0，不会让构建失败；其余本地脚本失败时非零退出，由本机计划任务记录日志

## 改内容

| 想改什么 | 改哪里 |
|:---|:---|
| 站点标题、菜单、tagline、首页自我介绍 | `hugo.toml` |
| 首页社交按钮（GitHub / B站 / 抖音 / Email / 豆瓣 / ORCID / ResearchGate / Google Scholar / RSS） | `hugo.toml` 的 `[[languages.*.params.socialIcons]]`（中英各一份） |
| 关于页 | `content/zh/about.md`（英文 `content/en/about.md`） |
| 博客 / 技术笔记 | `content/zh/{posts,notebook}/`（英文对应 `content/en/`） |
| 观影 / 动态页的文案 | `content/{zh,en}/{movies,activity}/_index.md` |
| 界面文案（导航、按钮、空状态） | `i18n/zh.toml` + `i18n/en.toml`（缺 key 时回落到主题的 `i18n/zh.yaml`） |
| 自写页面（观影/动态/项目）样式 | `assets/css/custom.css` |
| 主题配色 | 同样写在 `assets/css/custom.css`（本站没有 `assets/css/extended/`），**不要改 `themes/PaperMod/`** |

**双语约定**：一篇内容要同时出现在两种语言里，两边的相对路径和 `slug` 必须一致（`content/zh/posts/foo.md` ↔ `content/en/posts/foo.md`），否则语言切换器认不出译文，只能跳回对方首页。

**封面**：文章用 `cover.image`，项目读 `data/projects.json`。文章封面是 1200×1200 方图，需设 `cover.hidden: true`（方形设计图当 PaperMod 横幅会撑满整屏），隐藏后仍会用于 `og:image`；项目卡是 16:9，封面也按 16:9 生成。

**文章格式**：博客统一采用「轻量学术论文体」——摘要 + 关键词、`## 1 引言` 起顺序编号、表格加 `表 n` 题注、参考文献用 APA 7 并在正文标注作者-年份（中文 `（作者, 年份）`，英文 `(Author, Year)`）。技术笔记不强制。

## 结构

```
content/zh/           中文内容（根路径）
content/en/           英文内容（/en/ 前缀）
  ├─ posts/           博客，按日期倒序
  ├─ notebook/        技术笔记
  ├─ movies/          观影（数据来自 data/douban.json）
  ├─ activity/        动态时间线（data/activity.json）
  ├─ projects/        项目卡片（data/projects.json）
  ├─ browse/          访问统计（data/analytics.json + GoatCounter API）
  ├─ archives/        归档（主题布局，年 → 月分组）
  └─ search/          站内搜索（主题布局，fuse.js）
data/                 JSON 数据，模板里用 hugo.Data.xxx 读
layouts/_default/     主题没有的页面：activity / browse / charts / movies / projects / publications / schedule
layouts/shortcodes/   正文里插数据：home-stats / bio-box / douban-stats / activity-stats / charts-stats / pub-link
assets/css/custom.css 自写页面的补充样式（时间线、浏览、版权等）
themes/PaperMod/      主题（vendored，非 submodule；升级＝整目录覆盖）
scripts/              抓数据、生成封面、截图预览
```

## 访问统计

用 [GoatCounter](https://www.goatcounter.com/)（无 cookie、不采集个人信息）：

- 计数脚本在 `layouts/partials/extend_head.html`，仅当 `hugo.toml` 的 `[params.goatcounter] code` 非空时注入；
- `/browse/` 页面读 GoatCounter API 的数据：近 30 天浏览量、每日趋势、热门页面；
- 每篇文章/笔记底部显示该页浏览量（数据来自 `data/analytics.json`，随构建刷新）；
- CI 需要仓库 Secrets：`GOATCOUNTER_SITE`、`GOATCOUNTER_TOKEN`（只读统计即可）。

## 站内搜索

首页模板额外输出一份 `index.json`（`[outputs] home = [..., "JSON"]`），`/search/` 用它做纯前端过滤，中英文都按子串匹配。

## 部署

推到 `main` → Actions 自动构建（`fetch_data.py` → `fetch_analytics.py` → `hugo --minify --gc`）→ GitHub Pages。

首次启用：仓库 Settings → Pages → Source 选 **GitHub Actions**。

数据的新鲜度靠本机计划任务（豆瓣观影 / 动态），它们定时跑脚本、有变化才 commit + push，从而触发一次部署。

## 参考

这个站的版式与结构不是原创设计，参考的是两个个人站：

- **[Lilian Weng（翁荔）](https://lilianweng.github.io/)** —— 通过她的个人站第一次知道 PaperMod；本站的 Hugo + PaperMod 组合与整体版式基调沿用这个选择（她的站实测也是 Hugo 0.163 + PaperMod）。
- **[DIYgod](https://diygod.cc/)** —— 结构上的参考（RSSHub / xLog 的作者）：内容按主题拆成自定义集合、页面上的数字交给脚本生成、主题源码直接放进仓库而不是装成依赖。

主题本身是 [PaperMod](https://github.com/adityatelange/hugo-PaperMod)，按 MIT 分发，版权归原作者。

## License

代码与模板按 MIT 分发（见 [LICENSE](LICENSE)）；**文章与技术笔记采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)**（署名、非商业、相同方式共享），每篇底部有声明与原文链接。

> 主题 `themes/PaperMod/` 按它自己的 [MIT 许可](themes/PaperMod/LICENSE) 分发。
