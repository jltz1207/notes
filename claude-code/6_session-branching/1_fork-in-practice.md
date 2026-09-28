---
title: Claude Code — Fork 實戰（video-to-notes）
tags: [claude-code, fork, troubleshooting, video-to-notes]
created: 2026-09-22
related: "[[claude-code-fork-vs-branch]]"
---

# Claude Code — Fork 實戰（video-to-notes）

> [!summary] 情境
> 在 `video-to-notes` 專案中，用多個 `/fork` 並行把粵語交易課程影片轉錄（`transcribe.py`，CPU、`int8`），再寫成 Obsidian notes。本 note 整理過程中遇到的狀況和解法。

---

## 1. 整體分工

```mermaid
flowchart TD
    M["Main session<br/>審閱、寫 note、決策"]
    M -->|/fork| F1["Fork 2db5d98f<br/>day7, day8 轉錄"]
    M -->|/fork| F2["Fork e669c196<br/>day9, day10 轉錄"]
    M -->|/fork| F3["Fork d521f0ac<br/>day11, day12 轉錄"]
    F1 & F2 & F3 -.->|"✗ 不回傳結果"| X["輸出只留在各自的 transcript<br/>要驗收就自己看 transcripts/"]
```

| 工作類型 | 放在哪裏 | 原因 |
|---|---|---|
| 轉錄（耗時、log 多、無需介入） | fork | 主線不被佔用，context 保持乾淨 |
| 寫 note、review draft | 主線 | 需要審閱，而且 fork 寫檔會被隔離守衛擋住（見 §5） |

---

## 2. 開多個 fork

- 可以開多個，在主線連續輸入 `/fork` 即可，它們會並排顯示在 panel 中。
- 背景 session **可以**再 `/fork`（v2.1.246 修好「從已 fork／已背景化的 session 再 fork」）。「最多三層」的深度上限屬於 fork **subagent**（`subagent_type: "fork"`），不是 `/fork` 這個指令。

### Directive 範本

```
/fork 請 /video-to-transcript day9, day10 的video。只處理 day9、day10 的檔案，不要動其他日子的檔案。執行前先確認 python 的路徑。
```

| Directive 中的句子 | 目的 |
|---|---|
| 「只處理 dayX」 | `transcribe.py audio` 會處理整個 `audio/` 資料夾，不限定範圍就會重複轉錄，或同時寫入同一個檔案 |
| 「先確認 python 路徑」 | 預防 exit code 127 |

### CPU contention

```mermaid
flowchart LR
    F1[Fork 1] --> CPU[(Single CPU)]
    F2[Fork 2] --> CPU
    F3[Fork 3] --> CPU
    CPU --> R["每個都變慢<br/>總時間 ≈ 逐個跑"]
```

- `--device cpu` 的轉錄是 CPU-bound，並行不會明顯縮短總時間，好處只是可以全部放在背景。
- 電腦明顯卡頓時，在 panel 中選一個按 `Ctrl+X` 停止（連按兩下會刪除），稍後再補跑。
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
    S{查看方式}
    S --> A["主線中 fork 下方的一行<br/>└ session running"]
    S --> B["選中 fork 按 Enter<br/>→ transcript / Shell details"]
    S --> C["另一個 terminal：<br/>claude agents<br/>claude agents --json"]
    S --> D["檢查 transcripts/ 資料夾<br/>（最可靠）"]
```

### Shell details 畫面

| 欄位或按鍵 | 意思 |
|---|---|
| `Status: running` / `Runtime` | 指令仍在跑，以及已執行多久 |
| `Output: No output available` | 通常**不是卡住**，見下方 |
| `←` / `Esc` | 返回或關閉面板 |
| `Ctrl+X` | **停止**該 session；連按兩下（兩秒內）會**刪除**它。小心誤按 |

- 官方快捷鍵表列的是 `Ctrl+X`，沒有 plain `x`；畫面底部若顯示不同按鍵，以提示為準。

長時間沒有 output 的常見原因：

1. CPU 轉錄本身就慢。
2. Python stdout buffering：output 被 pipe 而不是直接到 terminal 時會 buffer，可用 `python -u` 改善。
3. script 只在每個檔案完成時才 print，或 progress bar 輸出到 stderr。

檢查方法：看 `transcripts/` 有沒有新檔案，或在工作管理員看 `python.exe` 的 CPU 使用率。

### `/clear` 的時機

- 右下角提示「`/clear to save 611k tokens`」時，**先等所有 fork 完成**再 `/clear`——但理由不是「等結果回來」。副本是獨立 session，`/clear` 停不掉它，它的輸出也從來不會回到這裡。
- 真正的代價在主線這一側：`/clear` 清掉的是你對「每個 fork 被交代了什麼」的追蹤脈絡，之後要驗收 `transcripts/` 就少了對照依據。
- 建議順序：fork 全部完成 → 確認 `transcripts/` 齊全 → `/clear` → 開始新任務。

---

## 5. 錯誤排查

### 5.1 `Unknown command: /video-to-transcript`

- **原因：** `/video-to-transcript` 不是註冊好的 slash command，單獨輸入就會報錯。
- **為甚麼放進句子就能運作：** 放在 `/fork` 的 directive 或一般訊息中時，Claude 會把它當文字理解，再去用對應的 skill。
- **做法：** 統一用 `請 /video-to-transcript ...` 或 `/fork 請 /video-to-transcript ...`。

### 5.2 Background command failed with exit code 127

- 127 表示 **command not found**，例如 `python` 不在該 shell 的 PATH 中，或指令路徑寫錯。
- 做法：在 directive 中要求先確認 `python` 的路徑。

### 5.3 Fork 寫檔被隔離守衛擋住

```mermaid
flowchart TD
    A["Fork 用 Write / Edit 寫<br/>notes_draft/Day7/...md"] -->|"❌ 目標在共用 checkout (指向同一份 working directory)"| B["隔離守衛：<br/>background session 須先開 git worktree"]
    B --> S1["A. 回主線寫"]
    B --> S2["B. 讓 fork 進 worktree"]
    B --> S3["C. 關掉守衛"]
    S3 --> F["Edit .claude/settings.json<br/>worktree.bgIsolation = none"]
    F -->|"✅ 寫得進去"| G["但對當前 session 無效<br/>要新開的 session 才生效"]
