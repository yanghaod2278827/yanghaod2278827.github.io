---
title: 切走终端窗口，仿真就慢了：Windows Terminal 的前台状态与 EcoQoS
slug: terminal-foreground-ecoqos
date: 2026-12-27T15:10:00+08:00
tags: ["Windows", "工具"]
categories: ["工具"]
cover:
  image: /images/covers/zh/terminal-foreground-ecoqos.png
  hidden: true
  alt: ""
  caption: ""
summary: 同一台笔记本上，后台运行的仿真进程会随前台窗口切换而变快变慢：发起仿真的终端在前台时系统 20 个线程全满载，换到另一扇 Windows Terminal 窗口后系统占用从 100% 跌到 54%，8 个能效核线程仍 100%、性能核大多闲置。根因是 Windows 11 按前台状态分配 QoS，Windows Terminal 只把前台状态传给活动标签页的子进程；对单个进程关闭执行速度节流后，其 CPU 从 10.5% 升到 19%。
---

> **摘要**：同一台笔记本上，后台运行的仿真能跑多快，取决于前台是哪扇终端窗口：发起仿真的会话所在终端在前台时，20 个线程全部满载、系统占用 100%；换到另一扇 Windows Terminal 窗口后，系统占用跌到 54%，8 个能效核线程保持 100%，12 个性能核线程大多不到 30%。根因是 Windows 11 按窗口前台状态分配 QoS，而 Windows Terminal 只把前台状态传给活动标签页的子进程，失焦窗口与后台标签页里的进程全部落入后台低优先级桶（EcoQoS），被压到能效核。对单个进程关闭执行速度节流后，其 CPU 从 10.5% 升到 19%。
>
> **关键词**：EcoQoS；Windows Terminal；前台窗口；能效核；进程调度

## 1 引言

2026-12-27 凌晨，一台 i7-12700H（6 个 P 核 + 8 个 E 核，20 线程）的 Windows 11 笔记本上同时开着 5 个 Windows Terminal 窗口，共 12 个 pwsh 标签，每个标签里跑着一个 Claude Code 会话；后台同时有两个 Abaqus `standard.exe`、两个 SYSWELD `systus.exe`，还有 Fluent 与 Rocky。监视工具显示系统 CPU 占用在 54% 与 100% 之间来回跳。

上下浮动与「切换窗口」同步：把前台窗口换到另一扇终端，系统占用就从 100% 掉到 54%；再切回去，又回到 100%。这不是 CPU 不够用，也不是测量工具的错觉。本文先用 A/B 采样复现这个现象，再从 Windows 的 QoS 分档与 Windows Terminal 的前台状态传播找到根因，最后给出三种让长任务满速的做法。Windows Terminal 里的子进程问题还有一类是计划任务弹窗，见[计划任务为什么总在登录后弹窗](/posts/2026/11/scheduled-task-popup-windows/)。

## 2 问题与口径

**表 1　本文要回答的四个问题**

| 问题 | 判据 | 结论 |
|:--|:--|:--|
| 系统占用为什么在 54% 与 100% 之间跳？ | 切换前台窗口，每 0.5 s 采样 | 前台窗口决定后方进程的 QoS 分档 |
| 哪些进程受影响？ | 线程级占用分布与祖先链 | 失焦窗口、后台标签页、最小化窗口里的 console 子进程 |
| 怎么确认不是测量误差？ | 用直接探针改节流状态 | 对单个进程关闭节流后 CPU 从 10.5% 升到 19% |
| 怎么让长任务满速？ | 三种做法对照 | 保持发起会话窗口在前台、关效率模式、按进程解除节流 |

**2.1 口径定义。** 系统 CPU 占用用 `GetSystemTimes`（Microsoft, 2024b）的空闲时间差计算，每 0.5 s 采样一次，口径与 Win11 24H2 之后的任务管理器一致；前台窗口用 `SetForegroundWindow` 在两扇 Windows Terminal 窗口之间切换。本文说的「发起仿真的终端」，指跑着启动这些仿真进程的 Claude Code 会话的那扇终端窗口；「另一扇终端」是同机本会话所在的窗口。

**2.2 测试条件。** 机器为 i7-12700H（6 P 核 + 8 E 核，20 线程），Windows 11 26300，Windows Terminal 1.24.11911。后台进程包括两个 Abaqus `standard.exe`、两个 SYSWELD `systus.exe`、Fluent 与 Rocky。两组状态之间只切换前台窗口，不启停任何进程。

## 3 实测：切到另一扇终端，系统从 100% 掉到 54%

