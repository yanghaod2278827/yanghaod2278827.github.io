---
title: gallery-dl 的两种静默失败：全空与挂死
slug: gallery-dl-silent-failures
date: 2026-12-06T12:10:00+08:00
lastmod: 2026-12-18
tags: ["网页抓取", "数据核验"]
categories: ["工具"]
cover:
  image: /images/covers/zh/gallery-dl-silent-failures.png
  hidden: true
  alt: ""
  caption: ""
summary: 一种是所有账号「0 条」还返回 0，一种是进程挂在 CLOSE_WAIT 永不超时；两种都不报错，封装脚本只会原地重试。
---

> **摘要**：gallery-dl 有两种「看起来成功、实际什么也没做」的失败。第一种：X 修改前端资源名后，所有账号枚举都返回 0 条，退出码仍是 0；第二种：经代理枚举时进程挂在 `CLOSE_WAIT`，CPU 几乎不动、十几分钟零推进。前者是库层面的接口失效，后者是缺少 subprocess 级超时。本文给出两条可复现的判据、升级与超时两套修法，以及为什么不能只看封装脚本的汇总。
>
> **关键词**：gallery-dl；静默失败；CLOSE_WAIT；超时；抓取

## 1 引言

批量抓取最危险的失败不是报错，是**不报错**。gallery-dl 我遇到过两次：一次所有账号都返回「0 条」，一次进程挂在代理连接上再也不动。两次的退出码都很体面，日志也没有异常。

## 2 第一种：所有账号 0 条，退出码还是 0

X 前端改了一次资源文件名，旧版 gallery-dl 的 transaction-key 初始化开始 404。它没有抛异常，而是把错误包成合法 JSON（gallery-dl, 2026）：

```text
[[-1, {"error":"HttpError","message":
  "'404 Not Found' for '.../ondemand.s.*.js'"}]]}]
```

封装脚本只读 `aweme_list` 之类的字段，读不到就记 0 条；0 条又被当成「今天没更新」。于是十几个账号全部「没有新增」，巡检照常返回成功。

## 3 判据与修法

不要看封装脚本的汇总，任选一个账号手工跑原始命令：

```bash
gallery-dl --cookies <cookies.txt> \
  --proxy http://127.0.0.1:<端口> \
  --range 1-3 -j "https://x.com/id:<uid>/media"
```

输出里出现 `"error": "HttpError"` 且指向 `ondemand.s.*.js`，就是库失效，不是账号没更新。（`--proxy` 是当时代理模式的写法；2026-12-12 起本机改为 VPN 全局直连，直连时去掉该参数即可。）

修法是升级：

```bash
python3 -m pip install --upgrade gallery-dl
```

2026-11-26 实测 **1.32.9 → 1.32.21** 即恢复，单账号复测从 0 条变回正常多条。

## 4 两个连带现象，别误判

- **升级后同一账号的媒体总数会变**：新版对已删/不可见帖的过滤更准，不是博主删帖
- **旧版会把某些账号卡在固定条数**：例如某个账号卡在 722 条，被当成「X 限流」；新版返回 800 条。旧结论要复核

## 5 第二种：挂在 CLOSE_WAIT

另一次是多账号反复卡死：gallery-dl 的工作进程连接停在 `127.0.0.1:<代理端口>` 的 `CLOSE_WAIT`，CPU 累计不到 3 秒，十几分钟零推进，日志停在「===== 账号 =====」的下一行。

根因不在 gallery-dl 的参数，而在调用方：`subprocess.run(cmd, capture_output=True)` **没有 timeout**。gallery-dl 自己的 `--http-timeout`（默认 30 秒）只管建连与读超时，对「对端半关闭后一直等」这种情况不生效（Python Software Foundation, 2026）。真正兜底的必须是 subprocess 级超时。

## 6 判据与根治

判据（用 `psutil` 查子进程）：

- `net_connections` 里出现 `CLOSE_WAIT`
- `cpu_times` 累计 < 3 秒
- 存活 > 3 分钟

三条同时成立就判定卡死。根治写法是给整棵进程树设上限：

```python
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
out, err = proc.communicate(timeout=600)
```

超时后 `taskkill /F /T` 结束整棵进程树并抛 `RuntimeError`，交给外层既有的 3 次重试接上。2026-11-27 上线后，单账号冒烟通过；另配了一个 20 秒扫一次的看门狗兜底。

## 7 共同点：封装的汇总会骗人

两次失败都败在同一件事上——**外层脚本把「没有结果」当成了「没有变化」**。

- 0 条 → 重试同一条坏路径，重试三次也修不了库层面的问题
- 挂死 → 没有超时就不会返回，整轮巡检无限期停住

所以判据必须落在**原始命令的输出和进程状态**上，而不是封装脚本的汇总数字。

## 8 判据

「全平台、全账号 0 新增」不是业务结论，是通道故障信号：先手工跑一次原始 gallery-dl，看到 `ondemand.s.*.js` 404 就升级；进程超过 3 分钟、CPU 不到 3 秒且连接停在 `CLOSE_WAIT`，就杀进程树并给调用方补上 subprocess 级超时。

## 参考文献

- gallery-dl. (2026). *gallery-dl documentation*. https://github.com/mikf/gallery-dl
- Python Software Foundation. (2026). *subprocess — Subprocess management*. https://docs.python.org/3/library/subprocess.html
