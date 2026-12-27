---
title: 批量静默卸载 27 个软件：卸载器开关、锁屏点击与残留清理
slug: silent-uninstall-windows
date: 2026-12-27T15:12:00+08:00
tags: ["Windows", "自动化"]
categories: ["工具"]
cover:
  image: /images/covers/zh/silent-uninstall-windows.png
  hidden: true
  alt: ""
  caption: ""
summary: 2026-12-26 在一台 Windows 11 机器上批量静默卸载 27 个软件：按安装器家族（MSI、Inno Setup、NSIS、electron-builder、Steam、便携版）找静默开关，27 项全部核验通过、共释放 19.33 GB。三个开关无效的例外靠不带参数的卸载器或 PostMessage 点自绘窗口解决；会话锁屏时用 PrintWindow 截窗；迅游留下 boot-start 内核驱动要手动删；WPS 的 11 个 UserChoice 关联受哈希保护，只能交给用户在设置里改。
---

> **摘要**：批量卸载 Windows 软件没有统一入口，每个卸载器都要自己试开关。2026-12-26 在一台 Windows 11 机器上卸载 27 个不再使用的程序：MSI、Inno Setup、NSIS、electron-builder、Steam 与自绘卸载器各有各的静默参数，27 项全部核验通过、共释放 19.33 GB。过程里遇到三个开关无效的例外、一个卸载后仍会加载的内核驱动服务，以及 WPS 卸载器留下的 11 个受 UserChoice 哈希保护的关联。会话锁屏时，卸载向导照常创建窗口，用 PrintWindow 截图、PostMessage 点击即可走完。
>
> **关键词**：静默卸载；卸载器开关；PrintWindow；PostMessage；UserChoice

## 1 引言

2026-12-26 夜里，这台 Windows 11 机器上攒了 27 个不再使用的软件：游戏本体与游戏原声、屏幕录像工具、音乐播放器、加速器、下载器，还有 Visual Studio Community 2022。Windows 没有统一的卸载接口，MSI、Inno Setup、NSIS、electron-builder、Steam 与各家自绘的卸载器各有各的静默参数，有的甚至没有可用的静默分支。

最终 27 项全部核验通过，共释放 19.33 GB。真正耗时的不是卸载本身，而是找开关、处理例外和核验残留。「卸载不等于删目录」在[磁盘清理不是删大文件](/posts/2026/12/disk-cleanup-pipeline/)里已经写过一次；这次把它扩展成批量流程，并补上锁屏下的界面自动化与驱动残留。

## 2 问题与口径

**表 1　本文要回答的四个问题**

| 问题 | 判据 | 答案 |
|:--|:--|:--|
| 哪些卸载器可以直接静默？ | 安装器家族 × 静默开关 | MSI、Inno、NSIS、electron-builder、Steam、便携版各有开关 |
| 开关无效怎么办？ | 退出码与目录、注册表是否变化 | 不带参数运行、PostMessage 点自绘窗口、手工删残留 |
| 卸载完还剩什么？ | 目录、注册表、服务三项核验 | 内核驱动服务、卸载注册项、UserChoice 关联 |
| 锁屏时怎么点卸载向导？ | PrintWindow + PostMessage | 窗口照常创建，可以截窗、可以点击 |

**2.1 记录口径。** 每一项在卸载前用 `reg export` 备份卸载注册表项，登记卸载前占用（MB）；卸载后由 `verify_uninstall` 按三项核验：安装目录是否消失、卸载注册表项是否还在、有没有对应的服务或驱动。核验结果写两张 TSV：`result_20261226.tsv`（名称、结果、退出码、卸载前 MB、残余目录 MB、残留注册表项、备注、目录）与 `verify_20261226.tsv`。判定为 OK 的条件是**残余目录 0 MB 且注册表项不在**，不看卸载器的退出码。

**2.2 总量。** 27 项卸载前占用合计 19,798.3 MB，即 19.33 GB；核验后残余目录最大值为 0.0 MB，27/27 通过。

## 3 结果总览

<figure>
<img src="/images/posts/silent-uninstall-windows/zh/fig1-top-sizes.png" alt="27 个待卸载软件的卸载前占用，前五项与其余 22 项">
<figcaption>图 1　27 项软件的卸载前占用（GB，前五项与其余 22 项）
<p>合计 19,798.3 MB（19.33 GB）。Visual Studio Community 2022 一项占 6.90 GB，Copilot 3.99 GB，其余 25 项合计 8.44 GB。数据来自卸载前的目录登记。</p>
</figcaption>
<!-- fig-values: 6.9,3.99,1.49,1.23,0.64,5.09 -->
</figure>