<figure>
<img src="/images/posts/terminal-foreground-ecoqos/zh/fig1-foreground-busy.png" alt="发起会话终端在前台时系统 CPU 占用 100%，另一终端在前台时 54%">
<figcaption>图 1　前台窗口切换时系统 CPU 占用（每 0.5 s 采样）
<p>发起仿真的会话所在终端在前台时，20 个线程全部满载；切到另一扇终端窗口后，占用回落到 54%，再切回去立即恢复。</p>
</figcaption>
<!-- fig-values: 100,54 -->
</figure>

**表 2　两扇终端窗口的前台对照（2026-12-27 凌晨）**

| 前台窗口 | 系统占用与线程分布 | 仿真进程 CPU |
|:--|:--|:--|
| 发起会话终端 | 100%；20 线程全部 100% | standard 20% × 2，systus 16% × 2 |
| 另一扇终端窗口 | 54%；E 核线程 12–19 全 100%，P 核 0–11 大多 < 30% | standard 11.5% × 2，systus 4% × 2 |
| 切回发起会话终端 | 100%；20 线程全部满载 | 还原 |

切到另一扇终端窗口时，占用下降的只有性能核：8 个能效核线程（12–19）仍然全部 100%，12 个性能核线程（0–11）大多低于 30%。仿真进程的 CPU 同步腰斩：每个 `standard.exe` 从 20% 降到 11.5%，`systus.exe` 从 16% 降到 4%。再切回发起仿真的终端，20 个线程立即全部满载。两次切换之间的变化是确定性的、可逆的，排除了 CPU 降频或偶发负载的影响。

## 4 根因：前台状态下发的 QoS 分档

Windows 11 按窗口的前台状态给进程分配 QoS：前台、有焦点的窗口是 High，非焦点或不可见的窗口是 Low，Eco 分档只调度到能效核并选择最低频率（Microsoft Q&A, 2026）。在没有能效核的处理器上看不到这个差别；在这台 6 P + 8 E 的机器上，它就变成了性能核闲置、能效核打满的 54%。

控制台进程的「窗口」不在自己身上，而在宿主终端上。Windows Terminal 从 #19192 与 #20963 两处改动起，把前台状态传给子进程：PR #19192 用一组新 API 把经 handoff 启动的 console 进程与终端窗口关联起来（DHowett, 2025），PR #20963 又把 ConPTY 宿主纳入前台 QoS 组并给活动标签页加 Boost（Nemati, 2026）。结果是：**只有处于前台窗口的活动标签页里的进程**会进入前台分档；失焦窗口、后台标签页、最小化窗口里的 console 子进程，全部落入后台分档。仿真进程的父会话在哪个标签页，由 `claude.exe → cmd → pwsh` 的祖先链决定；所以「切到哪扇 PowerShell 窗口」直接决定了哪些进程能满速。

「是不是 Argus 的测量误差」这个问题也顺手排除了：Argus 用空闲周期法统计全系统占用，与 Win11 24H2 之后的任务管理器同口径（Microsoft, 2024b）；54% 与 100% 是真实的负载差异，线程分布也对得上。

## 5 解除：三种做法与验证

先说验证。对其中一个 `standard.exe` 进程调用 `SetProcessInformation`（Microsoft, 2024a），把 `ProcessPowerThrottling` 的执行速度节流显式关掉（ControlMask=0x1、StateMask=0，Microsoft, 2018），该进程的 CPU 立刻从 10.5% 升到 19%，原本空闲的性能核也忙了起来；把 ControlMask 改回 0 之后又回到 10.5%。这条直接探针说明节流的开关就在进程的 QoS 状态上，与前台的 A/B 结果对得上。

```python
import ctypes
from ctypes import wintypes

PROCESS_POWER_THROTTLING = 4   # ProcessPowerThrottling

class State(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG),
                ("ControlMask", wintypes.ULONG),
                ("StateMask", wintypes.ULONG)]

def set_throttling(pid, off=True):
    h = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, pid)
    s = State(1, 0x1 if off else 0, 0)
    ok = ctypes.windll.kernel32.SetProcessInformation(
        h, PROCESS_POWER_THROTTLING, ctypes.byref(s),
        ctypes.sizeof(s))
    ctypes.windll.kernel32.CloseHandle(h)
    return ok

set_throttling(12345, True)   # ControlMask=1, StateMask=0
```

