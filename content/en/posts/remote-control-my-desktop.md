---
title: Remote-controlling my own desktop from a phone
slug: remote-control-my-desktop
date: 2026-11-20
lastmod: 2026-12-27
tags: ["Tools"]
categories: ["Tools"]
cover:
  image: /images/covers/en/remote-control-my-desktop.png
  hidden: true
  alt: ""
  caption: ""
summary: ToDesk as the main channel, Tailscale plus SSH as the backup — the hard part is not installing software, it is keeping a closed laptop reachable.
---

> **Abstract**: Checking on a desktop from a phone looks like a software problem, but keeping it reachable is not. This article describes a two-channel setup: ToDesk supplies a privacy screen and a virtual display for full desktop work, while Tailscale plus SSH provides a lightweight backup that still runs commands when the main channel drops. Most of the effort goes into staying connectable — power policies for lid close, sleep and updates, and a watchdog that holds the wake lock only while CPU or I/O deltas show real activity. Closing the lid also puts the Wi-Fi antenna behind the chassis, a physical limit no software fixes. The conclusion is that remote access is an operations problem, not a software one.
>
> **Keywords**: remote access; Tailscale; SSH; power policy; wake lock

## 1 Introduction

The need is small: from the street, check whatever is running on the desktop and fire off a few commands. The conclusion after some trial and error is **two channels** — one for comfortable full-desktop use, one for getting in when the first one dies.

## 2 Main channel: ToDesk

The subscription buys two features that matter here: a **privacy screen** (the physical monitor stays black while you are connected) and a **virtual display** (you still get a usable desktop with the lid closed). For "machine at home, person elsewhere", those are close to essential.

The weakness is dependence on the vendor's relay: a bad network means a dropped session.

## 3 Backup: Tailscale + SSH

Tailscale puts the phone and the desktop on the same virtual network with stable IPs (`100.x.x.x`). Once the desktop runs an SSH server, any SSH client on the phone — Termius, for instance — can log in and run commands (Tailscale, 2026).

That path uses no third-party desktop protocol at all, needs almost no bandwidth, and the tunnel stays up in the background. The trade-off is no desktop, just a shell — which is all you need to check whether a job finished or restart a script.

Installing OpenSSH Server on Windows has its own traps (Microsoft, 2026a):

1. It is an optional Windows feature and has to be installed first
2. The service does **not** start automatically — `Set-Service sshd -StartupType Automatic` and then `Start-Service sshd`
3. Port 22 has to be allowed through the firewall (the feature usually adds the rule; group policy can remove it)
4. By default only **key-based logins for the administrators group** are accepted; password auth is commented out in `sshd_config` and has to be enabled deliberately

## 4 The actually hard part: keeping it awake

Installing the software is the easy bit. A laptop sleeps when you close the lid, and a sleeping machine answers nothing. What has to change is the whole power policy (Microsoft, 2026b):

**Table 1　Power and sleep settings that keep a closed laptop reachable**

| Setting | Value | Why |
|:--|:--|:--|
| Lid close action | Do nothing | otherwise the link dies instantly |
| Sleep on AC | Never | |
| Turn off display | 15 minutes | display-off does not affect networking; measured on AC on 2026-12-18 |
| Windows Update | Paused | a 3 a.m. reboot breaks everything |

There is also the opposite requirement: **do not let the machine sleep while work is running**. For long jobs — compiles, transcodes — a watchdog should hold the wake lock while something is busy, and release it after a quiet period.

The easy mistake here is treating *process existence* as *activity*. A machine with editors and terminals open has seven or eight resident processes; counting them means the wake lock is never released. Measure **deltas** instead: more than 0.45 s of CPU time, or more than 5 MB of I/O, in a 15-second window. CPU alone misses I/O-bound work like downloads, which then gets killed mid-transfer.

## 5 The physical problem

Closing the lid puts the Wi-Fi antenna behind the chassis. Signal drops from full to two or three bars, and packet loss and latency to the router go up. No software fixes that — you either relocate the laptop or accept that the remote session gets choppy when the lid is shut. If the drops are not caused by the lid and the event log shows a Netwtw14 event storm, the diagnosis is in [When Wi-Fi keeps dropping](/en/posts/2026/12/ax211-wifi-drop/).

Which is exactly why the second channel exists: when ToDesk drops, the lightweight SSH tunnel is often still alive.

---

Almost all of the complexity here is about *staying reachable*; installing the tools is a rounding error. Remote access is an operations problem, not a software one.

## 6 Limits and open questions

1. **Security boundary.** SSH should be exposed only inside the Tailscale network; never map port 22 directly to the public internet. Strength depends on the account and key.
2. **Vendor dependency.** ToDesk's privacy screen and virtual display depend on its servers and a paid plan; if the service is down, only the SSH command channel remains.
3. **A physical limit software cannot fix.** Closing the lid blocks the Wi-Fi antenna; a weak signal makes remote sessions lag.
4. **The steps are Windows 11-specific.** Power and SSH configuration differ on Linux and macOS; do not copy them blindly.
5. **Long unattended operation is unverified.** Whether Tailscale and SSH recover after system updates or driver reboots still needs periodic checks.

## References

- Microsoft. (2026a). *OpenSSH for Windows overview*. https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh-overview
- Microsoft. (2026b). *Powercfg command-line options*. https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/powercfg-command-line-options
- Tailscale. (2026). *Install Tailscale on Windows*. https://tailscale.com/docs/install/windows
