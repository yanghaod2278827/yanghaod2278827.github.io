---
title: Disk cleanup is not about deleting the biggest files
slug: disk-cleanup-pipeline
date: 2026-12-08T16:30:00+08:00
lastmod: 2026-12-27
tags: ["Automation", "Media"]
categories: ["Tools"]
cover:
  image: /images/covers/en/disk-cleanup-pipeline.png
  hidden: true
  alt: ""
  caption: ""
summary: With only a few hundred gigabytes left, the instinct is to delete the largest files; the real space hogs are caches, installers, proxy files, uncompressed formats and high-bitrate video. This post turns one real cleanup into four questions and a five-step pipeline, with a section per drive and an explicit scope.
---

> **Abstract**: The hard part of disk cleanup is not deletion but deciding what is safe to delete. Starting from a measured cleanup of two drives, this post splits the work into five steps: profile by directory and file type, classify candidates by reversibility, verify duplicates with full-file hashes, perform lossless conversions with pixel-level and PCM checks, and transcode only after threshold and sample validation. C: and D: needed entirely different treatments, and each gets its own section of items, criteria and measured payloads.
>
> **Keywords**: disk cleanup; duplicate files; lossless compression; HEVC; data verification

## 1 Introduction

With 364 GB left on C: and 503 GB on D:, the first instinct is to delete the largest files. In practice those are often the ones that must stay: raw research data, travel footage, a reference library. Recoverable space hides elsewhere — caches, low-resolution proxies, uncompressed images and audio, installation images for software already installed, games no longer played.

This cleanup raised free space to 711 GB on C: and 889 GB on D: without deleting a single piece of raw research data. The key was a fixed order: **profile, classify, verify, convert, delete last.** The steps cannot be skipped. Delete first and you remove what should have stayed; convert before verifying and the only copy that breaks is the one you no longer have.

## 2 Four questions first

A 3,000-word pipeline is easy to read as a flat list of chores. Split it first:

**Table 1　Four questions this post answers**

| # | Question | Test | Section |
|:--|:--|:--|:--|
| Q1 | Where is the space, and what shape is it in? | Directory and extension profiles | §3 |
| Q2 | What can go, and how hard should I verify it? | Four classes by reversibility | §4–§5 |
| Q3 | How do I keep lossless and lossy conversions safe? | Per-file comparison / threshold + sample + output checks | §6–§7 |
| Q4 | When is the cleanup finished, and how do I keep the gain? | Three-place leftover check + re-measure | §8–§11 |

These conclusions hold for one Windows 11 machine on NTFS. The full scope is in §12.

## 3 Profile before deciding

### 3.1 Directory level: what occupies the drive

The first step is read-only: a recursive size scan for the top-level distribution, then a drill-down into the heavy directories.

**Table 2　D: top-level usage (measured 2026-12-07)**

| Directory | Size | Contents |
|:--|--:|:--|
| `.Taskmodule` | 1.55 TB | Thesis data, references, equipment and application experiments |
| `Multimedia` | 1.0 TB | 963 GB of images: travel 517, concerts 186, archive 94, Pocket3 80 |
| `SOFTWARE` | 306 GB | Installers, portable and simulation software |
| `Music` | 232 GB | Music and ripped CDs |
| `Video` | 54 GB | Video material and pending transcripts |

Note: these are the original directory names as measured on 2026-12-07; on 2026-12-15 the D: top level was normalised to numbered directories — `.Taskmodule` → `01_科研与学业`, `Multimedia` → `02_媒体库`, `SOFTWARE` → `05_软件与工具`, `Music` → `04_音乐`, `Video` → `03_视频素材`.

C: looks entirely different: there is no data directory that saves a large block if deleted.

**Table 3　C: top-level usage (re-measured 2026-12-08)**

