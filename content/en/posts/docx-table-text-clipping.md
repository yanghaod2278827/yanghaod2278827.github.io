---
title: "Where the text went: three silent truncations in Word tables"
slug: docx-table-text-clipping
date: 2026-12-07T10:40:00+08:00
lastmod: 2026-12-10
tags: ["Documents"]
categories: ["Tools"]
cover:
  image: /images/covers/en/docx-table-text-clipping.png
  hidden: true
  alt: ""
  caption: ""
summary: Text stops mid-sentence in the PDF, or every line loses its first character — three OOXML properties truncate table content silently, and none of them reports an error.
---

> **Abstract**: Word tables have three kinds of silent truncation. `cantSplit` plus a row taller than one page drops everything that does not fit; `docGrid`'s `linePitch` locks the line spacing so shrinking the font changes nothing; and `firstLineChars` outranks `firstLine`, pushing text out of the cell and leaving only the tail. This article gives the test and fix order for each, plus two side effects to avoid.
>
> **Keywords**: Word; OOXML; python-docx; tables; silent truncation

## 1 Introduction

Form-style documents fail in a characteristic way: the content is there, but the exported PDF is missing a chunk, or every line has lost its first character. Nothing reports an error, and Word shows no warning. It looks like a layout problem; in fact three different OOXML properties are at work.

If even a one-line docx will not open, the problem is not clipping — check [Word hangs on a large document](/en/posts/2026/12/word-com-hang-diagnosis/) first.

## 2 Symptom one: text stops mid-sentence

A table row spans a page break, but the PDF prints only to the bottom of the page and the rest vanishes.

### 2.1 Mechanism: cantSplit and row height

`<w:cantSplit/>` means the row **must not break across pages** (Microsoft, 2026a). If the row is also taller than one page, Word can neither split it nor fit it, so it prints what fits and silently drops the rest.

A fixed `<w:trHeight w:val="…"/>` makes it worse: even after removing `cantSplit`, the continued fragment still reserves the minimum height and leaves a large blank.

### 2.2 Fix

1. Remove `cantSplit` from the long row so it can continue on the next page
2. Remove the fixed `trHeight`
3. The left vertical-label column will be a blank strip on the continuation page — Word's behaviour, unavoidable

⚠️ Do not compress the row height of the vertical-label column to save space: the length of the vertical text sets the minimum height, and over-compressing clips the label (for example, a nine-character label survives as six).

## 3 Symptom two: smaller font, same total height

Changing 10.5pt to 9.5pt leaves the line spacing untouched and the page height almost unchanged.

### 3.1 Mechanism: docGrid locks spacing

Chinese templates commonly carry `<w:docGrid w:type="lines" w:linePitch="312"/>` (Microsoft, 2026b). It locks line spacing to the grid value (312 twips ≈ 15.6pt), independent of font size, so shrinking the font does nothing.

### 3.2 Fix

Add `<w:snapToGrid w:val="0"/>` to the paragraph's `pPr` so it leaves the grid. Schema order matters: `snapToGrid` goes after `adjustRightInd` and before `spacing` / `ind` / `jc`.

## 4 Symptom three: every line loses its first character

In the exported PNG, "father" becomes "ather", a three-character name loses its first character — one character missing per line, uniformly.

### 4.1 Mechanism: firstLineChars wins

The template contains `<w:ind w:firstLineChars="2863"/>`. `*Chars` (by character count) outranks `firstLine` (by twips), so setting `paragraph_format.first_line_indent = 0` in python-docx **has no effect**: it only writes `w:firstLine="0"`, leaving `firstLineChars` in place, and Word still indents by 28 characters and pushes the text out (python-docx, 2026).

The same family includes `<w:spacing w:line="240" w:lineRule="exact"/>`, which clips multi-line content to a single line height; `lineRule="atLeast"` displays it fully.

### 4.2 Fix

Explicitly delete `w:firstLineChars` / `w:leftChars` / `w:rightChars` / `w:hangingChars`, then set `w:firstLine` / `w:left` to 0.

## 5 Tests: two measurable checks

**Missing content**: read each cell with python-docx, cut the text into 15-character chunks, and look for every chunk in the exported PDF text. Before the fix: 28 missing; after: 0. This is the only reliable way to catch a `cantSplit` drop.

**Eaten first character**: export a PNG and inspect the first character of each line. A uniform one-character loss means `*Chars` indentation, not a column-width problem.

## 6 Fix order

1. Measure first: chunk comparison to confirm `cantSplit`
2. Remove `cantSplit` and the fixed `trHeight`
3. Then check the first character: delete the `*Chars` attributes
4. Only then touch font size and spacing; check `docGrid` before changing spacing

Reversing the order wastes work: shrink the font first and the grid keeps the spacing, so nothing appears to change.

## 7 Rule of thumb

Missing text in a Word table is not one disease but three: **swallowed across pages** (`cantSplit`), **font size with no effect** (`docGrid`), and **first character pushed out** (`firstLineChars`). Two actions identify them — chunk comparison for missing content, PNG inspection for the first character.

## References

- Microsoft. (2026a). *CantSplit class (DocumentFormat.OpenXml.Wordprocessing)*. https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.cantsplit
- Microsoft. (2026b). *DocGrid class (DocumentFormat.OpenXml.Wordprocessing)*. https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.docgrid
- python-docx. (2026). *python-docx documentation*. https://python-docx.readthedocs.io/
