---
title: Wi-Fi 总掉线：从 Netwtw14 事件风暴到 AX211 驱动升级
slug: ax211-wifi-drop
date: 2026-12-27T15:14:00+08:00
tags: ["Windows", "工具"]
categories: ["工具"]
cover:
  image: /images/covers/zh/ax211-wifi-drop.png
  hidden: true
  alt: ""
  caption: ""
summary: 2026-10 与 12 月两次无线掉线排查：同一块 Intel AX211 网卡，先用事件日志里 Netwtw14 的 7021/7003 风暴把无线掉线与服务端故障分开，再把 PnPCapabilities 从 16 改到 24（电源管理命令报成功却无效）、把 23.60.0.10 的驱动升到 24.90.0.3；升级后 17.5 分钟内网卡事件 0 条，网关 ping 均值从 260 ms 降到 75 ms。
---

> **摘要**：一次会话报 DNS 解析失败、单轮耗时 324 秒，既可能是 API 服务端过载，也可能是本机无线掉线。2026-10 与 12 月对同一块 Intel AX211 网卡的两轮排查给出了判别与修法：事件日志里 Netwtw14 的 7021/7003 在 1 分钟内爆发 87 条且没有睡眠事件，说明是无线掉线；电源管理的注册表值 PnPCapabilities 从 16 改到 24 后才真正关掉「允许计算机关闭此设备」；把驱动从 23.60.0.10 升到 24.90.0.3 后 17.5 分钟内网卡事件 0 条，网关 ping 均值从约 260 ms 降到约 75 ms。
>
> **关键词**：无线掉线；Netwtw14；PnPCapabilities；驱动升级；事件日志

## 1 引言

2026-10-15 10:03，一次会话报 `API Error: Can't reach the API server — check your internet or DNS (ENOTFOUND)`，单轮耗时 324 秒。可以怀疑的东西有两个：DeepSeek 服务端过载，或者本机无线掉线。两者的症状都是「会话变慢、工具被拦」，单看报错分不出来。

当天 10:04，无线驱动爆发 87 条 Netwtw14 事件 7021/7003（此前 10 分钟基线只有 2–8 条），而且当时没有任何睡眠事件——判为无线掉线，不是 API 故障。12 月 21 日掉线再次出现，顺着这条线索查下去，牵出了电源管理、周围无线环境和一块过期 17 个月的驱动。如果只是把 Wi-Fi 当「信号不好」，这一层很难看到；机位上合盖挡天线的问题另见[用手机远程控制自己的电脑](/posts/2026/11/remote-control-my-desktop/)。

## 2 问题与口径

**表 1　本文要回答的四个问题**

| 问题 | 判据 | 结论 |
|:--|:--|:--|
| 是 API 服务端故障，还是本机无线掉线？ | 事件日志时间线 | Netwtw14 事件风暴且无睡眠事件，判为无线掉线 |
| 电源管理改了为什么还会掉？ | 注册表 `PnPCapabilities` | 命令报成功但值没变，须改到 24 并复查 |
| 为什么 2.4 GHz 还是慢？ | 驱动版本与周边 BSSID 扫描 | 驱动过旧；位置 5 GHz 覆盖弱、2.4 GHz 信道 1 拥挤 |
| 升级后怎么算修好？ | 事件计数与网关 ping | 17.5 分钟 0 事件；均值 260→75 ms、超时 3/36→0/100 |

**2.1 口径定义。** 事件计数用 `Get-WinEvent` 读 `Netwtw14` 的 7021、7003，`WLAN` 的 8003 与 `Kernel-Power` 的 130/131；驱动版本用 `Get-NetAdapter -Name WLAN | Select DriverVersion,DriverDate` 读取；网关 ping 用每 30 秒 5 个包采样，统计均值、最大值与超时数。

**2.2 网卡与机器。** 网卡是 Intel Wi-Fi 6E AX211 160MHz（驱动文件 `Netwtw14.sys`，接口名 `WLAN`，硬件 ID `PCI\VEN_8086&DEV_51F0&SUBSYS_00948086&REV_01`）。排查开始时的驱动版本是 23.60.0.10（2024-05-17），到 2026-10 已 17 个月没有更新。

