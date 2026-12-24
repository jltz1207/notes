---
title: Claude Code — Branch、Fork 與 Subtask
aliases: [claude-code-fork-vs-branch, fork vs branch]
tags: [claude-code, session, fork, branch, dev-tools]
created: 2026-09-22
related:
  - "[[01-fork-in-practice]]"
  - "[[02-isolation-guards]]"
  - "[[02-operation]]"
---

# Claude Code — Branch、Fork 與 Subtask

> [!summary] TL;DR
> - `/branch`：複製對話並**切換過去**，由你親自操作，類似對對話執行 `git checkout -b`。
> - `/fork [prompt]`：**你不移動**。它把整段對話複製成一個獨立的 background session（agent view 裡自己一列），你留在原 session 繼續工作。**副本的結果不會自動回到這裡**——要看就到 agent view 對那一列按 `Space`（peek panel）或 attach；要結果自動回來，用 `/subtask`。
> - `/subtask [task]`：啟動 **forked subagent**，繼承完整對話、在背景跑，**只有最終結果**以訊息形式回到你的對話；過程的 tool calls 不進來。
> - `claude --continue --fork-session`：從 terminal 建立一個獨立的新 session。

> [!info] 查證
> - 查證日期：2026-09-29；Claude Code 2.1.284。
> - 已對照官方 Agent view 文件：`/fork` 行為與版本分界、快捷鍵、peek panel 內容、row 命名、`worktree.bgIsolation`。
> - 已對照官方 Subagents 文件：`/subtask`（forked subagent）的 context、結果去向、panel 按鍵、permission、巢狀限制、`CLAUDE_CODE_FORK_SUBAGENT`。
> - <u>Section 4</u> 的 CHANGELOG 版本號沿用原筆記，這次**未逐一重新核對**。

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
> - Worktree 隔離：副本改檔前會先搬進自己的 git worktree，除非隔離被關掉或屬於官方列的例外（見 [02-isolation-guards.md](02-isolation-guards.md)）。
>
> 舊行為現在由 `/subtask` 負責——但 **agent view 關閉時 `/subtask` 不能用**，`/fork` 也維持 forked subagent 的行為。網路上有些 guide 把 `/fork` 講成「複製到新 session，再用 `/resume` 切回主 session」——這不是官方文件現在的描述，也無法確認那是哪一版的行為，建議別照它操作。

---
## 1. 四種「複製」方式總覽

```mermaid
flowchart TD
    Q{"想做什麼？"}
    Q -->|"在 session 外<br/>建立獨立新 session"| CLI["claude --continue --fork-session<br/>claude --resume [id] --fork-session"]
    Q -->|"在 session 內<br/>自己換方向試"| BR["/branch [name]"]
    Q -->|"在 session 內<br/>把對話複製出去另開一條線"| FK["/fork [prompt]"]
    Q -->|"在 session 內<br/>交辦支線任務，結果要回來"| ST["/subtask [task]"]
```

- 先看你在 session 裡面還是外面：外面用 CLI 的 `--fork-session`。
- 在 session 裡再看結果要不要回來：要回來用 `/subtask`，不用回來用 `/fork`，自己想切過去試用 `/branch`。

---
### 1.1 CLI：`--fork-session`

```bash
claude --resume --fork-session      # 從清單挑一個舊 session fork
claude --continue --fork-session    # fork 最近一次的 session
claude --resume <session-id> --fork-session
```

>新 session 會`帶著舊對話的全部歷史`，但之後的對話寫入新的 session，`原本的 session 不受影響`。適合想在同一個基礎上嘗試不同方向時使用。

---
### 1.2 Session 內：`/branch` vs `/fork` vs `/subtask`

```mermaid
flowchart LR
    subgraph B["/branch [name]"]
        B0["原 session"] -->|"複製 + 切換過去"| B1["新的 branch<br/>由你操作"]
        B1 -.->|"/resume"| B0
    end
    subgraph F["/fork [prompt]"]
        F0["原 session<br/>你留在這裡"] -->|"複製整段對話"| F1["獨立 background session<br/>agent view 裡自己一列"]
        F1 -.->|"peek panel / attach<br/>才看得到"| F0
    end
    subgraph S["/subtask [task]"]
        S0["原 session<br/>你留在這裡"] -->|"繼承完整 context"| S1["forked subagent<br/>prompt 下方 panel 一列"]
        S1 -->|"只有最終結果<br/>以訊息回來"| S0
    end
```

- 看「你人在哪裡」：`/branch` 會把你切換過去，`/fork` 和 `/subtask` 你都留在原 session。
- 看「結果會不會回來」：只有 `/subtask` 會把最終結果送回原 session。

---
## 2. `/branch` vs `/fork` vs `/subtask` 完整比較

