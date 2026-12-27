---
title: "When Wi-Fi keeps dropping: from a Netwtw14 event storm to an AX211 driver upgrade"
slug: ax211-wifi-drop
date: 2026-12-27T15:14:00+08:00
tags: ["Windows", "Tools"]
categories: ["Tools"]
cover:
  image: /images/covers/en/ax211-wifi-drop.png
  hidden: true
  alt: ""
  caption: ""
summary: "Two rounds of Wi-Fi drop diagnosis on the same Intel AX211 card (October and December 2026): a storm of Netwtw14 7021/7003 events in the event log first separates a wireless drop from a server-side failure, then PnPCapabilities is changed from 16 to 24 (the PowerShell power-management cmdlet reports success but changes nothing), and the 23.60.0.10 driver is upgraded to 24.90.0.3. After the upgrade, 17.5 minutes brought zero adapter events and mean gateway ping fell from 260 ms to 75 ms."
---

> **Abstract**: A session reporting a DNS lookup failure with a 324-second turn could be a server-side overload or a local Wi-Fi drop. Two rounds of diagnosis on the same Intel AX211 card, in October and December 2026, produce a test and a fix: a burst of 87 Netwtw14 7021/7003 events within a minute, with no sleep events in the log, identifies a wireless drop; the power-management value PnPCapabilities only takes effect after moving from 16 to 24; and upgrading the driver from 23.60.0.10 to 24.90.0.3 brought zero adapter events over 17.5 minutes and cut mean gateway ping from about 260 ms to about 75 ms.
>
> **Keywords**: Wi-Fi drop; Netwtw14; PnPCapabilities; driver upgrade; event log

## 1 Introduction

At 10:03 on 2026-10-15, a session reported `API Error: Can't reach the API server — check your internet or DNS (ENOTFOUND)` after a single turn of 324 seconds. Two suspects were on the table: a DeepSeek server-side overload, or a local Wi-Fi drop. Both look the same from the outside — the session slows down and tools are blocked — so the error alone does not tell them apart.

At 10:04 that day, the wireless driver burst out 87 Netwtw14 events 7021/7003 (against a baseline of 2–8 per 10 minutes), and there were no sleep events — a wireless drop, not an API failure. The drops came back on 21 December; following the clue led through power management, the surrounding radio environment and a driver that was 17 months out of date. Treating Wi-Fi slowness as "bad signal" never shows this layer. The separate problem of a closed lid blocking the antennas is covered in [Remote-controlling my own desktop from a phone](/en/posts/2026/11/remote-control-my-desktop/).

## 2 Questions and definitions

**Table 1　Four questions this article answers**

| Question | Test | Answer |
|:--|:--|:--|
| API failure or local Wi-Fi drop? | Event-log timeline | A Netwtw14 storm with no sleep events points to a wireless drop |
| Why do drops persist after changing power management? | Registry `PnPCapabilities` | The cmdlet reports success but the value is unchanged; set it to 24 and re-check |
| Why is 2.4 GHz still slow? | Driver version and nearby BSSID scan | The driver is old; 5 GHz coverage is weak and 2.4 GHz channel 1 is crowded |
| How do we know the fix worked? | Event counts and gateway ping | 17.5 minutes with zero events; mean 260→75 ms, timeouts 3/36→0/100 |

**2.1 Definitions.** Event counts come from `Get-WinEvent` on `Netwtw14` 7021 and 7003, `WLAN` 8003 and `Kernel-Power` 130/131. The driver version is read with `Get-NetAdapter -Name WLAN | Select DriverVersion,DriverDate`. Gateway ping is sampled as five packets every 30 seconds; mean, maximum and timeout count are recorded.

**2.2 Adapter and machine.** The adapter is an Intel Wi-Fi 6E AX211 160MHz (driver file `Netwtw14.sys`, interface `WLAN`, hardware ID `PCI\VEN_8086&DEV_51F0&SUBSYS_00948086&REV_01`). At the start of the diagnosis the driver was 23.60.0.10 (2024-05-17), 17 months out of date by October 2026.