| Location | Size | Handling |
|:--|--:|:--|
| `Users` | 441 GB | Keep: reference library, WSL and dev environment |
| `Program Files` | 333 GB | Keep: ANSYS, MATLAB, Adobe, COMSOL themselves |
| `xwechat_files` | 89 GB | Keep: chat history and attachments |
| `Program Files (x86)` | 87 GB | Cleaned: Steam games removed |
| `pagefile.sys` | 64 GB | Reconfigure: fixed 16 GB, effective after reboot |
| `Windows` | 58 GB | Cleaned: kernel dumps and upgrade leftovers |
| `ProgramData` | 38 GB | Partial: only explicit cache directories |
| `System Volume Information` | 29 GB | Keep: restore points, capped at 30 GB |

The two drives therefore need two treatments: D: has "too much content", handled in batches by file type; C: has "too much configuration and cache", handled item by item. **C: had no single big file to delete — its largest removable item was a 92.7 GB archive of installers.**

### 3.2 File-type level: where uniform handling is possible

The directory scan answers "which tree is large"; the extension profile answers "which class has a uniform treatment". A full-drive profile produces five tables: extensions, file age, same-size duplicate candidates, largest files, and directory distribution.

The first candidates were 47,362 uncompressed BMP files (87 GB), 610 WAV files (42.7 GB), 32.6 GB of DJI `.LRF` proxies, and a set of high-bitrate lecture recordings. Each is "one class, one treatment" and therefore batchable. The thesis data directories had no uniform shape at all — the answer there was to leave them alone.

## 4 Classify: definitions first, then tools

### 4.1 Definitions first

Every number below depends on four definitions:

- **Lossless reclaim**: after conversion or dedup, the content is byte-identical (images) or PCM-identical (audio) to the original.
- **Re-acquirable**: not currently needed, and obtainable again from an official source; the cost is download time, not data.
- **Lossy conversion**: cannot be byte-identical; risk is controlled by a threshold, samples, and per-output checks.
- **System item**: not an ordinary file but configuration or system behavior; changing it takes effect after a reboot.

### 4.2 Why not use a one-click cleaner?

Storage Sense, "one-click cleanup" utilities and system cleaners handle caches and temporary files. But the bulk of what this cleanup recovered was not cache: a 92.7 GB installer archive, 134 GB of games, 195.3 GiB of transcoded video, and 11.1 GB of true duplicates. None of those can be judged by file type and location alone. A cleaner does not know whether the software behind an installer is already installed, and it cannot confirm pixel by pixel that a PNG matches the BMP it replaces.

So tools sit at the two ends of this pipeline: profiling at the start, cache removal at the end. **The judgment in the middle comes from a manifest and a comparison, not from a button.**

### 4.3 Three kinds of space, three risk levels

**Table 4　Criteria and handling by class**

| Class | Examples | Criterion | Reclaimed here |
|:--|:--|:--|--:|
| Lossless | BMP, WAV, true duplicates, camera proxies | byte-identical after conversion or dedup | ~162 GB |
| Re-acquirable | install images, old installers, unplayed games | installed software unaffected; reinstall by download | ~227 GB |
| Lossy conversion | high-bitrate recordings and lectures | threshold + sample + duration checks | 195.3 GiB |
| System items | page file, kernel dump, upgrade leftovers | configuration change, effective after reboot | ~75 GB |

The point of classification is to assign a different level of verification to each class: lossless work must compare every file; re-acquirable work only needs confirmation that it is not currently needed; lossy work must pass threshold, sample and per-output checks.

## 5 C: caches, installers and games

C: recovered 347 GB from four kinds of items, none of them a "data directory". Each item had its own criterion.

**Table 5　C: cleanup list (executed 2026-12-07)**

| Item | Path | Reclaimed | Criterion |
|:--|:--|--:|:--|
| Jianying cache | `AppData\Local\JianyingPro\User Data\Cache` | 56.8 GB | Cache only; draft projects untouched |
| NetEase CloudMusic cache | `AppData\Local\Netease\CloudMusic\Cache` | 27.5 GB | Rebuildable; playlists and downloads excluded |
| Installer archive | `C:\_归档_安装介质_20261124` | 92.7 GB | Every package corresponds to installed software |
| Kernel reports | `C:\Windows\LiveKernelReports` | 14.8 GB | No open BSOD/driver investigation |
| Upgrade leftovers | `C:\$GetCurrent` | 5.6 GB | Upgrade complete, rollback window passed |
| Temp files | User Temp + Windows Temp | 6.9 GB | Locked files skipped and logged |
| Games | League of Legends + five Steam titles | 134 GB | No longer played; official uninstallers |
| Page file | `C:\pagefile.sys` | 48 GB pending | Fixed 16 GB, shrinks on reboot |