| 項目 | `/branch [name]` | `/fork [prompt]` | `/subtask [task]` |
|---|---|---|---|
| 本質 | 對話的一條分支 | 目前對話的獨立 background session 副本，在 agent view 裡自己一列 | forked subagent：繼承完整對話的 subagent，替你跑一個支線任務 |
| 是否切換 | 會，你被移到複本中 | 不會，你留在原 session 繼續工作 | 不會，預設在背景跑，你繼續在主線工作 |
| 參數 | 可選的名稱（省略時以對話第一個 prompt 命名） | 可選的 `[prompt]`；不帶 prompt 時副本在 agent view 等你的第一個指示 | 要交辦的任務；以任務開頭幾個字命名 |
| Context | 就是你的對話本身 | 繼承 model、permission mode、effort level、完整歷史，以及你加過的目錄與 "don't ask again" 授權 | 繼承完整歷史、相同的 system prompt、tools、model 與 permissions |
| 回傳內容 | 無（操作者就是你） | **不會自動回傳。** 兩邊獨立；要看結果就到 agent view 按 `Space` 開 peek panel（已完成的 session 會顯示結果），或 attach 過去 | **最終結果**以一則訊息回到你的對話 |
| 對主線 context 的影響 | 無，兩者獨立 | 無，副本的 tool calls 不會進到原對話 | 只多一則結果訊息；它的 tool calls 不進主線 |
| 執行位置 | 當前 session | 新的 background session，列在 agent view / `claude agents` | 主 session 底下的 subagent，列在 prompt 輸入框下方的 panel |
| 原對話 | 保留，用 `/resume` 切回 | 不受影響，兩個對話彼此獨立 | 就是 parent，結果回到這裡 |
| 互動 | 直接對話 | 在 agent view 選它的 row 按 `Space` 開 peek panel 送 prompt，或 `Enter`／`→` attach。停止用 `Ctrl+X`（兩秒內再按一次 = 刪除） | 在 panel 用 `↑`／`↓` 選列，`Enter` 打開它的 transcript 追加訊息，`x` 停止或移除該列，`Esc` 回到輸入框 |
| 生命週期 | 一直保留在 `/resume` 列表 | 保留在 agent view，可用 `Ctrl+X` 停止／刪除（完成後保留多久**未查證**；`claude agents --json --all` 才會列出已完成的 background session） | 成功完成後該列自動移除；失敗或被停止的列保留 30 秒 |
| Permission prompt | 在當前 session | 在該 background session（peek panel 會顯示它在等你） | 在你的 terminal 跳出，不經主 session |
| 並行 | 一次只身處一條分支 | 可同時開多個 fork | 可同時開多個（**推論**：官方描述 panel 有多列，未明寫上限） |
| 巢狀 | 不適用 | 可以再 `/fork`（2.1.246 修過「從已 fork / 已背景化的 session 再 fork」） | **不能**再開 fork；到達 `maxTurns` 或 subagent spawn depth 上限時，`Agent` tool call 會失敗 |
| 隔離 | 無 | 改檔前搬進自己的 git worktree（見 [02-isolation-guards.md](02-isolation-guards.md)） | 由 Claude 經 Agent tool 開時，可帶 `isolation: "worktree"`；用 `/subtask` 手動開時是否隔離**未查證** |
| 成本 | 一般 session 成本 | prefix 相同，首個 request 可重用 parent 的 cache（**未查證**：Agent view 文件沒寫） | 與主 session 共用 prompt cache，首個 request 重用 parent 的 cache，比開全新 subagent 便宜 |
| 版本／可用性 | — | v2.1.212+ 才是 background session | v2.1.212+；agent view 關閉時不能用（改由 `/fork` 開 forked subagent） |

`/fork` 的操作細節（peek panel、各按鍵）見 [fork/02-operation.md](fork/02-operation.md)。

> [!warning] 兩套 panel、兩套按鍵
> `/fork` 在 **agent view** 用 `Ctrl+X` 停止（兩秒內再按一次刪除）；`/subtask` 在 **prompt 下方的 panel** 用 plain `x` 停止或移除。別混用。

---
### 2.1 `/subtask` vs `/fork` vs 一般 subagent

| | 一般 subagent | `/subtask`（forked subagent） | `/fork` |
|---|---|---|---|
| 起點 | 只有 delegation message、CLAUDE.md 階層等基本啟動 context | 繼承全部 context | 繼承全部 context |
| 看得到歷史或已讀檔案？ | 看不到，只依靠 Claude 寫的 prompt | 看得到 | 看得到 |
| 需要重新解釋？ | 常常需要 | 不需要 | 不需要 |
| 結果 | 回到主線 | 回到主線 | 不自動回來 |
| Prompt cache | 不共用 | 與主 session 共用 | 見上表 |

