---
title: 为什么我给 Claude Code 写了一个状态栏
slug: why-i-wrote-a-statusline
date: 2026-10-30
lastmod: 2026-12-18
tags: ["Claude Code"]
categories: ["工具"]
cover:
  image: /images/covers/zh/why-i-wrote-a-statusline.png
  hidden: true   # 方形设计封面不适合当 PaperMod 横幅；保留给 og:image
  alt: ""
  caption: ""
summary: 官方报的花费和真实账单差了 69 倍，这件事没法忍。
---

> **摘要**：本文记录给 Claude Code 写一个状态栏的原因与过程。起因是它自带的花费统计对第三方模型套用了 Claude 的价格，同一会话报出 `$45.45`，而按服务商官方价目实际只有 `￥4.66`，差 69 倍，且不报错。另一个更隐蔽的错误是转录文件按 content block 分行写入、每行 `usage` 相同，任何按行累加的统计都会虚高约 2.4 倍。为此写的状态栏做三件事：按 `message.id` 去重、逐请求按当时费率计价、余额与花费同帧更新，并补上峰谷价、缓存命中率与节假日。结论是：写工具的价值在于把「数字为什么错」想清楚。
>
> **关键词**：Claude Code；状态栏；token 计费；去重；第三方 API

## 1 引言

我一直在用 Claude Code 接第三方 API。某天顺手看了一下它自带的花费统计，发现一个很荒谬的事：同一个会话，它说花了 `$45.45`——按当时汇率折合人民币三百多元——而实际按服务商官方价目算只有 `￥4.66`（DeepSeek, 2026）。

差 69 倍。

## 2 为什么差这么多

Claude Code 的成本字段是它自己算的。对于它认识的模型（Anthropic 自家的），这个数字是准的；对于不认识的第三方模型，它会拿 Claude 的价格去套（Anthropic, 2026a）——一个几块钱的模型被按旗舰价格计价，就差出了两个数量级。

这件事的麻烦之处在于：**它不报错**。数字看着很像真的，你不会怀疑，直到某天去对账单。

## 3 还有一个更隐蔽的错

写的时候翻了 Claude Code 的转录文件，发现它对同一个响应会**按 content block 分行写入**——thinking 一行、text 一行、tool_use 一行，每行的 `usage` 字段完全相同。

任何按行统计 token 的工具，都会虚高大约 2.4 倍。市面上几个流行的统计工具都在踩这个坑（ccusage, 2026）。

## 4 所以写了这个

[claude-statusline](https://github.com/yanghaod2278827/claude-statusline) 做三件事：

1. **按 `message.id` 去重**，一个响应只计一次
2. **逐请求按当时费率计价**——同一会话里 09:59 和 10:01 发起的请求，按不同价格算
3. **余额跟着花费同帧变化**，而不是每两分钟才跳一次

顺带把峰谷价和缓存命中率也做了；法定节假日建在价目表里（`peak.holidays` 可配置，已补到 2027 年），长假不会被当成工作日高估。

2.4 倍这件事后来单独写成了[一篇笔记](/notebook/token-bill-ccusage-double-counts/)，把去重口径和验证方法拆开讲了。

2026-11-12 发了 v1.0.0：把峰谷判定钉到计费时区（`peak.utc_offset`）、补了 2027 年节假日、修了余额币种读取，并给仓库加了 Linux/Windows 双平台 CI。

2026-12-17 又加了一段压缩提示：最近 5 个有效轮的延迟中位连续两个窗口超过 20 秒、且上下文 ≥180K 时，状态栏追加红色的「慢 {s}s/轮·建议压」；配套的 `UserPromptSubmit` hook 在下一次提交时提醒带提示词的 `/compact`。规则与回测见[上下文什么时候该压缩](/posts/2026/12/when-to-compact/)。

## 5 一点感想

写完之后看了一圈同类项目，发现这个方向已经有人做过，而且有的做得比我全。但我不后悔——因为**写的过程本身就是把「数字为什么错」这件事想清楚的过程**，这比多一个工具值钱。

如果你也在用第三方 API 跑 Claude Code，装之前先确认一件事：你的服务商真实价目是多少。网上流传的大模型价格表里，有相当一部分是错的。

## 参考文献

- Anthropic. (2026a). *Claude pricing*. https://claude.com/pricing
- Anthropic. (2026b). *Statusline*. https://code.claude.com/docs/en/statusline
- ccusage. (2026). *ccusage*. https://github.com/ccusage/ccusage
- DeepSeek. (2026). *Models and pricing*. https://api-docs.deepseek.com/quick_start/pricing/