## 3 判别：事件日志把无线掉线与服务端故障分开

同一天可能同时存在两种「慢」：服务端过载时分类器 13 次超时、延迟中位从 2 秒升到 130–390 秒；无线掉线时则表现为 `ENOTFOUND` 与单轮几百秒。判别靠时间线而不是单次探测：

**表 2　两种「会话变慢」的事件日志特征**

| 现象 | 事件日志特征 | 判读 |
|:--|:--|:--|
| API ENOTFOUND，单轮 324 秒 | Netwtw14 7021/7003 在 1 分钟内 87 条；无 Kernel-Power 130/131 | 无线掉线或漫游 |
| 会话变慢、工具被拦 | API 服务端过载窗口、分类器超时记录 | API 故障 |

10-15 那一轮属于第一行：事件爆发的时间与报错只差 1 分钟，且没有睡眠事件（Kernel-Power 130/131），排除了笔记本睡眠导致的断网。

## 4 电源管理：命令报成功不等于改到

第一轮做了两件事。其一，把电源计划的无线适配器省电设为最高性能：`powercfg /setdcvalueindex SCHEME_CURRENT 19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 12bbebe6-58d6-4636-95bb-3217ef867c1a 0`，再 `powercfg /setactive SCHEME_CURRENT`——这条只在电池供电时生效，AC 下本来就是 0。其二，关掉「允许计算机关闭此设备以省电」：

- `Disable-NetAdapterPowerManagement -Name WLAN` 返回成功，但 `AllowComputerToTurnOffDevice` 仍然是 Enabled——这个驱动不暴露那条 OID，命令等于空转；
- 真正的开关在注册表：`HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}\0001`（按 `DriverDesc` 找 AX211 那一项）的 `PnPCapabilities` 从 16 改到 24，然后重启网卡；
- 复核要看 `Get-NetAdapterPowerManagement -Name WLAN` 是否显示 Disabled，才算生效。回退值是 16，改前做了备份。

```powershell
$k = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\'
$k += '{4d36e972-e325-11ce-bfc1-08002be10318}\0001'
Set-ItemProperty -Path $k -Name PnPCapabilities -Value 24 -Type DWord
Restart-NetAdapter -Name WLAN -Confirm:$false
Get-NetAdapterPowerManagement -Name WLAN
```

`Restart-NetAdapter` 会让网卡断开几秒（实测自动恢复，链路速率重新协商 172→34→260 Mbps），会话正跑时改要留意。12 月 21 日复发时，`PnPCapabilities` 已经不是 24 而是 **8**——10 月的修复丢了，说明只看「上次改过」不够，每次排查都要重读当前值。改回 24 后，2.4 GHz 发送速率从 13 Mbps 升到 39–116 Mbps，网关 ping 从均值 530–1682 ms、丢包 0–55% 降到均值约 75 ms；但连续采样 4 分钟，2.4 GHz 仍有 100–1350 ms 的毛刺与偶发超时。

## 5 环境与驱动：把 75 ms 再降下来

先看环境。这个位置 5 GHz 覆盖弱（两个 5G ax BSSID 信号 34–50%，RSSI −78/−79），2.4 GHz 信道 1 同时可见 9 个 BSSID。试过把 `RoamingPreferredBandType` 设为 2（Prefer 5GHz）：连上 5 GHz 信道 157、速率 206 Mbps 时网关 ping 平均 4–5 ms、最大 15–23 ms，但 1–2.5 分钟内必掉（8003 断线或「网络被驱动程序断开」）后回落到 2.4 GHz，于是回滚为 0。

再看驱动。从 Intel 的下载页拿到 `WiFi-24.90.0-Driver64-Win10-Win11.exe`（63.25 MB，Authenticode 签名 Intel Corporation），静默安装 `-s`，20:35:47 开始、20:37:30 退出码 0，装成 **24.90.0.3 / 2026-10-25**（原 23.60.0.10）。安装后 `PnPCapabilities` 仍是 24，没有待重启项。

