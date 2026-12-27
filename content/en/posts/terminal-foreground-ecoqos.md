---
title: "When the terminal loses focus, simulations slow down: Windows Terminal foreground state and EcoQoS"
slug: terminal-foreground-ecoqos
date: 2026-12-27T15:10:00+08:00
tags: ["Windows", "Tools"]
categories: ["Tools"]
cover:
  image: /images/covers/en/terminal-foreground-ecoqos.png
  hidden: true
  alt: ""
  caption: ""
summary: "On one laptop, background simulations speed up or slow down with whichever terminal window is in the foreground: with the launching session's terminal focused, all 20 threads run at full load and system CPU sits at 100%; switch to another Windows Terminal window and the figure drops to 54%, with the eight E-core threads still at 100% while most P-core threads idle. Windows 11 assigns QoS by foreground state, and Windows Terminal passes foreground state only to the active tab's child processes. Opting one process out of execution-speed throttling raised its CPU from 10.5% to 19%."
---

> **Abstract**: On one laptop, how fast a background simulation runs depends on which terminal window has focus. With the launching session's terminal in the foreground, all 20 threads run at full load and system CPU reads 100%. Switch to another Windows Terminal window and it drops to 54%: the eight E-core threads stay at 100% while the twelve P-core threads mostly sit below 30%. The cause is that Windows 11 assigns QoS by window foreground state and Windows Terminal passes that state only to the active tab's child processes, so processes in unfocused windows or background tabs fall into the background bucket (EcoQoS) and are pinned to efficiency cores. Opting a single process out of execution-speed throttling raised its CPU from 10.5% to 19%.
>
> **Keywords**: EcoQoS; Windows Terminal; foreground window; efficiency cores; process scheduling

## 1 Introduction

In the early hours of 2026-12-27, a Windows 11 laptop with an i7-12700H (six P-cores plus eight E-cores, 20 threads) had five Windows Terminal windows open, twelve pwsh tabs in all, each running a Claude Code session. In the background, two Abaqus `standard.exe` processes, two SYSWELD `systus.exe` processes, Fluent and Rocky were running. A monitoring tool reported system CPU swinging between 54% and 100%.

The swing tracked window switching: bring another terminal window to the foreground and system CPU fell from 100% to 54%; switch back and it returned to 100%. The CPU was not saturated, and the measurement was not an artefact. This article first reproduces the effect with an A/B sample, then traces it to Windows QoS classes and the way Windows Terminal propagates foreground state, and finally lists three ways to keep long jobs at full speed. Another Windows Terminal child-process problem — pop-up windows from scheduled tasks — is covered in [Why scheduled tasks pop up terminals at logon](/en/posts/2026/11/scheduled-task-popup-windows/).

## 2 Questions and definitions

**Table 1　Four questions this article answers**

| Question | Test | Answer |
|:--|:--|:--|
| Why does system CPU swing between 54% and 100%? | Switch the foreground window, sample every 0.5 s | The foreground window sets the QoS class of processes behind it |
| Which processes are affected? | Per-thread load and the ancestor chain | Console children in unfocused windows, background tabs and minimized windows |
| How do we know it is not a measurement artefact? | Change the throttling state with a direct probe | Opting one process out raised its CPU from 10.5% to 19% |
| How can long jobs run at full speed? | Comparison of three fixes | Keep the launching terminal in the foreground; turn off efficiency mode; opt out per process |

**2.1 Definitions.** System CPU load is computed from the idle-time delta of `GetSystemTimes` (Microsoft, 2024b), sampled every 0.5 s, the same measure Windows 11 24H2 and later use in Task Manager. The foreground window is switched between two Windows Terminal windows with `SetForegroundWindow`. The "launching terminal" is the terminal window running the Claude Code session that started these simulation processes; the "other terminal" is the window of the session that conducted the test.

**2.2 Test conditions.** The machine is an i7-12700H (six P-cores, eight E-cores, 20 threads) on Windows 11 build 26300 with Windows Terminal 1.24.11911. The background load consists of two Abaqus `standard.exe` processes, two SYSWELD `systus.exe` processes, Fluent and Rocky. Between the two states only the foreground window changes; no process is started or stopped.

