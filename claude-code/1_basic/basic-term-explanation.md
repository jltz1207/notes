---
title: Claude Code — 基本名詞：Harness 與 stdin
aliases: [harness, stdin, 標準輸入]
tags: [claude-code, basics, terminology]
created: 2026-08-11
related: ["[[00-basic]]", "[[claude-code/1_basic/tools/00-concept]]"]
---

# Claude Code — 基本名詞：Harness 與 stdin

> [!summary] TL;DR
> - **Harness** 是包在 model 外面的那層工程程式碼：agent loop、tool 執行、context 管理、權限、狀態持久化、sub-agent 調度都靠它。Claude Code 本身就是一個 harness。
> - **stdin** 是程式啟動時自帶的三條標準管道之一（fd 0）；來源可以是鍵盤、檔案（`<`）或另一個程式（`|`），程式這一端分不出來源。

---
## 1. 什麼是 Harness？

Harness = 包在 model 外面、把「文字預測器」變成「能做事的 agent」的那一整層工程程式碼。

Model 本身只做一件事：吃 tokens、吐 tokens。
- 它不會讀檔、不會執行指令
- 沒有記憶，不知道自己上一輪做了什麼

所有這些能力都來自 harness：

| Harness 負責的事 | 具體內容 |
|---|---|
| **Agent loop** | 收到 tool_use → 執行 → 把 tool_result 塞回去 → 再呼叫 model，直到沒有 tool call 為止 |
| **Tool 定義與執行** | 提供 schema 給 model、實際去跑 `Read` / `Bash` / `Edit`、處理錯誤 |
| **Context 管理** | System prompt 組裝、載入 `CLAUDE.md`、compaction、決定什麼進 context window |
| **權限與安全** | Permission prompt、allowlist、hooks 的 blocking |
| **狀態持久化** | Session、memory、checkpoint |
| **Sub-agent 調度** | 開子 agent、隔離 context、收斂結果 |

---
### 1.1 Claude Code 本身就是一個 harness

以 hook 為例，tool 執行前後的這些事都是 Claude Code 這個 harness 在做：
- 去查設定檔
- 跑你的 script
- 把 exit code 2 的 stderr 塞回 conversation

---
## 2. stdin

stdin = standard input（標準輸入），是每個程式一啟動就自帶的三條資料管道之一。

---
### 2.1 三條標準管道

任何程式跑起來，作業系統都會自動接上三條 stream：

| 名稱 | 編號 (fd) | 方向 | 預設接到哪 |
|---|---|---|---|
| **stdin** | 0 | 資料**流進**程式 | 鍵盤 |
| **stdout** | 1 | 正常結果**流出** | 螢幕 |
| **stderr** | 2 | 錯誤訊息**流出** | 螢幕 |

---
### 2.2 stdin 可以接到不同來源

```text
              ┌─────────────────┐
鍵盤    ──────┤                 │
檔案 (<) ─────┤   stdin (fd 0)  ├──→ 你的程式
程式 (|) ─────┤                 │
網路等  ──────┤                 │
              └─────────────────┘
```

> 程式那一端永遠只看到「stdin」，它分不出、也不在乎來源是哪個。

同一個 script：

```python
# script.py
import sys
for line in sys.stdin:      # 逐行迭代
    print(line.strip())
```

三種餵資料的方式：

```shell
# 1. 從鍵盤打字
python script.py

# 2. 用 pipe 把上一個程式的 stdout 接過來
cat data.json | python script.py

# 3. 用 < 把檔案內容灌進去
python script.py < data.json
```
