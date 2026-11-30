---
title: Browse
slug: browse
layout: browse
date: 2026-11-30
summary: Site analytics — views over the last 30 days, top pages, and a daily trend.
---

## Analytics is not configured yet

This page uses [GoatCounter](https://www.goatcounter.com/) — free, cookie-free, and it does not collect personal data.

Four steps to enable it:

1. Sign up for GoatCounter and note your site code (e.g. `yanghao`);
2. Set `code = "yanghao"` under `[params.goatcounter]` in `hugo.toml`;
3. Create an API token in GoatCounter settings, then add two repository secrets:
   `GOATCOUNTER_SITE` (e.g. `https://yanghao.goatcounter.com`) and `GOATCOUNTER_TOKEN`;
4. Re-run the Actions workflow (or wait for the daily build) — this page will then show views, top pages and the daily trend.

Until a code is set, no analytics script is loaded anywhere on the site.
