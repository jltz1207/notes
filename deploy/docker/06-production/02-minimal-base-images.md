---
title: 精簡 Base Image
aliases: [slim, alpine, distroless]
tags: [docker, base-image, alpine, slim, security]
created: 2026-08-04
related: ["[[02-container-lifecycle]]", "[[01-multi-stage-builds]]", "[[03-buildkit]]"]
updated: 2026-10-29
---
# 精簡 Base Image

## 1. 縮小 image 的作業系統底座

- **`python:3.11`（標準版）**：基於完整的 Debian Linux，裡面連 `wget`、`curl`、甚至各種用不到的系統工具、小遊戲都裝好了。
    - 漏洞多、體積約 1GB。
- **`python:3.11-slim`（精簡版）**：同樣是 Debian，但把 90% 用不到的系統工具全部刪掉，只留下執行 Python 所需的最基本底座。
    - 安全、體積約 100 多 MB。
- **Alpine Linux（極致微型版）**：一個專門為安全和體積設計的獨立 Linux 發行版，整個作業系統只有約 5 MB。

> Alpine 沒有 `bash`，進 container 要用 `sh`，見 [../02-cli/02-container-lifecycle.md](../02-cli/02-container-lifecycle.md) <u>Section 2</u>。

---
## 2. 最小化攻擊面（Minimize Attack Surface）

假設標準版 Linux 內建了 1000 個系統工具，其中 5 個有安全漏洞（CVE），駭客就能透過這 5 個漏洞打穿你的 container。

- 改用 slim 或 Alpine，裡面只剩 50 個最基礎的工具，漏洞數量直接歸零或只剩 1 個。
- 沒有那些工具，駭客連落腳發動攻擊的機會都找不到。

> 這就是企業雲端部署最看重的「防禦力」。數字為示意（原筆記的假設例子）。

搭配 multi-stage build，用完整版編譯、用 slim 執行，見 [01-multi-stage-builds.md](01-multi-stage-builds.md)。