## 3 Telling a wireless drop from a server failure with the event log

Two kinds of "slow" can coexist on the same day. A server-side overload shows up as classifier timeouts — 13 timeouts and median latency rising from 2 s to 130–390 s; a wireless drop shows up as `ENOTFOUND` and turns lasting hundreds of seconds. The timeline separates them, not a single probe:

**Table 2　Event-log signatures of the two kinds of slowdown**

| Symptom | Event-log signature | Reading |
|:--|:--|:--|
| API ENOTFOUND, 324-second turn | 87 Netwtw14 7021/7003 events within one minute; no Kernel-Power 130/131 | Wireless drop or roaming |
| Session slows down, tools blocked | Server overload window; classifier timeout records | API failure |

2026-10-15 falls in the first row: the event burst is one minute from the error, and the absence of sleep events (Kernel-Power 130/131) rules out a network loss caused by laptop sleep.

## 4 Power management: success from a cmdlet is not a change

The first round did two things. First, set the wireless adapter power saving in the power plan to maximum performance: `powercfg /setdcvalueindex SCHEME_CURRENT 19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 12bbebe6-58d6-4636-95bb-3217ef867c1a 0` followed by `powercfg /setactive SCHEME_CURRENT` — this only matters on battery; on AC it was already 0. Second, disable "Allow the computer to turn off this device to save power":

- `Disable-NetAdapterPowerManagement -Name WLAN` returned success, yet `AllowComputerToTurnOffDevice` stayed Enabled — this driver does not expose that OID, so the cmdlet was a no-op;
- the real switch is the registry: `PnPCapabilities` under `HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}\0001` (the AX211 entry, found by `DriverDesc`) moved from 16 to 24, then the adapter was restarted;
- confirmation is `Get-NetAdapterPowerManagement -Name WLAN` showing Disabled. The rollback value is 16, backed up beforehand.

```powershell
$k = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\'
$k += '{4d36e972-e325-11ce-bfc1-08002be10318}\0001'
Set-ItemProperty -Path $k -Name PnPCapabilities -Value 24 -Type DWord
Restart-NetAdapter -Name WLAN -Confirm:$false
Get-NetAdapterPowerManagement -Name WLAN
```

`Restart-NetAdapter` disconnects the adapter for a few seconds (it recovered on its own; link speed renegotiated 172→34→260 Mbps), so avoid it while a session is running. When the drops returned on 2026-12-21, `PnPCapabilities` was no longer 24 but **8** — the October fix had been lost. Remembering "we changed that once" is not enough; re-read the value every time. After setting it back to 24, the 2.4 GHz transmit rate went from 13 Mbps to 39–116 Mbps and gateway ping fell from a mean of 530–1682 ms with 0–55% loss to about 75 ms. Still, four minutes of sustained sampling showed 100–1350 ms spikes and occasional timeouts on 2.4 GHz.

## 5 Environment and driver: where the remaining 75 ms comes from

First the environment. 5 GHz coverage at this spot is weak (two 5 GHz ax BSSIDs at 34–50% signal, RSSI −78/−79), and nine BSSIDs are visible on 2.4 GHz channel 1. Setting `RoamingPreferredBandType` to 2 (Prefer 5GHz) did connect to channel 157 at 206 Mbps with gateway ping averaging 4–5 ms and a maximum of 15–23 ms — but the link always dropped within 1–2.5 minutes (event 8003 or "network disconnected by the driver") and fell back to 2.4 GHz, so the value was rolled back to 0.

Then the driver. From Intel's download page came `WiFi-24.90.0-Driver64-Win10-Win11.exe` (63.25 MB, Authenticode-signed by Intel Corporation). Silent install with `-s` started at 20:35:47 and exited 0 at 20:37:30, installing **24.90.0.3 / 2026-10-25** (previously 23.60.0.10). `PnPCapabilities` stayed at 24, with no pending reboot.

