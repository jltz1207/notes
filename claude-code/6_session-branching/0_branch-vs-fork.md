---
title: Claude Code — Fork 與 Branch 機制
tags: [claude-code, session, fork, branch, dev-tools]
created: 2026-09-22
related: "[[claude-code-fork-in-practice]]"
---

# Claude Code — Fork 與 Branch 機制

> [!summary] TL;DR
> - `/branch`：複製對話並**切換過去**，由你親自操作，類似對對話執行 `git checkout -b`。
> - `/fork [prompt]`：**你不移動**。它把整段對話複製成一個獨立的 background session（agent view 裡自己一列），你留在原 session 繼續工作。**副本的結果不會回到這裡**——那是 `/subtask`。
> - `claude --continue --fork-session`：從 terminal 建立一個獨立的新 session。

> [!note] `/fork` 的版本演變
> 官方文件：v2.1.212 以上，`/fork` 把目前對話複製到新的 background session；v2.1.161 到 v2.1.211，以及 agent view 被關閉時，`/fork` 改為啟動 forked subagent。
>
> | | 舊行為（v2.1.161–v2.1.211，或 agent view 關閉） | 新行為（v2.1.212+） |
> |---|---|---|
> | 產物 | forked subagent | 新的 background session |
> | 結果去向 | 回到目前對話 | 獨立，在 agent view 中管理 |
> | 你所在的位置 | 留在原對話 | 留在原對話，繼續工作 |
>
> **新版 `/fork` 的細節**
> - 可以帶 prompt：帶了，副本會立刻開始處理；沒帶，副本會在 agent view 等你給第一個 prompt。
> - Worktree 隔離：除非副本是 edits in place，否則 Claude Code 會指示它在修改 code 前先建立自己的 worktree（需要 v2.1.221 以上）。
>
> 舊行為現在由 `/subtask` 負責。網路上有些 guide 把 `/fork` 講成「複製到新 session，再用 `/resume` 切回主 session」——這不是官方文件現在的描述，也無法確認那是哪一版的行為，建議別照它操作。

---

## 1. 三種「複製」方式總覽

```mermaid
flowchart TD
    Q{"想做什麼？"}
    Q -->|"在 session 外<br/>建立獨立新 session"| CLI["claude --continue --fork-session<br/>claude --resume [id] --fork-session"]
    Q -->|"在 session 內<br/>自己換方向試"| BR["/branch [name]"]
    Q -->|"在 session 內<br/>把對話複製出去另開一條線"| FK["/fork [prompt]"]
```

### 1.1 CLI：`--fork-session`

```bash
# Fork the most recent session
claude --continue --fork-session

# Pick a session to fork (opens picker)
claude --resume --fork-session

# Fork by session ID
claude --resume <session-id> --fork-session
```

- 建立一個擁有新 session ID 的 session，完整複製原有歷史，原 session 不受影響。
- **目錄查找（v2.1.223 起放寬）：** `claude --resume <session-id>` 現在可以在任何目錄執行——先在當前專案目錄及其 git worktree 找，再找這台機器上其他專案。只有完全找不到時才會出現 `No conversation found with session ID`。v2.1.223 之前查找只停在當前專案目錄及其 git worktree，所以在另一個目錄（例如另一個 git worktree）執行會找不到。

### 1.2 Session 內：`/branch` vs `/fork`

```mermaid
flowchart LR
    subgraph B["/branch [name]"]
        B0["原 session"] -->|"複製 + 切換過去"| B1["新的 branch<br/>由你操作"]
        B1 -.->|"/resume"| B0
    end
    subgraph F["/fork [prompt]"]
        F0["原 session<br/>你留在這裡"] -->|"複製整段對話"| F1["獨立 background session<br/>agent view 裡自己一列"]
        F1 -.->|"attach 過去才看得到"| F0
    end
```

---

## 2. `/branch` vs `/fork` 完整比較