<figure>
<img src="/images/posts/ax211-wifi-drop/zh/fig1-ping-before-after.png" alt="驱动升级前网关 ping 均值约 260 ms，升级后约 75 ms">
<figcaption>图 1　驱动升级前后网关 ping 均值（同一接入点）
<p>升级前 20:06–20:10（36 包）：均值约 260 ms、3 次超时、最大 1350 ms；升级后 20:43–20:55（100 包）：均值约 75 ms、0 次超时、最大 379 ms。</p>
</figcaption>
<!-- fig-values: 260,75 -->
</figure>

效果分两层看。事件层：升级后 17.5 分钟内 Netwtw14 事件 0 条、WLAN 事件 0 条；此前每天有 89–776 条 Netwtw14 事件，周期性 802.1X 重认证每个小时 1–11 次，也全部消失。延迟层：同一接入点，升级前 36 包含 3 次超时、均值约 260 ms、最大 1350 ms；升级后 100 包 0 超时、均值约 75 ms、最大 379 ms。驱动升级把事件风暴与重认证压了下去，剩下的 75 ms 是这个位置 2.4 GHz 信道 1 的拥塞残余，不是驱动能解决的。

## 6 判据

1. **先分清是服务端还是本机。** 看事件时间线：Netwtw14 的 7021/7003 爆发、`WLAN` 8003、有无 Kernel-Power 130/131，比「现在 curl 通不通」可靠得多。
2. **电源管理要改注册表并复核。** 网卡驱动可能不响应 `Disable-NetAdapterPowerManagement`，看 `Get-NetAdapterPowerManagement` 是否显示 Disabled；改 `PnPCapabilities` 前备份，回退值 16。
3. **驱动版本要主动查。** `Get-NetAdapter -Name WLAN | Select DriverVersion,DriverDate`；驱动过旧时事件风暴和周期性重认证会一直存在。
4. **环境与驱动分开归因。** 驱动升级消掉事件，ping 余量再问周边信道与 5 GHz 覆盖；Prefer 5GHz 若导致 1–2.5 分钟内必掉，要回滚。

## 7 边界与未解

- **单机单网卡。** 结论来自一块 Intel AX211（驱动 `Netwtw14.sys`）；其他网卡或 OEM 定制驱动不直接套用。
- **样本量小。** 升级前 36 包、升级后 100 包，且是单次晚间采样；没有做跨天的对照统计。
- **环境结论依赖位置。** 5 GHz 覆盖弱与 2.4 GHz 信道 1 拥挤是当时当地的扫描结果；换位置要重新评估。
- **`PnPCapabilities` 为何从 24 变成 8 未查明。** 12 月复发时发现 10 月的修复丢了，是驱动更新、系统更新还是其他工具改写，没有查清。
- **DNS 仍是单点。** 本机只配了 `114.114.114.114`，没有测试备用解析方案。
- **驱动来源是 Intel 通用包。** 没有与联想 OEM 定制驱动的差异做对比。

## 8 结论

这次排查把「Wi-Fi 慢」拆成了三层：事件日志先回答是不是无线掉线（Netwtw14 风暴、无睡眠事件），注册表与驱动再回答为什么掉（`PnPCapabilities` 24 才生效、驱动 23.60.0.10 太旧），周边扫描回答余下的延迟从哪来（5 GHz 覆盖弱、2.4 GHz 信道 1 拥挤）。驱动升到 24.90.0.3 后事件风暴消失、ping 均值从 260 ms 降到 75 ms；剩下那 75 ms 属于环境，不是还能靠改设置消掉的。

## 参考文献

- Intel. (2026). *Intel Wireless Wi-Fi Drivers for Windows 10 and Windows 11*. https://www.intel.com/content/www/us/en/download/19351/wireless-ax200-ax201-9260-8265-7265-bluetooth-driver-for-windows-10-and-windows-11.html
- Microsoft. (2016). *Get-NetAdapterPowerManagement*. Microsoft Learn. https://learn.microsoft.com/en-us/powershell/module/netadapter/get-netadapterpowermanagement
- Microsoft. (2017). *Powercfg command-line options*. Microsoft Learn. https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/powercfg-command-line-options