## 3 Measurements: switching to the other terminal drops system CPU from 100% to 54%

<figure>
<img src="/images/posts/terminal-foreground-ecoqos/en/fig1-foreground-busy.png" alt="System CPU is 100% with the launching terminal in front and 54% with the other terminal in front">
<figcaption>Figure 1　System CPU load while the foreground window switches (sampled every 0.5 s)
<p>With the launching session's terminal focused, all 20 threads are fully loaded. Switching to the other terminal window drops the figure to 54%, and switching back restores it at once.</p>
</figcaption>
<!-- fig-values: 100,54 -->
</figure>

**Table 2　Foreground comparison of the two terminal windows (early 2026-12-27)**

| Foreground window | System load and thread spread | Simulation process CPU |
|:--|:--|:--|
| Launching terminal | 100%; all 20 threads at 100% | standard 20% × 2, systus 16% × 2 |
| Other terminal window | 54%; E-core threads 12–19 all at 100%, P-core threads 0–11 mostly < 30% | standard 11.5% × 2, systus 4% × 2 |
| Back to launching terminal | 100%; all 20 threads loaded | Restored |

With the other terminal in front, only the P-cores go idle: the eight E-core threads (12–19) remain at 100%, while the twelve P-core threads (0–11) mostly stay below 30%. Simulation CPU falls in step: each `standard.exe` drops from 20% to 11.5%, `systus.exe` from 16% to 4%. Switch back to the launching terminal and all 20 threads are loaded again at once. The change is deterministic and reversible, which rules out frequency scaling or incidental load.

## 4 Root cause: QoS classes handed down from the foreground window

Windows 11 assigns QoS by the foreground state of a window: a focused foreground window is High, a non-focused or invisible window is Low, and the Eco class schedules only on efficiency cores at the lowest frequency (Microsoft Q&A, 2026). Processors without efficiency cores never show the difference; on this 6P+8E machine it becomes the 54% with idle P-cores and busy E-cores.

A console process does not own a window; its window belongs to the hosting terminal. Windows Terminal started propagating foreground state to child processes with two changes. PR #19192 links console processes launched through handoff to the terminal window with a new set of APIs (DHowett, 2025), and PR #20963 adds the ConPTY host to the foreground QoS group and boosts the active tab (Nemati, 2026). The result: **only processes in the active tab of the foreground window** enter the foreground class; console children in unfocused windows, background tabs and minimized windows all fall into the background class. Which tab the parent session sits in is decided by the `claude.exe → cmd → pwsh` ancestor chain, so "which PowerShell window is in front" directly decides which processes run at full speed.

The question of an Argus measurement artefact is settled too: Argus computes whole-system load with the idle-cycle method, the same as Task Manager on Windows 11 24H2 and later (Microsoft, 2024b). The 54% and the 100% are real load differences, and the per-thread split agrees.

## 5 Opting out: three fixes and a direct probe

Start with the probe. Calling `SetProcessInformation` (Microsoft, 2024a) on one of the `standard.exe` processes to turn off execution-speed throttling in `ProcessPowerThrottling` (ControlMask=0x1, StateMask=0; Microsoft, 2018) raised that process's CPU from 10.5% to 19% at once, and the previously idle P-cores became busy. Setting ControlMask back to 0 returned it to 10.5%. This direct probe shows the throttle sits in the process's QoS state and agrees with the foreground A/B result.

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
<img src="/images/posts/terminal-foreground-ecoqos/en/fig2-process-cpu.png" alt="One standard.exe process goes from 10.5% to 19% CPU when execution-speed throttling is turned off">
<figcaption>Figure 2　Single-process CPU before and after disabling execution-speed throttling (same standard.exe)
<p>Throttled by default to the efficiency cores, the process reads 10.5% CPU; with ControlMask=0x1 and StateMask=0 it rises to 19%, and returning ControlMask to 0 brings it back to 10.5%.</p>
</figcaption>
<!-- fig-values: 10.5,19.0 -->
</figure>

