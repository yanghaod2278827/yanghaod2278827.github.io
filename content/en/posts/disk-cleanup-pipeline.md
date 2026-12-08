---
title: Disk cleanup is not about deleting the biggest files
slug: disk-cleanup-pipeline
date: 2026-12-08T16:30:00+08:00
tags: ["Disk Management", "Python", "Video Transcoding", "Automation"]
categories: ["Tools"]
cover:
  image: /images/covers/en/disk-cleanup-pipeline.png
  hidden: true
  alt: ""
  caption: ""
summary: With only a few hundred gigabytes left, the instinct is to delete the largest files; the real space hogs are caches, proxy files, uncompressed formats and high-bitrate video. This post turns one real cleanup into a four-step pipeline — profile, verify, convert, delete — with the checks and pitfalls behind each step.
---

> **Abstract**: The hard part of disk cleanup is not deletion but deciding what is safe to delete. Starting from a measured cleanup of two drives, this post splits the work into four steps: profile the drive by directory and file type, verify duplicates with full-file hashes, perform lossless conversions with pixel-level and PCM checks, and only then delete from an explicit list. It also gives bitrate thresholds and sample-clip validation for video transcoding, and records five engineering pitfalls.
>
> **Keywords**: disk cleanup; duplicate files; lossless compression; HEVC; data verification

## 1 Introduction

With 364 GB left on C: and 503 GB on D:, the first instinct is to delete the largest files. In practice those are often the ones that must stay: raw research data, travel footage, a reference library. Recoverable space hides elsewhere — caches, low-resolution proxies, uncompressed images and audio, installers for software already installed.

This cleanup raised free space to 711 GB on C: and 889 GB on D: without deleting a single piece of raw research data. The key was not aggressive deletion but a fixed order: **profile first, verify second, convert third, delete last.**

## 2 Profile before deciding

The first step is read-only: a recursive directory scan for the top-level distribution, then a full-drive profile by extension, file age, same-size candidates and largest files.

**Table 1　Free space before and after**

| Drive | Before | After | Main sources |
|:--|--:|--:|:--|
| C: | 364 GB | 711 GB | caches, archived installers, games |
| D: | 503 GB | 889 GB | proxy files, lossless conversion, video transcoding |

The profile overturns intuition: C:'s largest items were 89 GB of chat attachments and a 64 GB page file, not one big file; D:'s were 32.6 GB of 720p proxies and 69 GB of uncompressed BMP. **Measure first, then decide which category to handle.**

## 3 Three kinds of space, three risk levels

Candidates fall into three groups by reversibility.

**Lossless and recoverable**: duplicates, uncompressed BMP, WAV, and low-resolution proxies written by cameras. Content is unchanged after conversion or deduplication.

**Re-acquirable**: installation images, old installers, subscribed Workshop content. Deleting them does not affect installed software, but reinstalling means downloading again.

**Lossy conversion**: high-bitrate video to HEVC. The largest gain, and the one that needs the most validation.

## 4 Lossless conversion: verify, do not trust

"Lossless" cannot rest on a tool's claim; it must be checked file by file.

For BMP to PNG, every output is reopened and its pixel bytes compared with the original; the BMP is deleted only on an exact match, otherwise the original is kept. 33,111 files converted, recovering about 69 GB. For WAV to FLAC, both tracks are decoded after encoding and their PCM MD5 values compared; 610 files recovered about 42.7 GB.

Deduplication is stricter: equal size is only a candidate; a full-file MD5 must match. Of 50 GB of candidates, only 11 GB were real duplicates — fixed-length `.dwd` and `.tif` files often share a size but differ. For duplicates still referenced by a project, an NTFS hard link keeps both paths and stores the data once (Microsoft, 2024a).

## 5 Lossy transcoding: set a threshold, then sample

Transcoding gives the largest saving and is the easiest step to get wrong. The core rule: **only high-bitrate sources are worth transcoding.**

In tests, 4–6 Mbps 1080p or VP9 sources produced files of equal or larger size after HEVC encoding; only H.264 above roughly 10 Mbps compressed reliably below half. Once the threshold is set, encode a five-minute clip, measure SSIM, and inspect frames for text legibility before batching.

**Table 2　Sample transcodes (CQ24)**

| Source | Bitrate | Output ratio | SSIM |
|:--|--:|--:|--:|
| Conference recording, 2304×1440 | 13.3 Mbps | 27% | 0.996 |
| Course video, 1080p (MPEG-4) | 4.0 Mbps | 48% | 0.990 |
| Lecture, 1080p | 12.9 Mbps | 36% | 0.996 |

For text-heavy screen recordings, the quality concern can be answered directly: side-by-side frames from the original and the encode show Chinese characters, chart labels and legends remain legible (FFmpeg, 2024).

## 6 Five engineering pitfalls

1. **Junctions double-count**: a walk follows them by default, counting files twice; skip reparse points.
2. **Same size is not duplication**: full-file hashing is mandatory, especially for fixed-length data files.
3. **Concurrent results return in submission order**: `ThreadPoolExecutor.map` records lag reality; free space is a better signal than record count (Python Software Foundation, 2024).
4. **Case-insensitive extensions**: `.MP4` and `.mp4` are the same file, so comparisons need `os.path.normcase`; otherwise the source is mistaken for an existing target (Microsoft, 2024b).
5. **PTS jumps in recorded `.ts` files**: concatenated segments can double the output duration; validation rejects them. Keep the original and add it to a skip list.

## 7 Uninstalling is not deleting the folder

Deleting a Steam game's install directory and `appmanifest` matches the official uninstall. But some software leaves a service and an uninstall registry entry: Wallpaper Engine kept a service pointing at a deleted executable, which had to be removed manually along with its binary and registry entry. For non-Steam software, use the vendor uninstaller — NSIS accepts `/S` — then clean the leftovers.

## 8 Results

C: went from 364 GB to 711 GB, with about 48 GB more expected after the page file shrinks on reboot; D: went from 503 GB to 889 GB. No raw research data was deleted, and every deletion or replacement was logged.

## 9 Criterion

**Measure before deleting; prefer lossless over lossy; sample before transcoding; keep a manifest before deleting.** The gain comes from classification, not from appetite.

## References

- FFmpeg. (2024). *FFmpeg codecs documentation: hevc_nvenc*. https://ffmpeg.org/ffmpeg-codecs.html
- Microsoft. (2024a). *Hard links and junctions*. Windows Dev Docs. https://learn.microsoft.com/en-us/windows/win32/fileio/hard-links-and-junctions
- Microsoft. (2024b). *Naming files, paths, and namespaces*. Windows Dev Docs. https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file
- Python Software Foundation. (2024). *concurrent.futures — Launching parallel tasks*. https://docs.python.org/3/library/concurrent.futures.html
