---
title: git add 的範圍
aliases:
  - stage
  - git add
tags:
  - git
created: 2026-09-29
related:
  - "[檔案狀態](../basic-concept/status.md)"
---
## TL;DR

- `git add .` 只處理目前目錄；`-A` 整個 repo；兩者都含 untracked。
- `-u` 和 `-p` 只處理已追蹤的檔案。

---
## Stage command
- `git add` 把變更放進 staging area，準備下次 commit。不同寫法的範圍不同，例如 `git add .` 只處理**目前目錄（及其子目錄）**：

| 指令 | 範圍 | 包含 untracked？ |
|---|---|---|
| `git add .` | 目前目錄 | ✅ |
| `git add -A` | 整個 repo | ✅ |
| `git add -u` | 整個 repo | ❌ 只加入已追蹤檔案的修改和刪除 |
| `git add <file>` | 指定檔案 | ✅ |
| `git add -p` | 逐段選擇 | ❌ 只處理已追蹤檔案 |