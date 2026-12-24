---
title: uv 與 pip
aliases: [uv, pip]
tags: [python, environment, uv]
created: 2026-08-03
related: ["[[01-project-environments]]", "[[03-venv]]"]
---

# uv, pip

## uv

- package manager（以專案為單位）
- 類似 npm

---
### 3. 一定要用的工具：`uv`（Python 的「Dotnet CLI」）

從 C# 過來的人不會喜歡標準的 `pip`，因為它慢，而且預設全域安裝。該用的是 `uv`：用 Rust 寫的，比傳統工具快 10-100 倍。

- **安裝 package**：相當於 `dotnet add package OpenAI`：

  ```bash
  uv add openai
  ```

- **還原 package**：相當於 `dotnet restore`：

  ```bash
  uv sync
  ```

- **執行 app**：相當於 `dotnet run`：

  ```bash
  uv run fastapi dev main.py
  ```

1. **不要全域使用 `pip install`**：就像把每個 NuGet package 都裝進 Windows 的 System32。一律使用 `.venv`。
2. **把 `uv.lock` 加進 commit**：和 `packages.lock.json` 一樣，確保團隊每個人（以及 production server）用的 library 版本完全相同。
3. **用 `uv`**：它提供和 Visual Studio 一樣快速的開發回饋。

---
## 核心差別

| 項目 | pip | uv |
| :---- | :---- | :---- |
| **速度** | 一般（可能很慢） | **非常快**（通常快 10-100x） |
| **用什麼寫的** | Python | **Rust** |
| **範圍** | 只安裝 package | 管理 **Python 版本、venv 和安裝** |
| **可靠度** | 可能陷入 dependency hell | 用進階的 resolver 避免衝突 |
| **檔案** | 到處留下檔案 | 用全域 cache（節省磁碟空間） |

---
## 為什麼 uv 這麼受歡迎？

- **不會出現 "Python Not Found" 錯誤**：`uv` 可以自己下載和安裝 Python。需要 Python 3.12 但只有 3.10 時，輸入 `uv python install 3.12` 就好。
- **磁碟空間**：10 個專案都用 `python-dotenv` 時，`pip` 會下載 10 次；`uv` 只下載**一次**到集中的 cache，再 link 到各專案，可以省下好幾 GB。
- **單一執行檔**：安裝 `uv` 不需要先裝 Python。它是一個檔案，管理其他所有東西。