<figure>
<img src="/images/posts/ax211-wifi-drop/en/fig1-ping-before-after.png" alt="Mean gateway ping was about 260 ms before the driver upgrade and about 75 ms after">
<figcaption>Figure 1　Mean gateway ping before and after the driver upgrade (same access point)
<p>Before, 20:06–20:10 (36 packets): mean about 260 ms, 3 timeouts, maximum 1350 ms. After, 20:43–20:55 (100 packets): mean about 75 ms, 0 timeouts, maximum 379 ms.</p>
</figcaption>
<!-- fig-values: 260,75 -->
</figure>

The effect has two layers. Events: in the 17.5 minutes after the upgrade there were zero Netwtw14 events and zero WLAN events; before, there were 89–776 Netwtw14 events per day and periodic 802.1X re-authentication 1–11 times an hour, all of which disappeared. Latency: on the same access point, 36 packets before the upgrade had 3 timeouts, mean about 260 ms and maximum 1350 ms; 100 packets after it had 0 timeouts, mean about 75 ms and maximum 379 ms. The driver upgrade removed the event storm and the re-authentication; the remaining 75 ms is congestion on 2.4 GHz channel 1 at this spot, which no driver change can fix.

## 6 Tests

1. **Separate server failure from local adapter failure first.** Read the timeline: bursts of Netwtw14 7021/7003, `WLAN` 8003, presence or absence of Kernel-Power 130/131 is far more reliable than "does curl work right now".
2. **Change power management in the registry and verify it.** A driver may ignore `Disable-NetAdapterPowerManagement`; check that `Get-NetAdapterPowerManagement` reads Disabled. Back up before editing `PnPCapabilities`; the rollback value is 16.
3. **Check the driver version proactively.** `Get-NetAdapter -Name WLAN | Select DriverVersion,DriverDate`; an old driver keeps producing event storms and periodic re-authentication.
4. **Attribute environment and driver separately.** The driver upgrade removes the events; the rest of the ping budget belongs to nearby channels and 5 GHz coverage. If Prefer 5GHz causes drops within 1–2.5 minutes, roll it back.

## 7 Limits and open questions

- **One machine, one adapter.** The conclusions come from one Intel AX211 (`Netwtw14.sys`); other adapters or OEM drivers may behave differently.
- **Small samples.** 36 packets before and 100 after, from a single evening session; no multi-day comparison was run.
- **Environment findings depend on location.** Weak 5 GHz coverage and a crowded 2.4 GHz channel 1 describe this spot at that time; another location needs a new scan.
- **Why `PnPCapabilities` went from 24 to 8 is unknown.** A driver update, a system update or another tool may have rewritten it; this was not traced.
- **DNS is still a single point.** The machine is configured with `114.114.114.114` only; fallback resolvers were not tested.
- **The driver came from Intel's generic package.** It was not compared with a Lenovo OEM driver.

## 8 Conclusion

This diagnosis split "slow Wi-Fi" into three layers. The event log first answers whether it is a wireless drop (Netwtw14 storm, no sleep events). The registry and driver answer why it drops (`PnPCapabilities` only works at 24, and driver 23.60.0.10 is too old). A nearby scan explains where the rest of the latency comes from (weak 5 GHz coverage, a crowded 2.4 GHz channel 1). After the upgrade to 24.90.0.3 the event storm disappeared and mean ping fell from 260 ms to 75 ms; the remaining 75 ms belongs to the environment, not to a setting still waiting to be changed.

## References

- Intel. (2026). *Intel Wireless Wi-Fi Drivers for Windows 10 and Windows 11*. https://www.intel.com/content/www/us/en/download/19351/wireless-ax200-ax201-9260-8265-7265-bluetooth-driver-for-windows-10-and-windows-11.html
- Microsoft. (2016). *Get-NetAdapterPowerManagement*. Microsoft Learn. https://learn.microsoft.com/en-us/powershell/module/netadapter/get-netadapterpowermanagement
- Microsoft. (2017). *Powercfg command-line options*. Microsoft Learn. https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/powercfg-command-line-options
