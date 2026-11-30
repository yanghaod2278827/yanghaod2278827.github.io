---
title: 浏览
slug: browse
layout: browse
date: 2026-11-30
summary: 本站的访问统计：近 30 天浏览量、热门页面与每日趋势。
---

## 还没有启用访问统计

这个页面用 [GoatCounter](https://www.goatcounter.com/) 统计访问量：免费、无 cookie、不采集个人信息。

配置只需四步：

1. 注册 GoatCounter，得到站点代码（形如 `yanghao`）；
2. 在 `hugo.toml` 的 `[params.goatcounter]` 里填 `code = "yanghao"`；
3. 在 GoatCounter 的设置页创建 API token，然后在 GitHub 仓库的 Secrets 里加两项：
   `GOATCOUNTER_SITE`（如 `https://yanghao.goatcounter.com`）与 `GOATCOUNTER_TOKEN`；
4. 重跑一次 Actions（或等每日自动构建），本页就会出现浏览量、热门页面与每日趋势。

在填好之前，全站不会加载任何统计脚本。
