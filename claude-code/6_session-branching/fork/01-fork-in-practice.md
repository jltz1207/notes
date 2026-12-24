---
title: Claude Code — Fork 實戰（video-to-notes）
aliases: [claude-code-fork-in-practice, fork 實戰]
tags: [claude-code, fork, troubleshooting, video-to-notes]
created: 2026-09-22
related:
  - "[[01-branch-vs-fork-vs-subtask]]"
  - "[[02-isolation-guards]]"
  - "[[02-operation]]"
---

# Claude Code — Fork 實戰（video-to-notes）

> [!summary] TL;DR
> - 情境：在 `video-to-notes` 專案中，用多個 `/fork` 並行轉錄粵語交易課程影片（`transcribe.py`，CPU、`int8`），主線負責寫 Obsidian notes。
> - 分工：轉錄（耗時、log 多）放 fork；寫 note 留主線——fork 用 Edit/Write 寫進共用 checkout 會被隔離守衛擋。
> - Directive 要寫明「只處理 dayX」和「先確認 python 路徑」，否則會重複轉錄或 exit code 127。
> - CPU-bound 的工作並行不會變快，好處只是全部丟到背景。
> - 改 `worktree.bgIsolation` 救不了已經在跑的 fork，只對之後新開的 session 生效。

> [!info] 查證
> - 查證日期：2026-09-29；隔離守衛的實測版本為 claude 2.1.283，其餘操作在 2.1.28x 期間進行。
> - 已對照官方 Agent view 文件：快捷鍵、`worktree.bgIsolation`、守衛例外。
> - 標 **未查證／推論** 的部分沒有官方出處，也還沒實測。

---
## 1. 整體分工

```mermaid
flowchart TD
    M["Main session<br/>審閱、寫 note、決策"]
    M -->|/fork| F1["Fork 2db5d98f<br/>day7, day8 轉錄"]
    M -->|/fork| F2["Fork e669c196<br/>day9, day10 轉錄"]
    M -->|/fork| F3["Fork d521f0ac<br/>day11, day12 轉錄"]
    F1 & F2 & F3 -.->|"✗ 不自動回傳結果"| X["輸出只留在各自的 transcript<br/>要驗收就看 peek panel 或 transcripts/"]
```

- 三個 fork 平行轉錄，各自處理兩天的內容，主 session 不會被佔用。
- 虛線是重點：fork 不會自動回報，要自己去驗收。

| 工作類型 | 放在哪裏 | 原因 |
|---|---|---|
| 轉錄（耗時、log 多、無需介入） | fork | 主線不被佔用，context 保持乾淨 |
| 寫 note、review draft | 主線 | 需要審閱，而且 fork 寫檔會被隔離守衛擋住（見 <u>Section 5.1</u>） |

---
## 2. 開多個 fork

- 可以開多個，在主線連續輸入 `/fork` 即可，每個都在 agent view 裡自己一列。
- 背景 session **可以**再 `/fork`。「最多三層」的深度上限屬於 fork **subagent**（`subagent_type: "fork"`），不是 `/fork` 這個指令（**未查證**）。

---
### Directive 範本

```text
/fork 請 /video-to-transcript day9, day10 的video。只處理 day9、day10 的檔案，不要動其他日子的檔案。執行前先確認 python 的路徑。
```

| Directive 中的句子 | 目的 |
|---|---|
| 「只處理 dayX」 | `transcribe.py audio` 會處理整個 `audio/` 資料夾，不限定範圍就會重複轉錄，或同時寫入同一個檔案 |
| 「先確認 python 路徑」 | 預防 exit code 127 |

---
### CPU contention

```mermaid
flowchart LR
    F1[Fork 1] --> CPU[(Single CPU)]
    F2[Fork 2] --> CPU
    F3[Fork 3] --> CPU
    CPU --> R["每個都變慢<br/>總時間 ≈ 逐個跑"]
```

- `--device cpu` 的轉錄是 CPU-bound，並行不會明顯縮短總時間，好處只是可以全部放在背景。
- 電腦明顯卡頓時，在 agent view 選一個按 `Ctrl+X` 停止（兩秒內再按一次會刪除），稍後再補跑。
- 並行最有效的組合，是兩件互不相干、不搶同一資源的工作，例如一個轉錄、一個整理舊 note。

---
## 3. 主線跑 vs fork 跑

| | 主線 | `/fork` |
|---|---|---|
| 主線是否被佔用 | 會 | 不會 |
| 主線 context | 堆滿 shell 指令和 log | 只有一行 confirmation（`session running` + row 名 + session ID）；副本的輸出不會進來 |
| 適合 | 需要邊做邊指示 | 長時間、無需盯著的工作 |

> [!note] 主線也可以跑
> day9、day10 在主線失敗，是因為中途 interrupt 加上 exit code 127，並不是主線不能跑。

