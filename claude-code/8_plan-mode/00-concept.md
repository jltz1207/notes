---
title: Claude Code — Plan Mode 概念與流程
aliases: [plan mode, permission mode plan]
tags: [claude-code, plan-mode, permissions]
created: 2026-09-29
related: ["[[01-bash-and-enforcement]]", "[[02-settings-and-model]]"]
source: https://code.claude.com/docs/en/permission-modes#analyze-before-you-edit-with-plan-mode
---

# Claude Code — Plan Mode 概念與流程

> [!summary] TL;DR
> - `plan` 是一個 **permission mode**（跟 `default`/`acceptEdits`/`auto` 同一層）：Claude 可以讀檔、跑 shell 指令探索、寫計畫，但**不改你的 source**，要等你核准計畫才會開始改。
> - 進入方式：`Shift+Tab` 循環切換、`/plan [description]`、`claude --permission-mode plan`、`defaultMode: "plan"`。
> - 計畫寫好後 Claude 呼叫 `ExitPlanMode` 交給你審核。核准 = **離開 plan mode 並切換到你選的 mode**，接著開始改 code。
> - 「edit 被擋」是 client 端強制執行，不是靠 prompt 請 Claude 自律。**唯一例外**：在 interactive terminal 中、而且 `bypassPermissions` 在 mode cycle 裡時，plan mode 的封鎖不會被強制執行（見 [01-bash-and-enforcement.md](01-bash-and-enforcement.md)）。

---
## 1. 在 permission modes 中的位置

| Mode | 不用問你就能跑的東西 | 適合 |
|---|---|---|
| `default`（UI 名稱：**Manual**） | 只有 reads | 每個動作都自己審 |
| `acceptEdits` | reads、file edits、常見的檔案系統指令（`mkdir`、`touch`、`mv`、`cp`…） | 一邊看一邊迭代 |
| **`plan`** | reads，以及 auto mode 可用時經 **classifier 核准**的指令 | 改動之前先探索 codebase |
| `auto` | 全部，但有背景 safety check | 長任務、減少 permission prompt |
| `dontAsk` | reads 和 pre-approved tools；其他會 prompt 的一律 deny | 鎖死的 CI/script |
| `bypassPermissions` | 全部 | 只限隔離的 container/VM |

> [!note] v2.1.283 起，interactive terminal 和 VS Code session 的內建起始 mode 是 **`auto`**（更早的版本只有 Pro/Max/Team 是這樣）。所以舊筆記「開機預設就是 Default」的前提已經不成立。

---
## 2. 進入與離開

### 2.1 進入

| 方式 | 效果 |
|---|---|
| `Shift+Tab` | 循環切換 mode，直到 status bar 顯示 `⏸ plan mode on` |
| `/plan` | 直接進入 plan mode |
| `/plan fix the auth bug` | 進入 plan mode，並**馬上開始**處理這個任務 |
| `claude --permission-mode plan` | session 一開始就在 plan mode |
| `permissions.defaultMode: "plan"` | 設成新 session 的起始 mode（詳見 [02-settings-and-model.md](02-settings-and-model.md)） |
| Claude 呼叫 `EnterPlanMode` tool | Claude 自己切進去，**不需要**你核准（見 `tools/01-all-tools.md:738`） |

---
### 2.2 `Shift+Tab` 的循環順序（CLI）

```mermaid
flowchart LR
  AUTO["auto"] -->|"第一次按"| D["default<br>⏸ manual mode on"]
  D --> AE["acceptEdits<br>⏵⏵ accept edits on"]
  AE --> P["plan<br>⏸ plan mode on"]
  P -->|"有啟用 optional modes"| BP["bypassPermissions<br>（有啟用才出現）"]
  BP --> AUTO2["auto<br>（可用才出現，排最後）"]
  P -->|"沒有 optional modes"| D
```

- 從 `auto` 按第一下會跳到 `default`，之後依序是 `default` → `acceptEdits` → `plan` → 回到 `default`。
- optional modes 排在 `plan` 之後：`bypassPermissions` 在前，`auto` 在最後。
- `dontAsk` **永遠不會**出現在 cycle 裡，只能用 `--permission-mode dontAsk` 設定。

---
### 2.3 離開

| 方式 | 結果 |
|---|---|
| 再按 `Shift+Tab` | 離開 plan mode，**不核准**任何計畫 |
| 核准計畫 | 離開 plan mode，並切換到你選的 mode |

