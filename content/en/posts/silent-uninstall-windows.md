---
title: "Silently uninstalling 27 apps: installer switches, locked-screen clicks and leftover cleanup"
slug: silent-uninstall-windows
date: 2026-12-27T15:12:00+08:00
lastmod: 2026-12-30
tags: ["Windows", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/silent-uninstall-windows.png
  hidden: true
  alt: ""
  caption: ""
summary: "On 2026-12-26 I silently removed 27 programs from one Windows 11 machine by installer family (MSI, Inno Setup, NSIS, electron-builder, Steam, portable). All 27 passed verification and freed 19.33 GB. Three exceptions whose silent switches failed were handled with no-argument uninstallers or PostMessage clicks on custom windows; with the session locked, PrintWindow captured the wizard; a game accelerator left a boot-start kernel driver to delete by hand; WPS left 11 UserChoice associations protected by a hash and changeable only in Settings."
---

> **Abstract**: Windows offers no single entry point for batch uninstalling; every uninstaller has to be probed for its own switch. On 2026-12-26 this Windows 11 machine removed 27 unused programs. MSI, Inno Setup, NSIS, electron-builder, Steam and custom uninstallers each have their own silent arguments; all 27 passed verification and freed 19.33 GB in total. The run hit three exceptions whose switches did nothing, a kernel driver service that survived its uninstaller, and 11 UserChoice associations left behind by WPS and protected by a hash. With the session locked, uninstaller wizards still created their windows, and PrintWindow plus PostMessage drove them to completion.
>
> **Keywords**: silent uninstall; uninstaller switches; PrintWindow; PostMessage; UserChoice

## 1 Introduction

By the evening of 2026-12-26, this Windows 11 machine had accumulated 27 unused programs: game titles and soundtracks, a screen recorder, music players, game accelerators, a download manager, and Visual Studio Community 2022. Windows has no unified uninstall interface. MSI, Inno Setup, NSIS, electron-builder, Steam and hand-drawn uninstaller UIs each take their own silent arguments, and some have no working silent branch at all.

All 27 passed verification in the end, freeing 19.33 GB. The slow part was not the uninstalling but finding the switches, handling exceptions and checking what was left behind. The point that "uninstalling is not deleting the folder" was made once in [Disk cleanup is not about deleting the biggest files](/en/posts/2026/12/disk-cleanup-pipeline/); this run turns it into a batch procedure and adds locked-screen UI automation and driver leftovers.

## 2 Questions and definitions

**Table 1　Four questions this article answers**

| Question | Test | Answer |
|:--|:--|:--|
| Which uninstallers can run silently? | Installer family × silent switch | MSI, Inno, NSIS, electron-builder, Steam and portable installs each have one |
| What if a switch fails? | Exit code and whether folder and registry changed | Run with no arguments, PostMessage on custom windows, clean up by hand |
| What is left after uninstalling? | Folder, registry and service check | Kernel driver service, uninstall entry, UserChoice association |
| How to click a wizard with the screen locked? | PrintWindow + PostMessage | Windows are still created; can be captured and clicked |

**2.1 Recording definitions.** Before each removal, its uninstall registry key was backed up with `reg export` and its size recorded in MB. After removal, `verify_uninstall` checks three things: whether the install folder is gone, whether the uninstall key is gone, and whether any service or driver remains. Two TSV files hold the results: `result_20261226.tsv` (name, result, exit code, size before, leftover folder MB, leftover registry key, note, path) and `verify_20261226.tsv`. A run is marked OK only when **the leftover folder is 0 MB and the registry key is gone**; the uninstaller's exit code is not the test.

**2.2 Totals.** The 27 programs occupied 19,798.3 MB before removal, or 19.33 GB. After verification the largest leftover folder was 0.0 MB and 27 of 27 passed.

## 3 Results at a glance

<figure>
<img src="/images/posts/silent-uninstall-windows/en/fig1-top-sizes.png" alt="Size of the 27 programs before removal, top five plus the other 22">
<figcaption>Figure 1　Size of the 27 programs before removal (GB, top five plus the other 22)
<p>Total 19,798.3 MB (19.33 GB). Visual Studio Community 2022 alone takes 6.90 GB, Copilot 3.99 GB, and the remaining 25 programs 8.44 GB. Sizes come from the folder record taken before removal.</p>
</figcaption>
<!-- fig-values: 6.9,3.99,1.49,1.23,0.64,5.09 -->
</figure>

Size is concentrated: Visual Studio Community 2022 takes 6.90 GB and Copilot 3.99 GB, and together with three games and accelerators they account for 14.25 GB, while the other 22 programs share 5.09 GB. Time is the other way round: small programs finish in seconds to minutes, whereas Visual Studio Community 2022 ran for about 1 hour 52 minutes (five Windows SDKs at 10–20 minutes each) and finished at midnight.

## 4 Finding the silent switch by installer family

**Table 2　Silent modes for six installer families (measured 2026-12-26)**

| Installer family | Silent switch / method | Examples in this run |
|:--|:--|:--|
| MSI | `msiexec /x {GUID} /qn /norestart` | XDM |
| Inno Setup | `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART` | game platform clients A and B, screen recorders, a VPN client |
| NSIS | `/S` | most NSIS uninstallers (a music player is the exception; see Section 5) |
| electron-builder NSIS | `/allusers /S` or `/currentuser /S` | Chatbox, GPT AI Flow, Recordly |
| Steam games / soundtracks | delete the `steamapps` folder, `appmanifest_*.acf` and `Uninstall\Steam App <id>` | three games and soundtracks |
| Portable (winget) | delete `%LOCALAPPDATA%\Microsoft\WinGet\Packages\aria2.*`, the HKCU uninstall key and `Links\aria2c.exe` | aria2 |

Exit codes are only a hint: Copilot's uninstaller returned 20 while folder and registry key were both clean; conversely, an exit code of 0 does not mean finished (WPS's `uninst.exe`, Section 7). That is why the test defined in Section 2 is always folder plus registry, and the exit code is only recorded in the TSV.

