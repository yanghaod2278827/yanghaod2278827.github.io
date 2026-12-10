---
title: Word 打开大文档就卡死？先查加载项，再查兼容模式
slug: word-com-hang-diagnosis
date: 2026-12-10T10:30:00+08:00
lastmod: 2026-12-10
tags: ["文档", "Windows"]
categories: ["工具"]
cover:
  image: /images/covers/zh/word-com-hang-diagnosis.png
  hidden: true
  alt: ""
  caption: ""
summary: Word COM 自动化挂死时，最容易怀疑文档坏了；实际常见的是三个环境问题——加载项、兼容模式、强杀后残留的 Resiliency。用小文档探针和 CPU 增量就能把三者分开。
---

> **摘要**：用 python-docx / win32com 批量处理 Word 时，`Documents.Open` 或 `OMaths.Add` 会不返回。本文记录一次 279 页学位论文重建中的排查：先用小文档探针确认不是文档内容；再看 `WINWORD` 的 CPU 是否还在涨，区分「慢」与「挂起」；然后依次排除加载项（11 个全部 `LoadBehavior=0` 后 `OMaths` 从挂死降到 0.1 s）、兼容模式（python-docx 默认写 14，改 15 后 59 MB 文档从永不返回到 9 s）和强杀残留的 `Resiliency`（清掉后 31 页导出从 9 分钟降到 1.9 s）。
>
> **关键词**：Word COM；加载项；兼容模式；Resiliency；python-docx

## 1 引言

重建 279 页学位论文时，Word 自动化连续挂了四次：进程还在，CPU 不再涨，`Documents.Open` 不返回，`OMaths.Add` 永久阻塞。换成一份只有一行「hello」的 docx，同样打不开。

这说明问题不在文档，而在 Word 的运行环境。后来定位到三个彼此独立的病因，排查顺序比具体修法更重要。文档本身的排版截断是另一类问题，见[Word 表格里的字去哪了](/posts/2026/12/docx-table-text-clipping/)。

## 2 先拆成四个问题

**表 1　本文要回答的四个问题**

| # | 问题 | 判据 | 对应节 |
|:--|:--|:--|:--|
| Q1 | 是文档坏了，还是 Word 环境坏了？ | 最小 docx 是否也打不开 | §3 |
| Q2 | 是「慢」还是「挂死」？ | `WINWORD` 的 CPU 是否还在增长 | §3 |
| Q3 | 启动和公式引擎被谁卡住？ | 加载项的 `LoadBehavior` | §4 |
| Q4 | 大文档为什么永远打不开？ | 文档的 `compatibilityMode` | §5 |

另有一个后续问题：强杀 Word 之后仍然挂，见 §6 的 `Resiliency`。

## 3 口径与第一步：小文档探针

先定义两个状态：

- **慢**：进程 CPU 持续增长，只是没干完。
- **挂死**：CPU 停在某个值不再增长，也没有窗口标题或 `~$` 锁文件。

判据是 **CPU 增量**，不是「等了多久」。挂死时等再久也不会返回。

第一步永远用最小文档做探针：只有一行文字的 docx 也打不开，就可以把「文档内容损坏」排除，直接查 Word 环境。反过来，小文档正常、只有目标文档挂，才去查文档本身。

## 4 病因一：加载项

2026-10 的一次是「不坑盒子」插件的 `BKOffice.dll`：Word 冷启动极慢，每次拉起一个标题为 `BKOffice` 的窗口且不响应，COM 报 `CO_E_SERVER_EXEC_FAILURE`、`RPC_E_CALL_REJECTED`。

当时把 `HKCU\Software\Microsoft\Office\Word\Addins\BKOffice.Word` 的 `LoadBehavior` 设为 0 曾经管用，但两天后复发——插件自带 `update.exe`，自动更新会重新注册、覆盖这个值。最终有效的是把 `BKOffice.dll` 改名为 `.disabled`。