---
## 3. 完整流程

```mermaid
flowchart TD
  A["進入 plan mode"] --> B["Claude 讀檔、跑探索用的指令<br>可能用 AskUserQuestion 問你"]
  B --> C["寫出計畫"]
  C --> D["呼叫 ExitPlanMode<br>（這一步一定會 prompt 你）"]
  D --> E{"你的選擇"}
  E -->|"Ctrl+G"| F["在預設的 text editor 直接改計畫"]
  F --> E
  E -->|"No, keep planning"| G["留在 plan mode<br>告訴 Claude 要改什麼"]
  G --> B
  E -->|"Yes, and use auto mode"| H["離開 plan mode → auto"]
  E -->|"Yes, manually approve edits"| I["離開 plan mode → 每個 edit 逐一核准"]
  H --> J["開始改 code"]
  I --> J
```

- 計畫寫完後一定會停在 `ExitPlanMode` 等你選，不會自己開始改 code。
- 選「No, keep planning」會回到讀檔階段；兩個「Yes」的差別只在之後的 edit 要不要逐一核准。

---
### 3.1 核准畫面的選項

| 選項 | 核准後的 mode |
|---|---|
| **Yes, and use auto mode** | `auto` |
| ↳ auto mode 不可用時（例如組織關掉了），這個選項會變成 **Yes, auto-accept edits** | `acceptEdits` |
| ↳ session 啟動時開了 bypass permissions，這個選項會變成 **Yes, and switch to BYPASS PERMISSIONS (no further prompts) for this session** | `bypassPermissions` |
| **Yes, manually approve edits** | 逐一審每個 edit（Manual） |
| **No, keep planning** | 留在 `plan` |
| （`showClearContextOnPlanAccept` 開啟時，會多出排在第一個的選項）核准並**清掉 planning context** | 依你的選擇而定 |

其他細節：

- `Ctrl+G`：在核准之前，用預設的 text editor 打開計畫直接編輯。
- 核准計畫時，session 會依照計畫內容自動產生標題，除非你已經替 session 命名。
- 核准後想再規劃，就用 `Shift+Tab` 切回 plan mode，或在下一個 prompt 前面加 `/plan`。

---
## 4. 什麼時候用、什麼時候不用

| 用 | 不用 |
|---|---|
| 改動跨多個檔案，或需要做 architecture 決策 | 目標明確的小改動（typo、改一行設定） |
| 對 codebase 不熟，想先看 Claude 怎麼理解它 | 你已經知道要改哪裡、怎麼改 |
| 怕 Claude **一開始就選錯整體方向** | 怕 Claude 在**執行時違反某條已知規則**：這要靠 `CLAUDE.md`/hook/`permissions.deny`，見 `decisions/01-plan-mode-vs-tight-claude-md.md` |

> [!warning] Plan mode 只在動手前審一次
> 核准之後就進入其他 mode，plan mode 不會逐步檢查每個 edit 是否照著計畫做。

---
## 5. 動手驗證

1. 在任意一個 git repo 裡執行 `claude --permission-mode plan`，確認 status bar 顯示 `⏸ plan mode on`。
2. 輸入 `rename the README title to "Test"`：Claude 應該只提出計畫，不應該改檔。計畫出現後，按 `Ctrl+G` 修改一行，再選 **No, keep planning**，觀察 Claude 有沒有讀到你的修改。
3. 按 `Shift+Tab`，確認離開 plan mode 時沒有任何檔案被改動（`git status` 是乾淨的）。
4. 再用 `/plan` 做一次，這次選 **Yes, manually approve edits**，確認之後每個 edit 都會跳出 prompt。

---
## References

- 官方文件：[Permission modes → Plan mode](https://code.claude.com/docs/en/permission-modes#analyze-before-you-edit-with-plan-mode)、[Commands → `/plan`](https://code.claude.com/docs/en/commands)
- `tools/01-all-tools.md:732-743`：`EnterPlanMode` / `ExitPlanMode`，以及兩者 prompt 行為的不對稱
- `decisions/01-plan-mode-vs-tight-claude-md.md`：Plan mode 和寫得嚴謹的 `CLAUDE.md` 各自防哪一種錯誤
- `workflows/02-plan-mode-prompting.md`：在 plan mode 中怎麼寫 prompt