| 項目 | `/branch [name]` | `/fork [prompt]` |
|---|---|---|
| 本質 | 對話的一條分支 | 目前對話的獨立 background session 副本，在 agent view 裡自己一列 |
| 是否切換 | 會，你被移到複本中 | 不會，你留在原 session 繼續工作 |
| 參數 | 可選的名稱（省略時以對話第一個 prompt 命名） | 可選的 `[prompt]`；不帶 prompt 時副本在 agent view 等你的第一個指示 |
| Context | 就是你的對話本身 | 繼承 model、permission mode、effort level、完整歷史，以及你加過的目錄與 "don't ask again" 授權 |
| 回傳內容 | 無（操作者就是你） | **無。** 兩邊獨立，副本做什麼都不會自己回到原對話；要看只能 `claude attach <id>` 或點 agent view 的 row 切換過去。要「結果回到這裡」請用 `/subtask` |
| 對主線 context 的影響 | 無，兩者獨立 | 無，副本的 tool calls 不會進到原對話 |
| 執行位置 | 當前 session | 新的 background session，列在 agent view / `claude agents` |
| 原對話 | 保留，用 `/resume` 切回 | 不受影響，兩個對話彼此獨立 |
| 互動 | 直接對話 | 在 agent view 選它的 row 按 `Space` 開 peek panel 送 prompt，或 `claude attach <id>`。停止用 `Ctrl+X`（兩秒內再按一次 = 刪除）；官方快捷鍵表沒有 plain `x` |
| 並行 | 一次只身處一條分支 | 可同時開多個 fork |
| 巢狀 | 不適用 | 可以再 `/fork`（2.1.246 修過「從已 fork / 已背景化的 session 再 fork」）。深度上限屬於 fork subagent，不是這個指令 |
| 成本 | 一般 session 成本 | prefix 相同，首個 request 可重用 parent 的 cache |

### 2.1 `/fork` vs 一般 subagent

| | 一般 subagent | `/fork` |
|---|---|---|
| 起點 | 由零開始 | 繼承全部 context |
| 看得到歷史或已讀檔案？ | 看不到，只依靠 Claude 寫的摘要 | 看得到 |
| 需要重新解釋？ | 常常需要 | 不需要 |

> [!note] `/subtask` 也繼承完整 context
> 一般 subagent 從零開始；但 `/subtask` 不是一般 subagent——它把「你目前的完整 context」交出去，結果才回到這個對話。
> 所以「要繼承脈絡」有兩個選項，差別在**結果要不要回來**：要回來用 `/subtask`，不要回來（自己另開一條線）用 `/fork`。

---

## 3. 原 session 會記錄 fork 的哪些內容？

```mermaid
sequenceDiagram
    participant M as 原 session
    participant F as 副本（背景 session）
    M->>M: /fork write unit tests  ← 記錄在原 session
    M->>F: 複製整段對話，副本自己跑
    Note over F: tool calls、讀過的檔案、中間步驟、<br/>你後來對它下的指示<br/>全部只在副本自己的 transcript
    M->>M: 你留在原 session 繼續工作
    Note over M: 沒有任何結果回來
```

| 內容 | 在原 session？ |
|---|---|
| `/fork <prompt>` 指令與那一行確認訊息 | 會 |
| 副本的 tool calls 與中間步驟 | 不會，只在副本自己的 transcript |
| 副本的最終結果 | **不會**——要自己 `claude attach <id>` 或點 agent view 的 row 才看得到 |
| 你在副本中直接發的訊息 | 不會 |

> [!warning] 原 session 看不到副本的結果，也看不到過程
> 這跟 `/subtask` 剛好相反——`/subtask` 的結果會回到你的對話，`/fork` 不會。
> 需要副本的產出（例如它改了哪些檔案）時，只能 attach 過去問，或在 fork 的 prompt 裏就要求它把結論寫到某個固定路徑。

---

## 4. 版本要求