2026-11-28 重建论文时，问题换成公式引擎：小文档 Open 要 4 秒，`OMaths.Add + BuildUp` 直接挂死。把 11 个启用中的加载项（有道、云 Office、QuarkDrive、MSOfficePLUS、COMSOL、Genko、Calligraphy、Yd 等）全部 `LoadBehavior=0` 后，小文档 Open 降到 **0.8 秒**，公式构建从挂死降到 **0.1 秒**。

**判据**：`Documents.Open` 或 `OMaths` 挂死、且小文档也复现时，先怀疑加载项。批量改注册表属于系统级改动，必须先征得同意并备份原值。

## 5 病因二：兼容模式

加载项正常后，59 MB 的大文档仍然「永不返回」。原因是 python-docx 生成的 docx 默认把 `compatibilityMode` 写成 **14**（Word 2010），Word 2016 打开时走兼容模式转换，弹出一个不可见的提示，把 COM 堵死。

把 `word/settings.xml` 里的 `w:val` 改成 **15** 后，同一份文档 Open 从「永不返回」降到 **9 秒**。

**判据**：小文档正常、大文档 Open 不返回，且文档由 python-docx 生成时，先查 `compatibilityMode`，不要先怀疑段落或图片。

## 6 病因三：强杀后的 Resiliency

第三个病因只在「导出失败 → 强杀 WINWORD → 重试」之后出现：打开文档卡住，CPU 停在 12–13 秒不再增长，没有窗口，也没有锁文件。同一脚本换一份 docx 有时能开，很容易误判成「这份文档坏了」。

根因是反复 `Stop-Process -Name WINWORD -Force` 之后，Word 在 `HKCU\Software\Microsoft\Office\16.0\Word\Resiliency` 下留下 `DisabledItems` / `DocumentRecovery`，下次启动进入恢复/禁用状态，COM 打开被一个不可见对话框挂起。

清掉这个键再跑，31 页导出从卡 9 分钟变成 **1.9 秒**。修法不需要管理员：

```powershell
$r = "HKCU:\Software\Microsoft\Office\16.0\Word\Resiliency"
Stop-Process -Name WINWORD -Force -ErrorAction SilentlyContinue
Remove-Item -Path $r -Recurse -Force
```

## 7 排查顺序与判据

按下面顺序走，基本不会绕远：

1. **最小文档探针**：小文档也挂 → 查 Word 环境；只有目标文档挂 → 查文档。
2. **看 CPU 增量**：不涨就是挂起，不要再等。
3. **查加载项**：`HKCU\...\Word\Addins` 下逐个看 `LoadBehavior`；征得同意后临时置 0，并备份原值。
4. **查兼容模式**：python-docx 产物先确认 `compatibilityMode=15`。
5. **清 Resiliency**：凡是有过强杀 Word 的操作，重试前先清。
6. **最后才查文档内容**，以及 `%TEMP%\gen_py` 缓存。

一句话：**小文档也挂是环境问题，公式引擎挂是加载项，大文档不返回是兼容模式，强杀后重挂是 Resiliency。**

## 8 边界与未解

1. **加载项不能永久禁用**：`LoadBehavior=0` 会关掉用户日常功能；排查完要恢复，并复核 0 处不匹配。插件自更新还可能覆盖该值，需要改名 DLL 才稳定。
2. **兼容模式有副作用**：改成 15 后，旧版 Word 打开可能提示兼容性；这是有意的取舍，不是 bug。
3. **清 Resiliency 会丢掉崩溃恢复状态**：只在批量脚本重试前做，不要在日常使用中随手清。
4. **版本相关**：键路径是 Office 16.0（Word 2016/2019/365）；其他版本要换成对应版本号。
5. **未覆盖的情形**：文档本身损坏、`gen_py` 缓存损坏、宏/域更新卡死，仍可能表现为挂起；本文只处理「小文档也挂」这一类环境问题。

## 参考文献

- Microsoft. (2024a). *Document.CompatibilityMode property (Word)*. https://learn.microsoft.com/en-us/office/vba/api/word.document.compatibilitymode
- Microsoft. (2024b). *Registry entries for Office solutions*. https://learn.microsoft.com/en-us/visualstudio/vsto/registry-entries-for-office-solutions