## 5 Three exceptions and manual repairs

**Table 3　What happened when the switch did nothing**

| Program | Symptom | Handling |
|:--|:--|:--|
| Game accelerator A | registered `unins000.exe /SILENT` exits 1; Inno log says `Could not call proc` | run `unins000.exe` with no arguments; it finishes on its own; delete leftover `resources/` (744 MB) by hand |
| A video downloader | `/S` and `/allusers /S` are no-ops (exit 0/2); the wizard loops on a false "still running" check | delete the folder, HKLM32 uninstall key, `%APPDATA%` config and Start menu link by hand |
| Steam utility | `uninst.exe /S` is a no-op; the non-silent path shows a custom `NiuniuInstallClass` window | PostMessage-click "OK" and then "Finish" |
| Game accelerator B | custom `SOUIHOST` window, about 30 s; leaves a boot-start kernel driver `XxFilter` | `sc stop`, `sc delete`, then remove `system32\drivers\XxFilter.sys` |
| aria2 (admin session) | `winget uninstall` returns 0x8A15002D: a user-scope install cannot be removed from an admin session | delete the WinGet package folder, HKCU uninstall key and the `Links\aria2c.exe` symlink by hand |

A few details deserve their own note. one music player's real silent switch is `Uninst.exe /uninstall`: it starts a background service and clears the install folder and registry in about 30 s; `/s` and `/uninstall /s` do nothing. Game accelerator B leaves a kernel driver service, not ordinary files, so deleting the folder alone lets it load again on the next boot. There is also a class of false failures: several voice, music and accelerator programs read CHECK at the moment the uninstaller returns, then their folders vanish by themselves seconds or minutes later or leave only a small tail such as a log or a single executable; a quick verification should be repeated before drawing conclusions.

## 6 GUI uninstall automation with the session locked

When the session is locked, `ImageGrab` captures only the lock screen, yet the uninstaller wizard's window has already been created. `PrintWindow(hwnd, dc, 2)` from `win32gui` captures the real window content (script `win_shot_20261226.py <title or process keyword> out.png`), and `PostMessage` clicks at client-area coordinates:

```python
import win32con, win32gui

def click(hwnd, x, y):
    lparam = (y << 16) | x          # client-area pixels
    win32gui.PostMessage(hwnd, win32con.WM_MOUSEMOVE, 0, lparam)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONDOWN, 1, lparam)
    win32gui.PostMessage(hwnd, win32con.WM_LBUTTONUP, 0, lparam)
```

The coordinates are pixels in the captured client area, which works for custom-drawn windows such as Qt, SOUI and NiuniuInstallClass. A standard Win32 NSIS wizard (window class `#32770`) is easier: find the `Button` child's hwnd and call `SendMessage(btn, BM_CLICK, 0, 0)` (`nsis_wizard_20261226.py`). One pitfall: never run `tasklist` once per window inside an `EnumWindows` callback, it hangs; run `tasklist /FO CSV /NH` once, build a pid-to-name map, and look it up in the callback (`win_probe_20261226.py`).

## 7 WPS Office: exit code 0 does not mean done