| 版本 | `/fork` 行為 |
|---|---|
| < v2.1.77 | `/fork` 是對話分支指令的**本名**（`/branch` 還不存在） |
| v2.1.77 | 更名為 `/branch`，`/fork` 保留為 alias |
| v2.1.117 | forked subagent 可在 external build 以 `CLAUDE_CODE_FORK_SUBAGENT=1` 開啟 |
| v2.1.121 | 同一個 env var 在 SDK 與 `claude -p` 也生效 |
| v2.1.161–v2.1.211 | `/fork` 啟動 forked subagent；agent view 關閉時也走這條 |
| **v2.1.212+** | `/fork` 改為複製到新的 background session；原本的 forked subagent 獨立成 `/subtask` |
| v2.1.221+ | fork 出來的 session 在改 code 前建立自己的 worktree（除非是 edits in place） |
| v2.1.232 | `subagent_type: "fork"` 的 fork subagent 預設開啟（繼承完整對話與 prompt cache） |

- `CLAUDE_CODE_FORK_SUBAGENT`：`=1` 開啟、`=0` 關閉 fork mode。注意它指的是 `subagent_type: "fork"` 那個 subagent，跟 `/fork` 這個 slash command 是兩件事；`-p` 與 Agent SDK 預設關閉，要靠它打開。
- 用 `claude --version` 確認版本。

---

## 5. Good Practice

### 5.1 為 fork 或 branch 命名

- 副本**不沿用** parent 的 title：v2.1.212 起，原 session 沒有 title 時會用你的 prompt 命名；v2.1.268 修好了 `/resume` 把 fork 列在 parent 名稱下的問題，現在顯示它自己的 `⑂` fork 名。
- 同名碰撞有兩套機制，別混為一談：
  - **互動 session 的名稱**（啟動、resume、或 `/rename` 時撞到這台機器上另一個 live session 已經在用的名字）：v2.1.232 起，Claude Code 把名字留給原本那個 session，把你這個改成加**兩字後綴**的變體，例如 `auth-refactor-graceful-unicorn`，並告訴你；想自己取就再跑一次 `/rename`。v2.1.232 之前兩個 session 會共用同一個名字。
    - 官方列的三種**不**檢查的情況：AI 產生的標題、預設顯示名稱、背景或 `-p` session 啟動時給的 `--name`。
  - **agent view 裡的 background session row**：新 row 撞到已存在的對話名稱時會被**編號**，例如 `my-session (2)`，原有 row 的名稱不動；要改名就在 agent view 選中該 row 按 `Ctrl+R`。
- 命名格式建議用「原任務 + 分支方向」，例如 `asistai-retriever` 對 `asistai-retriever-hybrid-search`。

```
/rename payment-refactor-strategy      # inside a forked session
/branch payment-refactor-strategy      # name at creation
```

### 5.2 `/rewind` 不是 fork

- `/rewind` 雖然提示「The conversation will be forked」，但 bug report（#55347）指出它會**直接修改原 session**，原 session 會從 `/resume` 消失。該 issue 已以 **closed as not planned** 結案；現行 checkpointing 文件也只把 `/rewind` 描述成 restore / truncate，不再承諾 fork。
- 想保留原對話，應用 `/branch` 或 `--fork-session`。

### 5.3 何時用哪個

| 情境 | 選擇 |
|---|---|
| 自己換方向試，保留原對話 | `/branch` |
| 實作中途，讓分身寫 test 或查 build，結果要回到這裡 | `/subtask` |
| 同一起點同時試兩種方案，各自獨立跑下去 | `/fork` × 2 |
| 在 terminal 建立獨立新 session | `--fork-session` |
| 耗時、log 多、無需盯著的工作 | `/subtask` 或 `/fork`（差別只在結果要不要回來） |
| 需要邊做邊審閱或指示的工作 | 主線 |

---

## 6. 其他

- `anthropics/claude-code` 這個 GitHub repo 主要用於 issue 追蹤和 plugin，沒有公開完整原始碼，fork repo 無法得到 Claude Code 本身。

## References

- 官方：Claude Code docs → Agent view → *Fork the current conversation*；Sessions → *Branch a session*；Commands
- `anthropics/claude-code` CHANGELOG（v2.1.77 / 2.1.117 / 2.1.121 / 2.1.212 / 2.1.221 / 2.1.232 / 2.1.246 / 2.1.257 / 2.1.268）
- wmedia.es Tip #109：`/fork` vs `/branch`
- GitHub issues：#55347（`/rewind`，closed as not planned）、#58591（cwd 限制，closed as not planned）、#73354（fork 同名）