**Table 3　Three ways to keep long jobs at full speed**

| Fix | Scope | Cost |
|:--|:--|:--|
| Keep the launching terminal in the foreground | All children of the active tab in that window | The window cannot lose focus or be minimized |
| Turn off efficiency mode in Task Manager / Argus | One process | Not inherited by children; must be done per process |
| Opt out with `SetProcessInformation` | One process, scriptable | Not inherited by children; a Job Object is needed to cover the tree |

Two limits are worth recording. First, the `SetProcessInformation` opt-out is **not inherited by child processes** (guillaume86, 2026): covering a whole process tree requires a Job Object with `JOB_OBJECT_MSG_NEW_PROCESS` notifications to opt in each new child, or a separate call for every process. Second, the simplest switch in a GUI is the "efficiency mode" toggle on the process page of Task Manager or Argus, which does the same as Task Manager's own control.

## 6 Tests

1. **When a background job suddenly slows down, look at the foreground window first.** On Windows 11 machines with efficiency cores, the most common trigger for background console processes being pinned to E-cores is the hosting terminal losing focus, moving to a background tab or being minimized.
2. **Read the thread spread, not just the total.** Efficiency cores at 100% with idle P-cores is the EcoQoS fingerprint; more memory or more threads will not help.
3. **To run at full speed, keep the terminal that launched the job in the foreground.** The parent session's tab is fixed by the ancestor chain, and any other window puts it in the background class.
4. **A scripted opt-out applies to one process at a time.** Children do not inherit it; use a Job Object or call it per process.

## 7 Limits and open questions

- **One machine, one version.** The results come from one i7-12700H on Windows 11 build 26300 with Windows Terminal 1.24.11911; other terminal hosts (conhost, the VS Code integrated terminal and so on) were not tested for foreground propagation.
- **Console children only.** Whether GUI processes and services respond to the foreground window the same way is not covered here.
- **Power state not varied.** The samples did not separate power plans or AC/battery state; on battery or in power-saver mode the background class may be stricter.
- **Reproduction scripts lived in the temp folder.** The A/B sampling scripts were kept in the system temp directory and would have to be rewritten from the APIs in Sections 2 and 5 after cleanup; the article reports summary figures, not per-thread time series.
- **One A/B round.** The 0.5 s sampling compared a single switch, without repeated runs or a statistical test.

## 8 Conclusion

System CPU swinging between 54% and 100% is neither saturation nor measurement error. Windows 11 hands down QoS from the foreground window, Windows Terminal propagates that state only to the active tab of the foreground window, and console children in unfocused windows land in the background class on the eight efficiency cores. Once that layer is known, keeping long jobs fast needs no guessing: leave the launching terminal window in the foreground, or explicitly disable execution-speed throttling for the process — and remember that the opt-out is not inherited by its children.

## References

- DHowett. (2025). *Use a new API to propagate foreground state to child processes* (Pull request #19192). GitHub. https://github.com/microsoft/terminal/pull/19192
- guillaume86. (2026). *Windows: hc's programs are power-throttled (EcoQoS), so TUIs like k9s repaint 3-4x slower than in Windows Terminal* (Issue #172). GitHub. https://github.com/herdrdev/herdr-core/issues/172
- Microsoft. (2018). *PROCESS_POWER_THROTTLING_STATE structure (processthreadsapi.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/ns-processthreadsapi-process_power_throttling_state
- Microsoft. (2024a). *SetProcessInformation function (processthreadsapi.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-setprocessinformation
- Microsoft. (2024b). *GetSystemTimes function (processthreadsapi.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes
- Microsoft Q&A. (2026). *32-bit console app works fine on Windows 10, but slows down on Windows 11 when minimized*. Microsoft Learn. https://learn.microsoft.com/en-ca/answers/questions/5808500/32-bit-console-app-works-fine-on-windows-10-but-sl
- Nemati. (2026). *Boost the active OpenConsole host and associate its window QoS* (Pull request #20963). GitHub. https://github.com/microsoft/terminal/pull/20963