<figure>
<img src="/images/posts/disk-cleanup-pipeline/en/fig1-c-reclaim.png" alt="Space reclaimed by item on C: Jianying, NetEase, installers, kernel dumps, upgrade residue, temp files and games">
<figcaption>Figure 1　Space reclaimed by item on C: (executed 2026-12-07, GB)
<p>Games (134 GB) covers League of Legends plus five Steam titles (detail in Table 6); the 48 GB pending from the page file takes effect after reboot and is excluded. Paths and criteria are in Table 5.</p>
</figcaption>
<!-- fig-values: 56.8,27.5,92.7,14.8,5.6,6.9,134.0 -->
</figure>

### 5.1 Caches: the largest and safest block

Jianying's `Cache` directory alone held 56.8 GB (83 entries); NetEase CloudMusic 27.5 GB. Together 84.3 GB — the largest single class on C:.

Safety comes from the path: only the `Cache` subdirectory is removed. `Drafts` (editing projects), downloaded songs and user configuration are untouched. The cost is a slower first launch while caches rebuild. **The criterion is not "the whole app folder is disposable" but "can the program rebuild this subdirectory itself"** — that is what makes it a cache.

### 5.2 Installer archive: a 92.7 GB one-off

`C:\_归档_安装介质_20261124` was an archive of installers collected during an earlier file-organization pass. The criterion is simple: is every package already installed at a version no older than the package?

Once confirmed, the folder goes entirely; the only risk is reinstalling later. For common software that costs a download. For discontinued or hard-to-find versions, check first that the archive holds no unique copy. **Installers are not data but "re-acquirable" material whose cost is download time, not information.**

### 5.3 Kernel dumps and upgrade leftovers: 20.4 GB

`C:\Windows\LiveKernelReports` held 14.8 GB of dumps from driver/hardware faults; `C:\$GetCurrent` was a 5.6 GB leftover from a completed system upgrade.

Both only matter for troubleshooting: without an open investigation into a crash, the reports can go; `$GetCurrent` is useless once the rollback window has passed. **The criterion is "will anyone still read it", not "is it a system file".**

### 5.4 Temp: 6.9 GB and 73 files that would not go

User Temp held 5.74 GB (1,637 entries removed, 53 locked), Windows Temp 1.19 GB (82 removed, 20 locked). The locked files were open in running processes.

The policy was **no process killing and no forced deletion**: failures are skipped and logged, and retried next time. Ending a working program to recover a few hundred megabytes is a bad trade.

### 5.5 Games: 134 GB, uninstalled rather than deleted

League of Legends took 45 GB; WeGame's bundled NSIS uninstaller ran silently with `/S` and finished in about four minutes with exit code 0. Steam accounted for 89.2 GB:

**Table 6　Steam uninstall detail**

| Item | Size | Note |
|:--|--:|:--|
| Overwatch | 73.7 GB | Install directory + appmanifest |
| Black Myth benchmark | 7.8 GB | Benchmark tool, not the full game |
| Wallpaper Engine | 5.5 GB | Main library + workshop + second library |
| Leftover folders | 2.2 GB | Detroit, ArtOfWar, an empty Wukong shell |
| Total | 89.2 GB | Three-place leftover check afterwards |

Deleting a Steam game's directory plus `appmanifest` matches the official uninstall. But removal is not the same as clean — Wallpaper Engine kept a service pointing at the deleted executable, and all three places must be checked (Section 8).

### 5.6 Page file: 64 GB to 16 GB, effective on reboot

The page file was C:'s largest single item: automatic management sized it at 64 GB (1× physical RAM) while actual use was 192 MB. Setting a fixed 16 GB takes effect immediately in configuration, but the file on disk shrinks only after a reboot, releasing about 48 GB (Microsoft, 2024c).