<figure>
<img src="/images/posts/terminal-foreground-ecoqos/zh/fig2-process-cpu.png" alt="关闭执行速度节流后单个 standard.exe 的 CPU 从 10.5% 升到 19%">
<figcaption>图 2　关闭执行速度节流前后的单进程 CPU（同一个 standard.exe）
<p>默认状态下进程被压在能效核上，CPU 10.5%；ControlMask=0x1、StateMask=0 后升到 19%，改回 ControlMask=0 后回到 10.5%。</p>
</figcaption>
<!-- fig-values: 10.5,19.0 -->
</figure>

**表 3　让长任务满速的三种做法**

| 做法 | 作用范围 | 代价 |
|:--|:--|:--|
| 保持发起会话终端在前台 | 前台窗口活动标签页的子进程 | 窗口不能失焦或最小化 |
| 任务管理器 / Argus 关效率模式 | 单个进程 | 子进程不继承，逐个点 |
| API 解除节流（脚本） | 单个进程，可脚本化 | 子进程不继承，需 Job Object |

两点限制值得写下来。其一，`SetProcessInformation` 的解除**不遗传给子进程**（guillaume86, 2026）：要对整棵进程树生效，得配 Job Object 的 `JOB_OBJECT_MSG_NEW_PROCESS` 通知逐个补调，或者对每个进程单独调。其二，图形界面里最省事的开关是任务管理器或 Argus 进程页右键的「效率模式」，它与系统任务管理器的功能相同。

## 6 判据

1. **后台任务忽然变慢，先看前台窗口。** 在带能效核的 Windows 11 机器上，后台 console 进程被压到能效核，最常见的触发就是宿主终端窗口失焦、切到后台标签页或被最小化。
2. **看线程分布，而不是只看总占用。** 能效核全 100%、性能核闲置，是 EcoQoS 的典型指纹；这时加内存、加线程都没用。
3. **要满速，就把「发起它的那个会话所在终端」留在前台。** 仿真的父会话在哪个标签页由祖先链决定，切到别的窗口都会把它送进后台分档。
4. **脚本化解除只对单个进程生效。** 子进程不继承，需 Job Object 或逐个进程调用。

## 7 边界与未解

- **单机单版本。** 结果来自一台 i7-12700H、Windows 11 26300、Windows Terminal 1.24.11911 的机器；其他终端宿主（conhost、VS Code 集成终端等）的前台状态传播行为没有测。
- **只测了 console 子进程。** 图形界面进程、服务进程是否同样受前台窗口影响，本文没有覆盖。
- **没有测电源状态的影响。** 采样没有区分电源计划与插电/电池状态；在电池模式或省电模式下，后台分档可能更严格。
- **复现脚本在临时目录。** A/B 采样脚本放在系统临时目录，清理后需要按第 2、5 节的 API 重写；本文给的是汇总数字，没有保留逐线程时间序列。
- **A/B 只测了一个回合。** 每 0.5 s 采样的单次切换对照，没有做多次重复与统计检验。

## 8 结论

系统占用在 54% 与 100% 之间跳，不是 CPU 不够用，也不是测量误差：Windows 11 按窗口前台状态分配 QoS，Windows Terminal 只把前台状态传给前台窗口里活动标签页的子进程，失焦窗口里的 console 子进程被送进后台分档，压到 8 个能效核上。知道了这一层，让长任务满速就不必猜：把发起它的终端窗口留在前台，或者对进程显式关闭执行速度节流，并记住这个开关不会遗传给子进程。

## 参考文献

- DHowett. (2025). *Use a new API to propagate foreground state to child processes* (Pull request #19192). GitHub. https://github.com/microsoft/terminal/pull/19192
- guillaume86. (2026). *Windows: hc's programs are power-throttled (EcoQoS), so TUIs like k9s repaint 3-4x slower than in Windows Terminal* (Issue #172). GitHub. https://github.com/herdrdev/herdr-core/issues/172
- Microsoft. (2018). *PROCESS_POWER_THROTTLING_STATE structure (processthreadsapi.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/ns-processthreadsapi-process_power_throttling_state
- Microsoft. (2024a). *SetProcessInformation function (processthreadsapi.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-setprocessinformation
- Microsoft. (2024b). *GetSystemTimes function (processthreadsapi.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes
- Microsoft Q&A. (2026). *32-bit console app works fine on Windows 10, but slows down on Windows 11 when minimized*. Microsoft Learn. https://learn.microsoft.com/en-ca/answers/questions/5808500/32-bit-console-app-works-fine-on-windows-10-but-sl
- Nemati. (2026). *Boost the active OpenConsole host and associate its window QoS* (Pull request #20963). GitHub. https://github.com/microsoft/terminal/pull/20963
