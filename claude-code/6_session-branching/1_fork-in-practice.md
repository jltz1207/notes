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
    F1 & F2 & F3 -->|final result| M
```

| 工作類型 | 放在哪裏 | 原因 |
|---|---|---|
| 轉錄（耗時、log 多、無需介入） | fork | 主線不被佔用，context 保持乾淨 |
| 寫 note、review draft | 主線 | 需要審閱，而且 fork 寫檔會被隔離守衛擋住（見 §5） |

---

## 2. 開多個 fork

- 可以開多個，在主線連續輸入 `/fork` 即可，它們會並排顯示在 panel 中。
- **fork 不能再開 fork**，全部必須由主線發出。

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
- 電腦明顯卡頓時，在 panel 中選一個按 `x` 停止，稍後再補跑。
- 並行最有效的組合，是兩件互不相干、不搶同一資源的工作，例如一個轉錄、一個整理舊 note。

---

## 3. 主線跑 vs fork 跑

| | 主線 | `/fork` |
|---|---|---|
| 主線是否被佔用 | 會 | 不會 |
| 主線 context | 堆滿 shell 指令和 log | 只有指令和結果 |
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
| `x` | **停止該指令，小心誤按** |

長時間沒有 output 的常見原因：

1. CPU 轉錄本身就慢。
2. Python stdout buffering：output 被 pipe 而不是直接到 terminal 時會 buffer，可用 `python -u` 改善。
3. script 只在每個檔案完成時才 print，或 progress bar 輸出到 stderr。

檢查方法：看 `transcripts/` 有沒有新檔案，或在工作管理員看 `python.exe` 的 CPU 使用率。

### `/clear` 的時機

- 右下角提示「`/clear to save 611k tokens`」時，**先等所有 fork 完成**，結果才會回到主線。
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

### 5.3 Fork 寫檔被隔離守衛擋住（死結）

```mermaid
flowchart TD
    A["Fork 用 Write tool 寫<br/>notes_draft/Day7/...md"] -->|❌ Error writing file| B["隔離守衛：<br/>background session 須先開 git worktree"]
    B --> C["選擇：關掉隔離守衛"]
    C --> D["嘗試寫 .claude/settings.json"]
    D -->|Write tool| E["❌ 守衛保護自己的設定檔"]
    D -->|shell| F["❌ 權限分類器<br/>[Self-Modification]"]
    E & F --> G["死結"]
```

| 層 | 為甚麼擋 |
|---|---|
| 隔離守衛 | 多個 fork 同時寫同一個工作目錄容易互相覆蓋（race condition） |
| 守衛保護自己的設定檔 | 否則 fork 可以自行解除限制 |
| `[Self-Modification]` | Claude 修改自己的權限設定屬受保護動作，這是刻意的安全設計 |

轉錄 fork 沒被擋，推測是因為檔案由 Python script 經 shell 寫入，而不是用 Write tool `[VERIFY]`。

**解法：**

| 方法 | 做法 | 備註 |
|---|---|---|
| **A. 回主線寫 note**（推薦） | 在主線輸入「從 day7 Part C 開始寫 note」 | 分工最清楚 |
| B. 讓 fork 用 worktree | 回答 fork「好，開 git worktree」，寫完 merge 回主 branch | 適合多個 fork 並行寫 note |
| C. 自己關守衛 | 由你手動修改 `.claude/settings.json` 或到 `/config` 調整 | 守衛的設定 key 未確認 `[VERIFY]`。有多個 fork 並行時，有互相覆蓋 `progress.md` 等共用檔案的風險 |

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
- [ ] 所有 fork 完成並確認輸出後才 `/clear`

## Self-Test

1. 為甚麼 3 個 CPU 轉錄 fork 並行，總時間不會明顯縮短？
2. `Output: No output available` 有哪三個可能原因？
3. Fork 寫 note 被擋時，為甚麼 Claude 不能自行關掉守衛？
4. `/video-to-transcript` 單獨輸入會報錯，放進 `/fork` directive 卻能運作，原因是甚麼？
5. 在甚麼時機執行 `/clear` 才安全？