16 GB is a deliberate margin: enough for sudden commits, far from permanently occupying 64 GB. The trade-off is that full kernel dumps become impossible; if a serious crash investigation comes up, raise it temporarily. To roll back, set `AutomaticManagedPagefile` to `True` and delete the `Win32_PageFileSetting` entry for C:.

### 5.7 What was left alone, and why

WeChat attachments 89 GB, the Zotero library 76 GB, the WSL virtual disk 72 GB, installed software 333 GB and restore points 29 GB all stayed.

The criterion is that **deleting costs more than it saves**: chat history is unrecoverable, the reference library is active data, WSL is a working environment, reinstalling software takes hours, and restore points are the only way back if the system breaks. Cleanup targets regenerable space, not an empty disk.

## 6 Lossless conversion: verify, do not trust

### 6.1 BMP to PNG

Every output is reopened and its pixel bytes compared with the original; the BMP is deleted only on an exact match, otherwise the original is kept and the failure logged. 33,111 files were converted, recovering about 69 GB.

Failures must be visible, not silently skipped, and the walk must skip reparse points (see pitfall 1 in Section 9) or the same files are processed twice.

### 6.2 WAV to FLAC

After encoding, both tracks are decoded and their PCM MD5 values compared; only then is the WAV deleted. 610 files recovered about 42.7 GB. FLAC is lossless by design, but "by design" is not a measurement — sample formats, bit depths and channel counts vary, and the comparison is the only reliable criterion.

### 6.3 Deduplication and hard links

Equal size is only a candidate; a full-file MD5 must match. Of about 50 GB of candidates, only 11.1 GB were true duplicates — fixed-length `.dwd` and `.tif` files frequently share a size but differ. For duplicates still referenced by a project, an NTFS hard link keeps both paths while storing the data once (Microsoft, 2024a). Every deletion goes into a manifest with the original path and size, so any step can be rolled back.

## 7 Lossy transcoding: set a threshold, then sample

### 7.1 Threshold: only high-bitrate sources pay off

In tests, 4–6 Mbps 1080p or VP9 sources produced files of equal or larger size after HEVC encoding. In a pilot on music videos, one source came out at 137% of its original size and a VP9 4K file at 115% — those two numbers cancelled the whole class.

Conversely, H.264 above roughly 10 Mbps compressed reliably below half. The threshold is measured, not guessed: find where the trade turns negative, then set the batch scope.

### 7.2 Sample: SSIM plus visual check

Once the threshold is set, encode a five-minute clip, measure SSIM, and inspect frames for text legibility. For screen recordings with small, thin strokes, a high SSIM does not guarantee readability — the original and encoded frames must be compared side by side.

**Table 7　Sample transcodes (CQ24, preset p4)**

| Source | Bitrate | Output ratio | SSIM |
|:--|--:|--:|--:|
| Conference recording, 2304×1440 | 13.3 Mbps | 27% | 0.996 |
| Course video, 1080p (MPEG-4) | 4.0 Mbps | 48% | 0.990 |
| Lecture, 1080p | 12.9 Mbps | 36% | 0.996 |

### 7.3 Batch: verify every output, resume on interruption

Batch encoding uses NVENC with `--cq 24 --preset p4`; concurrency follows VRAM (6 GB here, two streams is enough). Each output is checked three ways: duration within one second of the original, first and last 10 seconds decode cleanly, and size actually decreased. Only then is the original replaced.

Of 176 candidates, 171 succeeded, recovering 195.3 GiB. Two `.ts` files with PTS jumps were rejected by the duration check and kept; three files with uppercase extensions were re-run. The manifest records each item, so an interrupted run skips completed files instead of starting over.

## 8 Uninstalling is not deleting the folder

For non-Steam software, use the vendor uninstaller — the League of Legends NSIS uninstaller accepts `/S` and removed 45 GB in about four minutes.

But removal is not the same as clean. Wallpaper Engine left a service pointing at a deleted executable, a binary under `SysWOW64`, and an uninstall registry entry; all three had to be removed manually. The criterion is "all three checked" — service, `HKLM\...\Uninstall`, and leftover executables — not "the folder is gone". The silent switches, exception handling and three-point verification used for a 27-program batch are in [Silently uninstalling 27 apps](/en/posts/2026/12/silent-uninstall-windows/).

