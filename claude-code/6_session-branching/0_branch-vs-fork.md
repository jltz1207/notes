---
title: Claude Code — Fork 與 Branch 機制
tags: [claude-code, session, fork, branch, dev-tools]
created: 2026-09-22
related: "[[claude-code-fork-in-practice]]"
---

# Claude Code — Fork 與 Branch 機制

> [!summary] TL;DR
> - `/branch`：複製對話並**切換過去**，由你親自操作，類似對對話執行 `git checkout -b`。
> - `/fork <directive>`：**你不移動**。它在 background 開一個繼承完整 context 的 subagent，完成後只把最終結果交回主線。
> - `claude --continue --fork-session`：從 terminal 建立一個獨立的新 session。

---

## 1. 三種「複製」方式總覽

```mermaid
flowchart TD
    Q{"想做什麼？"}
    Q -->|"在 session 外<br/>建立獨立新 session"| CLI["claude --continue --fork-session<br/>claude --resume [id] --fork-session"]
    Q -->|"在 session 內<br/>自己換方向試"| BR["/branch [name]"]
    Q -->|"在 session 內<br/>派分身做支線，自己繼續主線"| FK["/fork &lt;directive&gt;"]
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
- **目錄限制：** `--resume`、`--continue` 和 `--fork-session` 只查找當前工作目錄對應的 `~/.claude/projects/<encoded-$PWD>/`。在另一個目錄（例如另一個 git worktree）執行會出現 `No conversation found with session ID`。

### 1.2 Session 內：`/branch` vs `/fork`

```mermaid
flowchart LR
    subgraph B["/branch [name]"]
        B0[Original session] -->|copy + switch| B1[New branch<br/>you drive it]
        B1 -.->|/resume| B0
    end
    subgraph F["/fork &lt;directive&gt;"]
        F0[Main session<br/>you stay here] -->|spawn| F1[Background subagent<br/>inherits full context]
        F1 -->|final result only| F0
    end
```

---

## 2. `/branch` vs `/fork` 完整比較

| 項目 | `/branch [name]` | `/fork <directive>` |
|---|---|---|
| 本質 | 對話的一條分支 | 一個 background subagent |
| 是否切換 | 會，你被移到複本中 | 不會，你留在主線 |
| 參數 | 可選的名稱 | 必填的 directive |
| Context | 就是你的對話本身 | 繼承 system prompt、tools、model 及完整歷史 |
| 回傳內容 | 無（操作者就是你） | 只有最終結果，以一則訊息回到主線 |
| 對主線 context 的影響 | 無，兩者獨立 | 它的 tool calls 不會污染主線 |
| 執行位置 | 當前 session | background，顯示在 prompt 下方的 panel |
| 原對話 | 保留，用 `/resume` 切回 | 不受影響 |
| 互動 | 直接對話 | panel 中 `Enter` 打開 transcript 並發訊息，`x` 丟棄或停止 |
| 並行 | 一次只身處一條分支 | 可同時開多個 fork |
| 巢狀 | 不適用 | fork 不能再開 fork，但可開其他類型的 subagent |
| 成本 | 一般 session 成本 | prefix 相同，首個 request 可重用 parent 的 cache，比一般 subagent 便宜 |

### 2.1 `/fork` vs 一般 subagent

| | 一般 subagent | `/fork` |
|---|---|---|
| 起點 | 由零開始 | 繼承全部 context |
| 看得到歷史或已讀檔案？ | 看不到，只依靠 Claude 寫的摘要 | 看得到 |
| 需要重新解釋？ | 常常需要 | 不需要 |

---

## 3. 主線會記錄 fork 的哪些內容？

```mermaid
sequenceDiagram
    participant M as Main session
    participant F as Fork (background)
    M->>M: /fork write unit tests  ← recorded in main
    M->>F: spawn with full context
    Note over F: tool calls, file reads,<br/>intermediate steps<br/>(fork's own transcript)
    M->>M: you keep working
    F-->>M: final result  ← recorded in main
```

| 內容 | 在主線？ |
|---|---|
| `/fork <directive>` 指令 | 會 |
| fork 的 tool calls 與中間步驟 | 不會，只在 fork 的 transcript |
| 最終結果 | 會 |
| 你在 fork 中直接發的訊息 | 不會 `[VERIFY]` |

> [!tip] 主線只看得到結果，看不到過程
> 如果主線之後需要依賴 fork 的產出（例如改了哪些檔案），應在 directive 中要求 fork 在結果裏列明。

---

## 4. 版本要求

| 版本 | `/fork` 行為 |
|---|---|
| < v2.1.117 | 不存在 |
| v2.1.117 至 v2.1.160 | 需設定 `CLAUDE_CODE_FORK_SUBAGENT=1` |
| ≥ v2.1.161 | 預設為 subagent 模式 |
| 舊版行為 | v2.1.161 前，`/fork` 只是 `/branch` 的 alias |

- 環境變數 `CLAUDE_CODE_FORK_SUBAGENT=1` 強制啟用，`=0` 停用，適用於互動模式、SDK 和 `claude -p`。
- 用 `claude --version` 確認版本。

---

## 5. Good Practice

### 5.1 為 fork 或 branch 命名

- fork 會沿用 parent 的 title。已知有 bug：parent 與 fork 同名時，`claude agents` 的互動介面只顯示一行，fork 無法從 picker 進入。
- 命名格式建議用「原任務 + 分支方向」，例如 `asistai-retriever` 對 `asistai-retriever-hybrid-search`。

```
/rename payment-refactor-strategy      # inside a forked session
/branch payment-refactor-strategy      # name at creation
```

### 5.2 `/rewind` 不是 fork

- `/rewind` 雖然提示「The conversation will be forked」，但已有 bug report 指出它會**直接修改原 session**，原 session 會從 `/resume` 消失。
- 想保留原對話，應用 `/branch` 或 `--fork-session`。

### 5.3 何時用哪個

| 情境 | 選擇 |
|---|---|
| 自己換方向試，保留原對話 | `/branch` |
| 實作中途，讓分身寫 test 或查 build，自己繼續主線 | `/fork` |
| 同一起點同時試兩種方案 | `/fork` × 2 |
| 在 terminal 建立獨立新 session | `--fork-session` |
| 耗時、log 多、無需盯著的工作 | `/fork` |
| 需要邊做邊審閱或指示的工作 | 主線 |

---

## 6. 其他

- `anthropics/claude-code` 這個 GitHub repo 主要用於 issue 追蹤和 plugin，沒有公開完整原始碼，fork repo 無法得到 Claude Code 本身。

## References

- 官方：Claude Code docs → Sub-agents → *Fork the current conversation*；Commands
- wmedia.es Tip #109：`/fork` vs `/branch`
- GitHub issues：#55347（`/rewind`）、#58591（cwd 限制）、#73354（fork 同名）