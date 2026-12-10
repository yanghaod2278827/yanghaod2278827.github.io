---
title: Word hangs on a large document? Check add-ins, then compatibility mode
slug: word-com-hang-diagnosis
date: 2026-12-10T10:30:00+08:00
lastmod: 2026-12-10
tags: ["Documents", "Windows"]
categories: ["Tools"]
cover:
  image: /images/covers/en/word-com-hang-diagnosis.png
  hidden: true
  alt: ""
  caption: ""
summary: When Word COM automation hangs, the document is the easiest suspect and usually the wrong one. Three environment causes — add-ins, compatibility mode and Resiliency residue after a force-kill — can be separated with a minimal-document probe and a CPU reading.
---

> **Abstract**: Batch-processing Word through python-docx or win32com can hang at `Documents.Open` or `OMaths.Add`. This article records a 279-page thesis rebuild: a minimal docx first proves the document is not the problem; `WINWORD`'s CPU trend separates "slow" from "hung"; then three independent causes are ruled out — add-ins (all 11 set to `LoadBehavior=0` cut `OMaths` from a hang to 0.1 s), compatibility mode (python-docx writes 14; changing it to 15 took a 59 MB document from never returning to 9 s), and Resiliency residue after force-killing Word (clearing it took a 31-page export from 9 minutes to 1.9 s).
>
> **Keywords**: Word COM; add-ins; compatibility mode; Resiliency; python-docx

## 1 Introduction

While rebuilding a 279-page thesis, Word automation hung four times in a row: the process was alive, CPU stopped climbing, `Documents.Open` never returned, and `OMaths.Add` blocked forever. A docx containing a single line, "hello", would not open either.

That ruled out the document and pointed at Word's environment. Three independent causes eventually emerged, and the order in which to check them matters more than any single fix. Layout clipping inside a document is a different class of problem; see [where the text in a Word table goes](/en/posts/2026/12/docx-table-text-clipping/).

## 2 Four questions first

**Table 1　Four questions this post answers**

| # | Question | Test | Section |
|:--|:--|:--|:--|
| Q1 | Is the document broken, or Word? | Does a minimal docx also fail? | §3 |
| Q2 | Is it slow or hung? | Is `WINWORD`'s CPU still climbing? | §3 |
| Q3 | What blocks startup and the equation engine? | Add-ins' `LoadBehavior` | §4 |
| Q4 | Why does a large document never open? | The document's `compatibilityMode` | §5 |

One more case follows a force-kill; see `Resiliency` in §6.

## 3 Definitions and the first probe

Two states first:

- **Slow**: CPU keeps climbing; the work is unfinished, not stuck.
- **Hung**: CPU stops at some value, with no window title and no `~$` lock file.

The test is the **CPU trend**, not elapsed time. A hung Word will not return no matter how long you wait.

The first step is always a minimal-document probe: if a one-line docx also fails to open, document corruption is ruled out and the environment is the suspect. If only the target document fails, investigate the document.

## 4 Cause one: add-ins

One episode in October 2026 involved the BKOffice add-in: Word cold-started slowly, spawned a window titled `BKOffice` that never responded, and COM raised `CO_E_SERVER_EXEC_FAILURE` and `RPC_E_CALL_REJECTED`.

Setting `LoadBehavior=0` under `HKCU\Software\Microsoft\Office\Word\Addins\BKOffice.Word` worked at first, then failed two days later — the add-in ships an `update.exe` that re-registers itself and overwrites the value. Renaming `BKOffice.dll` to `.disabled` was the stable fix.

During the November 2026 thesis rebuild the symptom moved to the equation engine: a minimal document took 4 seconds to open, and `OMaths.Add + BuildUp` hung outright. Setting all 11 enabled add-ins (Youdao, YunOffice, QuarkDrive, MSOfficePLUS, COMSOL, Genko, Calligraphy, Yd and others) to `LoadBehavior=0` cut Open to **0.8 s** and equation construction from a hang to **0.1 s**.

**Test**: when `Documents.Open` or `OMaths` hangs and a minimal document reproduces it, suspect add-ins first. Bulk registry edits are system-level changes: get explicit consent and back up the original values.

## 5 Cause two: compatibility mode

With add-ins disabled, the 59 MB document still never returned. The cause was `compatibilityMode`: python-docx writes **14** (Word 2010) by default, so Word 2016 routes the file through a compatibility conversion and shows a hidden prompt that blocks COM.

Changing `w:val` in `word/settings.xml` to **15** took the same document from "never returns" to **9 seconds**.

**Test**: a minimal document opens, a large python-docx-generated document does not — check `compatibilityMode` before blaming paragraphs or images.

## 6 Cause three: Resiliency after a force-kill

The third cause appears only after the loop "export fails → kill WINWORD → retry": Open hangs with CPU parked at 12–13 s, no window, no lock file. Re-running the same script on a different docx sometimes works, which makes it look like "this document is broken".

The root cause is force-killing Word repeatedly: `HKCU\Software\Microsoft\Office\16.0\Word\Resiliency` keeps `DisabledItems` / `DocumentRecovery`, so the next launch enters recovery/disabled mode and COM waits behind an invisible dialog.

Clearing the key took a 31-page export from 9 minutes to **1.9 seconds**. No administrator rights are needed:

```powershell
$r = "HKCU:\Software\Microsoft\Office\16.0\Word\Resiliency"
Stop-Process -Name WINWORD -Force -ErrorAction SilentlyContinue
Remove-Item -Path $r -Recurse -Force
```

## 7 Diagnostic order and tests

Follow this order and the detours disappear:

1. **Minimal-document probe**: minimal also fails → environment; only the target fails → document.
2. **Read the CPU trend**: not climbing means hung; stop waiting.
3. **Check add-ins**: inspect `LoadBehavior` under `HKCU\...\Word\Addins`; with consent, set them to 0 temporarily and back up the originals.
4. **Check compatibility mode**: for python-docx output, confirm `compatibilityMode=15`.
5. **Clear Resiliency**: any prior force-kill means clear it before retrying.
6. **Only then** inspect document content and the `%TEMP%\gen_py` cache.

One sentence: **minimal document hangs = environment; equation engine hangs = add-ins; large document never opens = compatibility mode; hang after force-kill = Resiliency.**

## 8 Limits and open questions

1. **Add-ins cannot stay disabled.** `LoadBehavior=0` removes daily functionality; restore the values afterwards and verify zero mismatches. An auto-updating add-in may overwrite the value, so renaming its DLL is the durable fix.
2. **Compatibility mode has a cost.** Setting 15 can make older Word versions show a compatibility prompt; that is the intended trade-off, not a bug.
3. **Clearing Resiliency discards crash-recovery state.** Do it before batch-script retries, not casually during daily use.
4. **Version-specific paths.** The key uses Office 16.0 (Word 2016/2019/365); other versions need their own number.
5. **Not covered.** Corrupt documents, a damaged `gen_py` cache and stuck macro/field updates can all present as hangs; this article only covers the "minimal document also hangs" class of environment problems.

## References

- Microsoft. (2024a). *Document.CompatibilityMode property (Word)*. https://learn.microsoft.com/en-us/office/vba/api/word.document.compatibilitymode
- Microsoft. (2024b). *Registry entries for Office solutions*. https://learn.microsoft.com/en-us/visualstudio/vsto/registry-entries-for-office-solutions