所以「要繼承脈絡」有兩個選項，差別在**結果要不要自動回來**：要回來用 `/subtask`，不要回來（自己另開一條線、之後可能長期接手）用 `/fork`。

---
### 2.2 `/subtask` 的其他細節

- 打開 fork 的 transcript 時，追加的訊息和 skill 會送到那個 fork，但 built-in 指令仍在主對話執行。
- `CLAUDE_CODE_FORK_SUBAGENT` 控制 fork mode：互動 session 從 v2.1.232 起預設開啟；`-p` 與 Agent SDK 預設關閉。
- fork mode 開啟時，Claude 也能自己經 Agent tool 以 `subagent_type: "fork"` 開 forked subagent；所有 subagent（fork 與非 fork）都改在背景跑，Agent tool 的 `run_in_background` 參數會被拿掉。
- 想保留 fork mode 但禁止 Claude 自己開 fork：

```json
{
  "permissions": {
    "deny": ["Agent(fork)"]
  }
}
```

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
    Note over M: 沒有任何結果自動回來
```

- 原 session 只記錄 `/fork` 這個指令，副本後來做的事都只在副本自己的 transcript。
- 想知道結果要自己去看，沒有任何訊息會自動回來。

| 內容 | 在原 session？ |
|---|---|
| `/fork <prompt>` 指令與那一行確認訊息 | 會 |
| 副本的 tool calls 與中間步驟 | 不會，只在副本自己的 transcript |
| 副本的最終結果 | **不會**——到 agent view 對那一列按 `Space`（peek panel 顯示已完成 session 的結果），或 attach 過去 |
| 你在副本中直接發的訊息 | 不會 |

> [!warning] 原 session 看不到副本的結果，也看不到過程
> 這跟 `/subtask` 剛好相反——`/subtask` 的結果會回到你的對話，`/fork` 不會。
> 需要副本的產出時：peek panel 看結果摘要，attach 過去追問細節，或在 fork 的 prompt 裡就要求它把結論寫到某個固定路徑。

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
  - **agent view 裡的 background session row**：把 session 背景化時，若已有 row 用了這個對話名稱，新 row 會被**編號**，例如 `my-session (2)`，原有 row 的名稱不動；要改名就在 agent view 選中該 row 按 `Ctrl+R`。
- 命名格式建議用「原任務 + 分支方向」，例如 `asistai-retriever` 對 `asistai-retriever-hybrid-search`。

```text
/rename payment-refactor-strategy      # inside a forked session
/branch payment-refactor-strategy      # name at creation
```

---
### 5.2 `/rewind` 不是 fork

- `/rewind` 雖然提示「The conversation will be forked」，但 bug report（#55347）指出它會**直接修改原 session**，原 session 會從 `/resume` 消失。該 issue 已以 **closed as not planned** 結案；現行 checkpointing 文件也只把 `/rewind` 描述成 restore / truncate，不再承諾 fork。
- 想保留原對話，應用 `/branch` 或 `--fork-session`。

---
### 5.3 何時用哪個

| 情境 | 選擇 |
|---|---|
| 自己換方向試，保留原對話 | `/branch` |
| 實作中途，讓分身寫 test 或查 build，結果要回到這裡 | `/subtask` |
| 同一起點同時試兩種方案，各自獨立跑下去 | `/fork` × 2 |
| 在 terminal 建立獨立新 session | `--fork-session` |
| 耗時、log 多、無需盯著的工作 | `/subtask` 或 `/fork`（差別只在結果要不要自動回來） |
| 需要邊做邊審閱或指示的工作 | 主線 |

---
## 6. 其他

- `anthropics/claude-code` 這個 GitHub repo 主要用於 issue 追蹤和 plugin，沒有公開完整原始碼，fork repo 無法得到 Claude Code 本身。

---
## References

- 官方：Claude Code docs → [Agent view](https://code.claude.com/docs/en/agent-view)（*Fork the current conversation*、快捷鍵、peek panel、worktree isolation）；[Subagents](https://code.claude.com/docs/en/sub-agents)（`/subtask`、forked subagent、`CLAUDE_CODE_FORK_SUBAGENT`）；Sessions → *Branch a session*；Commands
- `anthropics/claude-code` CHANGELOG（v2.1.77 / 2.1.117 / 2.1.121 / 2.1.212 / 2.1.221 / 2.1.223 / 2.1.232 / 2.1.246 / 2.1.257 / 2.1.268）
- wmedia.es Tip #109：`/fork` vs `/branch`
- GitHub issues：#55347（`/rewind`，closed as not planned）、#58591（cwd 限制，closed as not planned；與 v2.1.223 放寬查找範圍的關係**未查證**）、#73354（fork 同名）
