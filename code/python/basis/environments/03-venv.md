---
title: Virtual Environment（venv）
aliases: [venv, virtual environment]
tags: [python, environment]
created: 2026-08-03
related: ["[[02-uv-and-pip]]"]
---

# Virtual Environment (venv)

- 專案裡的一個資料夾，有自己的 Python interpreter 和自己的一組 library

**沒有 venv**：電腦上所有專案共用同一組 library。一個專案需要 1.1 版，另一個需要 1.2 版，就會壞掉。

**有 venv**：每個專案都有自己獨立的一組 library。

---
## 用 uv 設定 venv（最新的做法）

1. pip install uv（在全域環境安裝 uv），**uv self update**（更新到最新版）

2. uv init
    - 把空資料夾變成設定完整的 Python 專案，不用自己建立設定檔和目錄結構。

3. uv venv（建立 venv 目錄）

4. uv add python-dotenv

5. uv add -r requirement.txt

`uv` 會自動尋找 virtual environment。找不到時，它會一次完成：**自動建立**、啟用、安裝 library，並產生 lockfile（記錄版本）。

---
## 用 pip 設定 venv（舊的做法）

1. python -m venv venv
- 叫 Python 執行 venv module，在專案目錄建立名為 venv 的新資料夾。
- **結果**：新資料夾裡有一份 python.exe，以及放 library 的 site-packages 資料夾。

2. `.\venv\Scripts\Activate.ps1`
- 改變 terminal 的設定，之後輸入 `python` 或 `pip`，用的是**這個資料夾裡**的版本，不是全域的。

3. pip install python-dotenv
- 現在 venv 已經啟用，`pip` 會看本地的 `site-packages` 資料夾。它是空的，所以把 library 下載並安裝到**這個**專案資料夾裡。

```text
venv
├── Include
├── Lib
└── Scripts
    ├── activate
    ├── activate.bat
    ├── Activate.ps1
    ├── deactivate.bat
    ├── dotenv.exe
    ├── pip.exe
    ├── pip3.10.exe
    ├── pip3.exe
    ├── python.exe
    └── pythonw.exe
```

---

**總結：前後對照**

| 動作 | 全域（沒有 venv） | 本地（有 venv） |
| :---- | :---- | :---- |
| **Library 放在哪裡？** | `C:\Users\User\AppData...` | `D:\Jason_codespace\python\test\venv` |
| **安裝工具** | 混亂，影響整台電腦 | 乾淨，只影響這個專案 |
| **搬移專案** | 困難（要記住每個 library） | 容易（只要分享 `requirements.txt`） |
| **出錯風險** | 高（"Requirement already satisfied"） | 低（全部隔離） |