体量高度集中：Visual Studio Community 2022 一项 6.90 GB，Copilot 3.99 GB，两者加上三款游戏与加速器就占了 14.25 GB，其余 22 项共 5.09 GB。卸载耗时则相反：小的程序几秒到几分钟，Visual Studio Community 2022 跑了约 1 小时 52 分钟（其中 5 个 Windows SDK 各占 10–20 分钟），到午夜才完成。

## 4 按安装器家族找静默开关

**表 2　六类安装器的静默方式（2026-12-26 实测）**

| 安装器家族 | 静默开关 / 做法 | 本次例子 |
|:--|:--|:--|
| MSI | `msiexec /x {GUID} /qn /norestart` | XDM |
| Inno Setup | `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART` | GOG Galaxy、REDlauncher、屏幕录像专家、AoxVPN |
| NSIS | `/S` | 多数 NSIS 卸载器（QQ 音乐例外，见第 5 节） |
| electron-builder NSIS | `/allusers /S` 或 `/currentuser /S` | Chatbox、GPT AI Flow、Recordly |
| Steam 游戏 / 原声 | 删 `steamapps` 目录、`appmanifest_*.acf` 与 `Uninstall\Steam App <id>` | 三款游戏与原声 |
| 便携版（winget） | 删 `%LOCALAPPDATA%\Microsoft\WinGet\Packages\aria2.*`、HKCU 卸载键与 `Links\aria2c.exe` | aria2 |

退出码只作参考：Copilot 的卸载器返回 20，核验时目录与注册项都已清干净；反过来也有退出码 0 却没卸完的（WPS 的 `uninst.exe`，见第 7 节）。所以第 2 节定的判据始终是目录与注册表两项，退出码只记在 TSV 里。

## 5 三个例外与手工补救

**表 3　开关无效时的实测现象与处置**

| 程序 | 现象 | 处置 |
|:--|:--|:--|
| 雷神加速器 | `unins000 /SILENT` 退出码 1 | 不带参数运行；手工删残留 |
| WeChat 视频下载器 | `/S` 空转；向导死循环 | 手工删目录、注册表与 lnk |
| Watt Toolkit | `/S` 空转；自绘窗口 | PostMessage 点「确定」「完成」 |
| 迅游加速器 | 自绘窗，30 秒；留驱动 | `sc stop`、`sc delete`、删 sys |
| aria2（管理员） | `winget uninstall` 报 0x8A15002D | 手工删包目录、注册表与软链接 |

几个细节值得单独说。QQ 音乐真正的静默开关是 `QQMusicUninst.exe /uninstall`：它会启动 `QQMusicService` 并清空安装目录与注册表，约 30 秒；`/s` 或 `/uninstall /s` 都无效。迅游留下的是内核驱动服务而不是普通文件，只删目录的话下次开机它还会加载。还有一类「假失败」：小黑盒语音、小黑盒加速器、MusicBee、酷狗、屏幕录像专家 V2016 在卸载器返回的那一刻核验是 CHECK，几秒到几分钟后目录自己消失或只剩 log/单文件之类的小尾巴，所以短间隔的核验要复查一次再下结论。

## 6 锁屏下的 GUI 卸载自动化

会话锁屏时，`ImageGrab` 只能截到锁屏界面，但卸载向导的窗口其实已经创建，只是看不见。此时用 `win32gui` 调 `PrintWindow(hwnd, dc, 2)` 可以把窗口的真实画面截出来（脚本 `win_shot_20261226.py <标题或进程名关键字> out.png`），再用 `PostMessage` 向客户区坐标发鼠标消息点击：

```python
import win32con, win32gui

def click(hwnd, x, y):
    lparam = (y << 16) | x          # client-area pixels
    win32gui.PostMessage(hwnd, win32con.WM_MOUSEMOVE, 0, lparam)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, 1, lparam)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)
```

坐标就是截图的客户区像素，对 Qt、SOUI、NiuniuInstallClass 这类自绘窗口有效。标准 Win32 的 NSIS 向导（窗口类 `#32770`）更简单：找到 `Button` 子控件的 hwnd，直接 `SendMessage(btn, BM_CLICK, 0, 0)`（`nsis_wizard_20261226.py`）。一个坑：不要在 `EnumWindows` 回调里对每个窗口跑一次 `tasklist`，会卡住；先跑一次 `tasklist /FO CSV /NH` 建好 pid 到进程名的表，再在回调里查表（`win_probe_20261226.py`）。

## 7 WPS Office：退出码 0 不等于卸完