## 9 Six engineering pitfalls: symptom, cause, fix

1. **Junctions double-count.** Symptom: two scans reported 64,037 files / 152 GB and 47,362 files / 87 GB. Cause: `os.walk` follows junctions by default, and five linked thesis directories counted the same files twice. Fix: prune reparse points during traversal.
2. **Same size is not duplication.** Symptom: 50 GB of same-size candidates, 11.1 GB after full checking. Cause: fixed-length data files share sizes naturally. Fix: require a full-file hash before claiming a duplicate.
3. **Concurrent records lag.** Symptom: files finish encoding but the manifest stays behind. Cause: `ThreadPoolExecutor.map` returns results in submission order. Fix: free space is a better progress signal, and the script resumes from the manifest (Python Software Foundation, 2024).
4. **Case-insensitive extensions.** Symptom: a `.MP4` source was treated as an existing target and skipped. Cause: Windows is case-insensitive; string comparison is not. Fix: compare paths with `os.path.normcase` (Microsoft, 2024b).
5. **PTS jumps in recorded `.ts` files.** Symptom: the encoded duration doubles. Cause: concatenated segments carry discontinuous timestamps. Fix: reject the file in the duration check, keep the original, and add it to a skip list.
6. **The shell eats backslashes.** Symptom: paths and regexes in `python3 -c` silently change shape and `findall` returns zero, as if the data were missing. Cause: one extra layer of escaping. Fix: put any logic with paths or regexes in a `.py` file.

## 10 Results

**Table 8　Free space before and after**

| Drive | Before | After | Main sources |
|:--|--:|--:|:--|
| C: | 364 GB | 711 GB | caches 84, installers 92.7, games 134, system items 27 |
| D: | 503 GB | 889 GB | proxies 32.6, dedup 11.1, WAV 42.7, BMP 69.2, transcode 195.3 GiB |

After the reboot the page file has shrunk to 16 GB (measured 2026-12-18 via `Win32_PageFileUsage`: 16384 MB), releasing the ~48 GB. A re-measure the next day showed 671 GB free: daily use keeps refilling caches and update files, so **cleanup is not a one-time fix — the gain only holds with periodic maintenance.** No raw research data was deleted, and every deletion or replacement was logged.

## 11 Criterion

**Measure before deleting; prefer lossless over lossy; sample before transcoding; keep a manifest before deleting.** The gain comes from classification and verification, not from appetite.

## 12 Limits and open questions

This pipeline has a clear scope:

1. **One machine, one file system.** The results assume Windows 11 on NTFS. Hard links, junctions and page-file behavior differ on other file systems and operating systems, so they do not transfer directly.
2. **The numbers are a snapshot.** Usage and reclaim figures were measured on 2026-12-07/08. C: fell from 711 GB to 671 GB the next day; caches and updates keep refilling, so the gain needs periodic maintenance.
3. **Lossy transcoding was checked only on measurable proxies.** Duration, first/last-frame decoding, size and SSIM, plus frame inspection for text-heavy recordings. There was no full subjective quality scoring, and non-text footage was not inspected frame by frame.
4. **The page-file trade-off.** A fixed 16 GB prevents full kernel dumps; raise it temporarily if a serious crash investigation comes up.
5. **Not covered.** Cloud drives, external drives, network storage and other operating systems. The "re-acquirable" criterion also assumes the official download source still exists.

## References

- FFmpeg. (2024). *FFmpeg codecs documentation: hevc_nvenc*. https://ffmpeg.org/ffmpeg-codecs.html
- Microsoft. (2024a). *Hard links and junctions*. Windows Dev Docs. https://learn.microsoft.com/en-us/windows/win32/fileio/hard-links-and-junctions
- Microsoft. (2024b). *Naming files, paths, and namespaces*. Windows Dev Docs. https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file
- Microsoft. (2024c). *Introduction to the page file*. Windows Client Troubleshooting. https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/introduction-to-the-page-file
- Python Software Foundation. (2024). *concurrent.futures — Launching parallel tasks*. https://docs.python.org/3/library/concurrent.futures.html