```

| 層 | 為甚麼擋 |
|---|---|
| 隔離守衛 | 多個 fork 同時寫同一個工作目錄容易互相覆蓋（race condition）。官方原文：「Inside a git repository, Claude Code blocks writes to the shared checkout until Claude moves the session into a worktree.」 |
| 只管 Edit / Write 兩個 tool | 守衛的模式描述是「blocks **Edit/Write** in the main checkout」，範圍就是這兩個 tool |

轉錄 fork 沒被擋，就是因為檔案由 Python script 經 shell 寫入，不是用 Write tool——這與守衛的範圍描述一致。`[VERIFY]`（「shell 寫入筆記檔確實不被擋」這半句本 session 未實測。）

**設定 key 已確認**：`"worktree": {"bgIsolation": "none"}`，放在專案 `.claude/settings.json`。

**但改了不一定馬上有用**——隔離模式有**三層優先序**，`.claude/settings.json` 是最低層：

```mermaid
flowchart LR
    E1["1. env var<br/>CLAUDE_BG_ISOLATION"] --> E2["2. 該 job 的 state.json<br/>~/.claude/jobs/(id)/bgIsolation"]
    E2 --> E3["3. .claude/settings.json<br/>worktree.bgIsolation"]
```

第 2 層只要 job state 存在就直接 `return`，**永遠讀不到第 3 層**。實測（claude 2.1.283）：在一個已經跑起來的 background session 裡把 `bgIsolation` 設成 `"none"`，該 session 的守衛**不會**解除；生效時機是**之後新開**的 fork / background session。要在啟動當下就關掉，用 env var `CLAUDE_BG_ISOLATION=none`（優先序最高）。

> [!warning] 這不是死結
> 早期版本把這裡記成「守衛保護自己的設定檔 → 死結」。實際上 `.claude/settings.json` **可以**被 Edit／Write 改——守衛自己的錯誤訊息就是叫你去改那個檔，不可能同時擋它。真正讓人以為「關不掉」的是上面的優先序，不是權限被鎖死。

**解法：**

| 方法 | 做法 | 備註 |
|---|---|---|
| **A. 回主線寫 note**（推薦） | 在主線輸入「從 day7 Part C 開始寫 note」 | 分工最清楚 |
| B. 讓 fork 用 worktree | 回答 fork「好，開 git worktree」，寫完 merge 回 main | 適合多個 fork 並行寫 note |
| C. 關掉守衛 | 設好 `worktree.bgIsolation: "none"` 之後**另開** fork，或以 `CLAUDE_BG_ISOLATION=none` 啟動 | 救不了當前 session。有多個 fork 並行時，仍有互相覆蓋 `progress.md` 等共用檔案的風險 |

### 5.4 git 顯示中文檔名為亂碼

- `\351\201\270...` 是 git 把非 ASCII 檔名以八進制 escape 顯示，檔案本身沒問題。

```bash
git config --global core.quotepath false
```

---

## 6. Checklist

- [ ] directive 寫明處理範圍，只處理指定的 day
- [ ] directive 提醒先確認 `python` 路徑
- [ ] CPU 轉錄最多同時跑 2 至 3 個，注意卡頓
- [ ] 用 panel、`claude agents` 或 `transcripts/` 檢查進度
- [ ] 寫 note 留在主線
- [ ] 所有 fork 完成、輸出確認齊全後才 `/clear`（`/clear` 不會停掉 fork，但會清掉你追蹤各 fork 交代內容的脈絡）