WPS Office 12.1.0.30321 is a user-level install under `%LOCALAPPDATA%\Kingsoft\WPS Office`. `uninst.exe -s` works, but `uninst.exe` is only a bootstrapper: it unpacks itself to `%TEMP%\wps\~xxxx\Au_.exe` (NSIS) and runs that silently. `uninst.exe` returns exit code 0 after 8 seconds, when the removal has just begun. Watch the `Au_.exe` / `ksomisc.exe` processes and the size of `%LOCALAPPDATA%\Kingsoft`: the whole run takes about 5 minutes and goes from 3.1 GB down to 28 MB. If the helper processes linger, end `wps`, `wpscloudsvr`, `promecefpluginhost` and friends first.

The uninstaller cleans up a lot on its own: the HKCU uninstall entry, the `WpsUpdateTask_*` / `WpsUpdateLogonTask_*` scheduled tasks, the `wpscloudsvr` service, `wpsappext1~3` AppX packages, and it restores the main associations (`.docx`, `.xlsx`, `.pptx`, `.pdf`, `.jpg`, `.png` and so on) to Word, Excel, PowerPoint, Acrobat and Photos. What it leaves has to be cleaned by hand: `%LOCALAPPDATA%\Kingsoft` at about 25 MB (`.dll_d_*` files held by explorer, arke and OneDrive shell extensions, already registered in PendingFileRenameOperations so they vanish after a reboot), `%APPDATA%\Kingsoft\wps\dcsdk\cache.db`, `%TEMP%\wps`, plus the `Kingsoft` keys under HKCU, HKLM and WOW6432Node and 19 `WPS.*` / `KWPS.PDF.9` ProgIds; the registry was backed up before cleaning.

What cannot be changed is the `UserChoice` association of 11 extensions: `.docm`, `.dot`, `.dotm`, `.dotx`, `.rtf` still point to `WPS.*`, and `.wps`, `.wpt`, `.et`, `.ett`, `.dps`, `.dpt` to the `KWPS` / `KET` / `KWPP` families. They are protected by the UserChoice hash, so the registry cannot simply be edited; the user has to switch them back to Word in Settings → Default apps. WPS-proprietary formats can be left alone.

## 8 Tests

1. **Identify the installer family first, then try its switch.** MSI takes `msiexec /x /qn`, Inno takes `/VERYSILENT`, NSIS and electron-builder take `/S` or `/allusers /S`; a self-extracting uninstaller requires waiting for the real child process.
2. **Judge completion by folder, registry and services, not by exit code.** Copilot returned 20 and was clean; WPS returned 0 before it had started. Check services and drivers afterwards: the kernel driver comes back on the next boot if missed.
3. **When a silent switch fails, first try no arguments.** Game accelerator A finishes when run bare; if a custom window appears, PrintWindow plus PostMessage gets through the lock screen.
4. **Associations under the UserChoice hash cannot be changed programmatically; leave them to the user.** Do not edit the registry by hand; point the user to Settings → Default apps.

## 9 Limits and open questions

- **One machine, one day.** The 27 results come from one Windows 11 machine on 2026-12-26; behaviours differ across versions of Inno Setup, electron-builder and other uninstallers.
- **Only folders, uninstall entries and known services were checked.** No full registry diff and no restore-point test; AppX and Store apps were touched only where the WPS uninstaller removed its own three.
- **Locked-screen automation relies on windows still existing.** It fits a locked but live desktop session; it does not work for a fully headless service session, and custom windows need coordinates supplied by hand.
- **Timings are single observations.** The 1 hour 52 minutes for Visual Studio 2022 and the split across five SDKs were recorded once.
- **The 11 UserChoice extensions from WPS** are the list measured on this machine; other versions may differ.

## 10 Conclusion

Batch uninstalling is less about finding one all-purpose command than about three things: choose the switch by installer family, verify folders and registry instead of trusting exit codes, and check services and drivers afterwards. The 27-of-27 result and the 19.33 GB freed show the procedure holds; the three exceptions and the WPS leftovers also show that the uninstaller is only one step of the pipeline, and the last step is always your own verification.

## References

- electron-builder. (2026). *NSIS*. https://www.electron.build/nsis
- Inno Setup. (2026). *Setup command line parameters*. Inno Setup Help. https://jrsoftware.org/inno-setup/documentation/?topic=setupcmdline
- Microsoft. (2017). *msiexec*. Microsoft Learn. https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/msiexec
- Microsoft. (2018). *PrintWindow function (winuser.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-printwindow
- Microsoft. (2023). *PostMessageW function (winuser.h)*. Microsoft Learn. https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-postmessagew
- NSIS. (2026). *Command line usage*. NSIS Users Manual. https://nsis.sourceforge.io/Docs/Chapter3.html
