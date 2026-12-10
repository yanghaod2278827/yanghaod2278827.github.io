---
title: Word 表格里的字去哪了：三个静默截断
slug: docx-table-text-clipping
date: 2026-12-07T10:40:00+08:00
lastmod: 2026-12-10
tags: ["文档"]
categories: ["工具"]
cover:
  image: /images/covers/zh/docx-table-text-clipping.png
  hidden: true
  alt: ""
  caption: ""
summary: PDF 里文字戛然而止、每行第一个字被吃掉——三个 OOXML 属性在静默截断表格内容，而且都不报错。
---

> **摘要**：Word 表格有三类「显示有问题」的静默截断：`cantSplit` 加上超过一页的行高，会把放不下的部分直接吞掉；`docGrid` 的 `linePitch` 把行距锁死，缩字号完全无效；`firstLineChars` 的字符缩进优先级高于 `firstLine`，把文字挤出单元格、只剩尾巴。本文给出每种现象的判据与修复顺序，以及两个不要踩的副作用。
>
> **关键词**：Word；OOXML；python-docx；表格；静默截断

## 1 引言

表单类文档最容易出的一类问题：内容明明写进去了，导出 PDF 却少了一截，或者每行开头少一个字。没有报错，Word 也不提示，看起来像「排版问题」，实际是三个不同的 OOXML 属性在起作用。

如果连只有一行文字的 docx 也打不开，那不是截断问题，先查[Word 打开大文档就卡死](/posts/2026/12/word-com-hang-diagnosis/)。

## 2 现象一：PDF 里文字戛然而止

某一行表格的内容跨了一页，但 PDF 里只印到页底就没了，下一段文字凭空消失。

### 2.1 机制：cantSplit 与行高

`<w:cantSplit/>` 表示这一行**不允许跨页拆开**（Microsoft, 2026a）。如果这一行的高度又超过一页，Word 既不能拆、又放不下，就只印能放下的部分，其余静默丢弃。

`<w:trHeight w:val="…"/>` 再固定一个最小行高，会让情况更糟：即使去掉 `cantSplit`，续排的片段仍占满最小高度，留下大片空白。

### 2.2 修复

1. 去掉长行的 `cantSplit`，让行可以跨页续排
2. 去掉该行的固定 `trHeight`
3. 跨页续排时，左侧竖排标签列会是空白窄条——这是 Word 的行为，无法避免

⚠️ 不要为了省空间去压竖排标签所在行的行高：竖排文字的长度决定最小行高，压过头标签会被裁掉（例如「在校期间担任社会工作」只剩前 6 个字）。

## 3 现象二：缩了字号，内容总高不变

把字号从 10.5pt 调到 9.5pt，行距一点没变，整页高度几乎不动。

### 3.1 机制：docGrid 锁行距

中文模板常见 `<w:docGrid w:type="lines" w:linePitch="312"/>`（Microsoft, 2026b）。它把行距锁定为网格值（312 twips ≈ 15.6pt），与字号无关，所以缩字号是白费力气。

### 3.2 修复

在段落的 `pPr` 里加 `<w:snapToGrid w:val="0"/>`，让该段脱离网格吸附。schema 顺序有要求：`snapToGrid` 在 `adjustRightInd` 之后、`spacing` / `ind` / `jc` 之前。

## 4 现象三：每行第一个字被吃掉

导出的 PNG 里，「父亲」变「亲」、「杨永富」变「永富」、「常州嘉霖」变「州嘉霖」——整齐地每行少一个字。

### 4.1 机制：firstLineChars 优先

模板里有 `<w:ind w:firstLineChars="2863"/>`。`*Chars`（按字符数）的优先级高于 `firstLine`（按 twips），所以用 python-docx 设 `paragraph_format.first_line_indent = 0` **完全无效**：它只写 `w:firstLine="0"`，`firstLineChars` 还在，Word 照旧按 28 个字缩进把文字推出单元格（python-docx, 2026）。

同类还有 `<w:spacing w:line="240" w:lineRule="exact"/>`：固定行高会把多行内容按单行裁掉，改成 `lineRule="atLeast"` 才完整。

### 4.2 修复

显式删除 `w:firstLineChars` / `w:leftChars` / `w:rightChars` / `w:hangingChars` 四个属性，再把 `w:firstLine` / `w:left` 置 0。

## 5 判据：两个可量化的检查

**内容缺失**：用 python-docx 读出的单元格字符，按 15 字一段切块，逐块去导出的 PDF 文本里找。改前 28 处缺失，改后 0——这是唯一能发现 `cantSplit` 吞字的可靠手段。

**首字被吃**：导出 PNG 看每行第一个字是否完整。出现「整齐少一个字」就是 `*Chars` 缩进，不是列宽问题。

## 6 修复顺序

1. 先量缺失：chunk 比对，确认是不是 `cantSplit`
2. 去 `cantSplit`、去固定 `trHeight`
3. 再看首字：删 `*Chars` 属性
4. 最后才动字号与行距；动行距前先查 `docGrid`

顺序反了会白改：先缩字号，网格锁着行距，看不出任何变化。

## 7 判据

Word 表格的「少字」不是一种病，是三种：**跨页被吞**（`cantSplit`）、**缩字号无效**（`docGrid`）、**首字被推出去**（`firstLineChars`）。判断靠两个动作——chunk 比对找缺失，导 PNG 看首字。

## 参考文献

- Microsoft. (2026a). *CantSplit class (DocumentFormat.OpenXml.Wordprocessing)*. https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.cantsplit
- Microsoft. (2026b). *DocGrid class (DocumentFormat.OpenXml.Wordprocessing)*. https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.docgrid
- python-docx. (2026). *python-docx documentation*. https://python-docx.readthedocs.io/