---
## 4. 查看 fork 狀態

```mermaid
flowchart TD
    S{"查看方式"}
    S --> A["主線中 /fork 下方的一行<br/>session running · 名稱 · ID"]
    S --> B["agent view 選中該列<br/>Space → peek panel<br/>Enter / → → attach"]
    S --> C["另一個 terminal：<br/>claude agents<br/>claude agents --json"]
    S --> D["檢查 transcripts/ 資料夾<br/>（最可靠）"]
```

peek panel 與 attach 的完整按鍵見 [02-operation.md](02-operation.md)。

---
### 4.1 fork 內部的 background shell

attach 進 fork 之後，fork 用來跑 `transcribe.py` 的 background Bash 指令有自己的詳情畫面（Shell details）。這是**指令**的畫面，不是 agent view 的 session 列。

| 欄位 | 意思 |
|---|---|
| `Status: running` / `Runtime` | 指令仍在跑，以及已執行多久 |
| `Output: No output available` | 通常**不是卡住**，見下方 |

- 這個畫面的按鍵以底部提示為準。agent view 的 `Ctrl+X`（停止／刪除 **session**）是另一個畫面的快捷鍵，別套用過來（這個畫面本身的按鍵**未查證**）。

長時間沒有 output 的常見原因：

1. CPU 轉錄本身就慢。
2. Python stdout buffering：output 被 pipe 而不是直接到 terminal 時會 buffer，可用 `python -u` 改善。
3. script 只在每個檔案完成時才 print，或 progress bar 輸出到 stderr。

檢查方法：看 `transcripts/` 有沒有新檔案，或在工作管理員看 `python.exe` 的 CPU 使用率。

---
### 4.2 `/clear` 的時機

- 右下角提示「`/clear to save 611k tokens`」時，**先等所有 fork 完成**再 `/clear`——但理由不是「等結果回來」。副本是獨立 session，`/clear` 停不掉它，它的輸出也從來不會自動回到這裡。
- 真正的代價在主線這一側：`/clear` 清掉的是你對「每個 fork 被交代了什麼」的追蹤脈絡，之後要驗收 `transcripts/` 就少了對照依據。
- 建議順序：fork 全部完成 → 確認 `transcripts/` 齊全 → `/clear` → 開始新任務。

---
## 5. 疑難排解

### 5.1 Fork 寫 note 被隔離守衛擋住

**症狀**：fork 用 `Write` / `Edit` 寫 `notes_draft/Day7/...md`，被擋下，要求先搬進 git worktree。

```mermaid
flowchart LR
    A["轉錄 fork 跑 transcribe.py<br/>（經 shell 寫 transcripts/）"] -->|"沒被擋"| OK["寫入成功"]
    B["Fork 用 Write / Edit 寫<br/>notes_draft/Day7/...md"] -->|"❌ 目標在共用 checkout"| G["隔離守衛：須先搬進 git worktree"]
```

- 守衛只管 `Edit` / `Write` tool 寫共用 checkout。
    - 轉錄 fork 沒被擋，是因為檔案由 Python script 經 shell 寫入。
    - 「shell 寫入筆記檔也不會被擋」這半句**未實測**。
- 把 `worktree.bgIsolation` 設成 `"none"` 後，**已經在跑的 fork 守衛不會解除**，只有之後新開的 fork / background session 生效（實測，claude 2.1.283）。

**處理方式**（本篇採用 A）：

| 方法 | 做法 |
|---|---|
| **A. 回主線寫 note** | 在主線輸入「從 day7 Part C 開始寫 note」 |
| B. 讓 fork 進 worktree | 回答 fork「好，開 git worktree」，寫完 merge 回 main |
| C. 關掉守衛 | 設 `worktree.bgIsolation: "none"` 後**另開** fork |

> 本節是 [02-isolation-guards.md](../02-isolation-guards.md) <u>Section 0</u> 實測紀錄的摘要（2026-09-29 補寫）；守衛的例外條件、關掉的風險見該篇 <u>Section 2</u>、<u>Section 5.1</u>。

---
### 5.2 git 顯示中文檔名為亂碼

- `\351\201\270...` 是 git 把非 ASCII 檔名以八進制 escape 顯示，檔案本身沒問題。

```bash
git config --global core.quotepath false
```

---
## 6. Checklist

- [ ] directive 寫明處理範圍，只處理指定的 day
- [ ] directive 提醒先確認 `python` 路徑
- [ ] CPU 轉錄最多同時跑 2 至 3 個，注意卡頓
- [ ] 用 agent view（`Space` peek）、`claude agents` 或 `transcripts/` 檢查進度
- [ ] 寫 note 留在主線
- [ ] 所有 fork 完成、輸出確認齊全後才 `/clear`（`/clear` 不會停掉 fork，但會清掉你追蹤各 fork 交代內容的脈絡）