WPS Office 12.1.0.30321 是用户级安装，位于 `%LOCALAPPDATA%\Kingsoft\WPS Office`。`uninst.exe -s` 可用，但 `uninst.exe` 只是引导器：它把自己解包到 `%TEMP%\wps\~xxxx\Au_.exe`（NSIS）再静默执行，`uninst.exe` 本身 8 秒就以退出码 0 结束，此时卸载刚开始。要盯的是 `Au_.exe` / `ksomisc.exe` 进程与 `%LOCALAPPDATA%\Kingsoft` 的体积变化：全程约 5 分钟，从 3.1 GB 降到 28 MB。进程没退出之前先结束 `wps`、`wpscloudsvr`、`promecefpluginhost` 等相关进程。

卸载器自动清掉的东西不少：HKCU 卸载项、`WpsUpdateTask_*` / `WpsUpdateLogonTask_*` 计划任务、`wpscloudsvr` 服务、`wpsappext1~3` AppX，还把 `.docx`、`.xlsx`、`.pptx`、`.pdf`、`.jpg`、`.png` 等主要关联恢复给了 Word、Excel、PowerPoint、Acrobat、Photos。留下的需要手工清：`%LOCALAPPDATA%\Kingsoft` 约 25 MB（`.dll_d_*` 被 explorer、arke、OneDrive 的 shell 扩展占用，已登记 PendingFileRenameOperations，重启后自动消失）、`%APPDATA%\Kingsoft\wps\dcsdk\cache.db`、`%TEMP%\wps`，以及 HKCU / HKLM / WOW6432Node 三处 `Kingsoft` 键和 19 个 `WPS.*` / `KWPS.PDF.9` ProgId；清理前都做了注册表备份。

真正改不了的是 11 个扩展的 `UserChoice` 关联：`.docm`、`.dot`、`.dotm`、`.dotx`、`.rtf` 仍指向 `WPS.*`，`.wps`、`.wpt`、`.et`、`.ett`、`.dps`、`.dpt` 仍指向 `KWPS` / `KET` / `KWPP` 系列——它们受 UserChoice 哈希保护，不能直接改注册表，只能请用户在设置 → 默认应用里改回 Word；WPS 专有格式不管也无妨。

## 8 判据

1. **先看安装器家族，再试静默开关。** MSI 用 `msiexec /x /qn`，Inno 用 `/VERYSILENT`，NSIS / electron-builder 用 `/S` 或 `/allusers /S`；自我解包的卸载器要等真正的子进程结束。
2. **判完成看目录、注册表与服务三项，不看退出码。** Copilot 退出码 20 也卸干净了，WPS 退出码 0 时还没开始卸；卸载后要查服务与驱动，迅游的 `XunYouFilter` 不查就会在下次开机加载。
3. **静默无效先试「不带参数」。** 雷神加速器不带参数直接跑完；若弹出自绘窗口，PrintWindow 截图加 PostMessage 点击可以绕过锁屏。
4. **UserChoice 哈希保护下的关联改不了，交给用户。** 不要手改注册表，提示用户在「设置 → 默认应用」里改回。

## 9 边界与未解

- **单机单日快照。** 27 项的结果来自 2026-12-26 这一台 Windows 11 机器；Inno Setup、electron-builder 等卸载器不同版本的行为可能不同。
- **只核验目录、卸载注册项与已知服务。** 没有做全盘注册表 diff，也没有测系统还原点；AppX 与商店应用只碰了 WPS 卸载器自己带走的三个。
- **锁屏自动化依赖可见窗口。** 它适用于会话仍锁屏但桌面会话还在的情况；对完全没有桌面的服务会话无效，自绘窗口也需要人工给坐标。
- **耗时是单次观察。** Visual Studio 2022 的 1 小时 52 分钟与 5 个 SDK 的拆分只记录了一次。
- **WPS 的 11 个 UserChoice 扩展**是这台机器上的实测列表，不同版本会有差异。

## 10 结论

批量卸载的关键不在「找一个大而全的命令」，而在三件事：按安装器家族选开关、用目录与注册表核验而不是信退出码、卸载后记得查服务与驱动。27 项全部通过、释放 19.33 GB 的结果说明这套流程足够稳；三个例外与 WPS 的残留也说明，卸载器永远只是流程的一段，最后一步永远是自己核验一遍。

## 参考文献

- electron-builder. (2026). *NSIS*. https://www.electron.build/nsis
- Inno Setup. (2026). *Setup command line parameters*. Inno Setup Help. https://jrsoftware.org/inno-setup/documentation/?topic=setupcmdline
- Microsoft. (2017). *msiexec*. Microsoft Learn. https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/msiexec
- Microsoft. (2018). *PrintWindow function (winuser.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-printwindow
- Microsoft. (2023). *PostMessageW function (winuser.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-postmessagew
- NSIS. (2026). *Command line usage*. NSIS Users Manual. https://nsis.sourceforge.io/Docs/Chapter3.html
