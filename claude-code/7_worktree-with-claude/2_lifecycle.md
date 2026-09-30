---
title: Claude Code — Worktree Session 的生命週期
aliases: [worktree cleanup, worktree resume, worktree lifecycle]
tags: [claude-code, git-worktree, session]
created: 2026-09-29
related:
  - "[[1_concept]]"
  - "[[3_practical-usage]]"
  - "[[4_pitfalls]]"
---
# Claude Code — Worktree Session 的生命週期

> [!summary] TL;DR
> - **核心原則**：Claude Code 只在「確定刪了不會遺失工作」時才自動動手。不確定就詢問；沒辦法詢問就全部保留。
> - **互動式離開**：worktree 乾淨、session 又沒命名 → 自動刪除 worktree 和 branch。其他情況一律先問你 keep 或 remove。
> - **`-p` 跑完不清理**：worktree、branch、lock 全部留著。手動清理順序：`git worktree unlock` → `git worktree remove` → `git branch -d`（未 merge 用 `-D`）。
> - **回到 worktree**：從 main checkout 執行 `--resume <id>`。`--fork-session` 不會回去；`--continue` 只找啟動目錄下最近的 session。worktree 已被刪除時，session 會在 main 繼續且**不再隔離**。
> - **重用同一個 name**：乾淨、沒有自己 commit 的 worktree 會 reset 到最新的 default branch；有任何工作就停在舊的 tip。
> - **Periodic sweep** 只清 subagent 和 background session 的 worktree，不動你正在用的 `-w` session，也不動你手動建立的 worktree。

> [!info] 查證
> - 查證日期：2026-09-29；Claude Code 2.1.284、git 2.53.0、WSL2 Linux。
> - 來源：官方文件 <https://code.claude.com/docs/en/worktrees>。
> - 標「實測」的部分都用 `claude -p` 在拋棄式 repo 跑過。`<lab>` 代表 demo repo 的上層目錄，`<main>` = `<lab>/demo`。
> - 互動式離開時的 prompt（§3）在 background session 裡無法操作，**引自官方文件，未實測**。

---
## 1. 全貌：一個 worktree 從出生到消失

### 1.1 為什麼要知道生命週期

`claude -w demo` 會一次產生三樣東西：

- 目錄 `.claude/worktrees/demo/`：一份完整的 checkout，會佔用磁碟空間
- branch `worktree-demo`
- 一把 `git worktree lock`：防止執行期間被並行的清理程序刪除

這三樣東西**不一定會自動消失**。不清楚什麼時候會留下東西，就會越積越多。

**實測**：本篇實驗做完後，demo repo 留下了 8 條 `worktree-demo-*` branch，全部都要手動刪除。

### 1.2 狀態圖

```mermaid
stateDiagram-v2
    [*] --> Working: "claude -w name"
    Working --> ExitCheck: "離開互動式 session"
    Working --> Orphan: "-p 跑完"
    ExitCheck --> Removed: "乾淨且未命名 → 自動刪"
    ExitCheck --> Kept: "選 keep"
    ExitCheck --> Removed: "選 remove"
    Kept --> Working: "--resume / claude -w name"
    Orphan --> Working: "--resume / claude -w name"
    Orphan --> Removed: "unlock → remove → branch -d"
    Removed --> [*]
```

- **Kept**：你選擇保留，目錄和 branch 都在。
- **Orphan**：`-p` 跑完後沒有人可以詢問，所以什麼都沒刪，lock 也還在。
- 兩者都能用 resume 或重用 name 回去（§5、§6）。

### 1.3 核心原則：刪了會不會遺失工作？

本篇所有規則都是同一個原則在不同時機的表現：

```mermaid
flowchart TD
    P["原則：刪了會不會遺失工作？"]
    P --> A["離開時（§3）<br/>確定不會 → 刪<br/>不確定 → 問"]
    P --> B["重用 name 時（§6）<br/>確定不會 → reset<br/>不確定 → 不動"]
    P --> C["Sweep（§7）<br/>確定不會 → 刪<br/>不確定 → 留"]
    P --> D["-p 結束（§4）<br/>沒辦法問 → 全部留"]
```

---
## 2. Session 結束的兩條路

```mermaid
flowchart LR
    W["session 結束"] --> I["互動式<br/>claude -w name"]
    W --> P["非互動式<br/>claude -p -w name"]
    I --> I2["有人可以問<br/>→ 依狀態判斷（§3）"]
    P --> P2["沒人可以問<br/>→ 什麼都不刪（§4）"]
```

關鍵差別在於**能不能問你**。能問就依情況決定；不能問就完全不動，避免誤刪。

---
## 3. 互動式離開時的判斷

### 3.1 Claude 檢查什麼

離開時，Claude 會尋找 worktree 裡「刪掉就會遺失」的東西：

- changed 檔、untracked 檔
- checkout 了的 submodule 裡未 commit 的改動
- 新的 commit（base 之後自己做的 commit）

### 3.2 依序問三個問題

```mermaid
flowchart TD
    X["離開 session"] --> V{"Q1：查得清楚 worktree 狀態嗎？"}
    V -->|"不能<br/>（算不出改動 / 看不到 submodule）"| P3["詢問<br/>並說明哪一項查不到"]
    V -->|"能"| D{"Q2：有改動或新 commit？"}
    D -->|"有"| P1["詢問 keep / remove"]
    D -->|"沒有"| N{"Q3：Session 有命名嗎？"}
    N -->|"沒有"| R["自動刪 worktree + branch"]
    N -->|"有"| P2["詢問<br/>（讓你保留日後使用）"]
    P1 -->|"keep"| K["保留目錄與 branch<br/>印出 claude --worktree name --resume"]
    P1 -->|"remove"| R2["刪目錄 + branch<br/>⚠️ 裡面的工作一起刪"]
```

- **Q1**：查不清楚就不能假設安全，所以詢問你。
- **Q2**：有東西就可能遺失，所以詢問你。
- **Q3**：「沒有改動、也沒命名」是最無害的情況，所以自動刪除。有命名代表你可能想之後回來，所以詢問你。

### 3.3 keep 與 remove
> `keep 不代表 commit`。它只是不刪除，worktree 裡的東西都維持離開前的狀態
>
>- 做的事只有保留目錄和 branch。commit、merge 或 push 都不會發生，這些要你自己處理。

| 選擇 | 目錄 | branch | 裡面的工作 | 之後怎麼回去 |
|---|---|---|---|---|
| keep | 保留 | 保留 | 保留 | 照離開時印出的 `claude --worktree <name> --resume` |
| remove | 刪除 | 刪除 | **一起刪，無法復原** | 回不去 |

> [!warning] 選 remove 前先確認工作已經帶走
> remove 會連 branch 一起刪。如果 commit 只在 `worktree-<name>` 上，沒 merge 也沒 push，刪了就沒了。**推論**：被刪的 commit 可能還能從 `git reflog` 撈回，未實測。

### 3.4 細節

- 「有命名」指的是用 [session naming](https://code.claude.com/docs/en/sessions#name-your-sessions) 命名過的 session（例如 `/rename`），**不是** `-w` 後面的 worktree name。這是依官方文件措辭的**推論**，未實測。
- Windows 上刪 worktree 時，如果裡面有 NTFS junction 或 directory symlink，只會刪 link，不會刪 link 指向的目錄（v2.1.205 以前會連目標一起刪）。

---
## 4. `-p`（非互動）留下的「孤兒」

### 4.1 為什麼不清理

§3 的清理要靠「離開時問你」，但 `-p` 沒有互動介面可以問，所以 Claude Code 選擇**什麼都不刪，lock 也不解除**。代價是 script 或 CI 每跑一次 `claude -p -w`，就留下一個 worktree。

### 4.2 實測：留下了什麼

跑完四次 `claude -p -w ...` 之後：

```text
$ git worktree list
<main>                          a9323fd [main]
<main>/.claude/worktrees/demo-a f4e3252 [worktree-demo-a] locked
<main>/.claude/worktrees/demo-b a9323fd [worktree-demo-b] locked
<main>/.claude/worktrees/demo-c a9323fd [worktree-demo-c] locked
<main>/.claude/worktrees/demo-e a9323fd [worktree-demo-e] locked
```

- 每一個都是 `locked`，lock reason 是 `claude session <name> (pid ... start ...)`。
- 此時那些 `claude` 行程早就結束了，lock 仍然留著。

### 4.3 手動清理三步驟

三步各自處理一樣東西，順序不能換：

| 步驟 | 指令 | 處理 | 跳過會怎樣 |
|---|---|---|---|
| 1 | `git worktree unlock <path>` | lock | 第 2 步會失敗 |
| 2 | `git worktree remove <path>`（有改動加 `--force`） | 目錄 | — |
| 3 | `git branch -d worktree-<name>`（未 merge 用 `-D`） | branch | branch 會一直留著，因為 `remove` 只刪目錄 |

**實測**：

```text
$ git worktree remove .claude/worktrees/demo-c
fatal: cannot remove a locked working tree, lock reason: claude session demo-c (pid 37022 start 1914914)
use 'remove -f -f' to override or unlock first

$ git worktree unlock .claude/worktrees/demo-c
$ git worktree remove .claude/worktrees/demo-c     # 成功，沒有輸出

$ git branch --list 'worktree-*'
+ worktree-demo-a
+ worktree-demo-b
  worktree-demo-c        # ← 沒有 +：已經沒有 worktree 在用，但 branch 還在
+ worktree-demo-e

$ git branch -d worktree-demo-c
Deleted branch worktree-demo-c (was a9323fd).
```

- `git branch` 前面的 `+` 代表「這個 branch 正被某個 worktree checkout」。
- `worktree-demo-c` 沒有自己的 commit，所以 `-d` 就能刪。像 `demo-a` 這種有自己 commit、又沒 merge 的 branch，`-d` 會回報 `not fully merged`，要改用 `-D`。
- 錯誤訊息提示的 `remove -f -f` 可以一次跳過 lock 和改動檢查，但會連未 commit 的工作一起刪。先 `unlock` 比較安全。

### 4.4 Lock 什麼時候會自動釋放

- 官方文件：行程已經結束的 session 留下的 lock，會由之後某個 session 的 **stale-lock sweep** 釋放（v2.1.210+）。你自己用 `git worktree lock` 加的 lock，sweep 不會動。
- **實測**：`demo-s` 的 `-p` session 結束後，緊接著在 main 再跑一次 `claude -p`，`demo-s` **仍然是 locked**。所以 sweep 不是「下一個 session 一啟動就跑」。實際多久跑一次未查證。
- 結論：要清理就自己 `unlock`，不要等 sweep。

---
## 5. Resume：回到 worktree 裡的 session

### 5.1 Session 記得自己在哪個 worktree

session 結束時如果還在 worktree 裡（沒有 `ExitWorktree`），Claude Code 會記住這個綁定。之後 resume 時會先檢查 worktree 還在不在、是否仍是一個獨立的 checkout，確認沒問題就**自動切回那個 worktree**。

### 5.2 實測：各種 resume 方式最後落在哪

先用 `claude -p -w demo-r` 開一個 session（`--output-format json` 可以拿到 `session_id`），然後**從 main checkout** 分別執行下列指令，並請 Claude 跑 `pwd`：

| 從 main 執行 | `pwd` 結果 | 原因 |
|---|---|---|
| `claude -p --resume <id>` | `<main>/.claude/worktrees/demo-r` | ✅ 指定 session，它記得自己的 worktree |
| `claude -p --resume <id> --fork-session` | `<main>` | ❌ fork 出來的是新 session，從啟動目錄開始 |
| `claude -p --continue` | `<main>` | ⚠️ 接上的是 main 目錄下**最近一次**的 session（也就是上一行的 fork），不是 demo-r |
| worktree 刪掉後 `claude -p --resume <id>` | `<main>` | ⚠️ 印出下方 Notice，並清除綁定 |

worktree 已被刪時的訊息：

```text
Notice: the worktree <main>/.claude/worktrees/demo-r for this session no longer exists;
continuing in the current directory without worktree isolation. The worktree binding has been cleared.
```

> [!warning] worktree 被刪後 resume，session 就**不再隔離**
> 它會直接在 main checkout 繼續工作，之後每次 Edit/Write 都會改到 main。如果這不是你想要的，先 `claude -w <name>` 重建 worktree，再從那裡開始。

### 5.3 `--resume` 和 `--continue` 的差別

```mermaid
flowchart TD
    R["--resume session-id"] --> R1["指定 session<br/>→ 回到它綁定的 worktree"]
    C["--continue"] --> C1["找「啟動目錄底下」最近的 session"]
    C1 --> C2["在 main 啟動 → 找的是 main 的 session<br/>不一定是你剛才那個 worktree session"]
```

- 要回到某個 worktree session，**用 `--resume` 指定 session 最穩**。`--continue` 只看啟動目錄。
- 離開互動式 session 選 keep 時，Claude 會印出 `claude --worktree <name> --resume`，照著執行即可（引自官方文件，未實測）。

### 5.4 從哪裡啟動 resume

- **建議從 main checkout 啟動。**
- 從 worktree 內部啟動時，只有「Claude 用 git 建在 `.claude/worktrees/` 下的 worktree」會被接受。自己用 `git worktree add` 建的 worktree，從它的子目錄啟動會被拒絕。錯誤訊息和處理方式見 [4_pitfalls.md](4_pitfalls.md) §5。
- `-p` 或 Agent SDK 的 resume 遇到「worktree 不安全、無法驗證」時，會直接中止並把錯誤寫到 stderr，不會像互動式那樣繼續執行。唯一的例外是「worktree 已被刪」，這時只印 Notice 並繼續（上面的實測）。
- Transcript 會跟著 session 的 cwd 記錄在 worktree 底下（v2.1.198+），所以 `/desktop` 和 `--resume` 都找得到（引自官方文件，未實測）。

---
## 6. 重用同一個 name

### 6.1 會開新的還是舊的

同名目錄已經存在時，`claude -w <name>` 會**打開既有的 worktree**，不會新建。接下來的問題是：要不要把它更新到最新的 default branch？判斷原則和 §3 一樣：**確定沒有東西會遺失，才動它。**

### 6.2 判斷流程

```mermaid
flowchart TD
    A["claude -w name<br/>（目錄已存在）"] --> B{"baseRef = fresh<br/>而且 name 不是 PR？"}
    B -->|"否"| OLD["停在舊 tip"]
    B -->|"是"| C{"以下全部成立？<br/>① 沒有改動、沒有 untracked 檔<br/>② 還在 Claude 建的 branch 上<br/>③ 沒有自己的 commit<br/>（或 PR 已 merge 且 remote branch 已刪）"}
    C -->|"全部成立"| RESET["reset 到最新 default branch"]
    C -->|"任一不成立 / 無法驗證"| OLD
```

- ③ 裡的「PR 已 merge」是用 git 狀態判斷的：worktree 推過的 remote branch 已經不存在，而且 worktree 的每個 commit 都已經在 default branch 上。
- 設計用意（**推論**）：乾淨的 worktree 裡沒有東西會遺失，所以可以放心更新；只要有任何工作在裡面，就不動它。

### 6.3 實測

| Worktree | 重用前的狀態 | 重用後 `git log --oneline` 的頂端 |
|---|---|---|
| `demo-a` | 有自己的 commit `f4e3252 add feature` | `f4e3252`：停在舊 tip |
| `demo-c` | 乾淨、沒有 commit；這段期間 `origin/main` 從 `18bf82d` 前進到 `a9323fd` | `a9323fd`：已 reset 到最新 |

- 實務用法：固定用同一個 name（例如 `claude -w scratch`）當「隨手實驗區」。沒留下東西的話，下次打開就自動是最新的 main。

---
## 7. Subagent 與 background session 的 worktree：periodic sweep

### 7.1 誰會被 sweep

Sweep 只清理 Claude 自己可以負責的 worktree：

| 來源 | 結束時 | 之後 |
|---|---|---|
| Subagent（`isolation: worktree`） | 沒改動 → 立刻刪；有改動 → 留著 | ✅ 交給 sweep |
| 被丟到 background 的 `--worktree` session | 留著 | ✅ 交給 sweep |
| 還沒 background 的 `--worktree` session | 照 §3 / §4 | ❌ **sweep 永遠不刪**，不論多舊 |
| 自己用 `git worktree add` 建的 | — | ❌ **sweep 永遠不刪**（沒有 Claude marker） |

### 7.2 Sweep 的刪除條件

```mermaid
flowchart TD
    S["Periodic sweep"] --> A{"超過 cleanupPeriodDays？"}
    A -->|"否"| KEEP["保留"]
    A -->|"是"| B{"還有工作？<br/>changed / untracked 檔<br/>未 push 的 commit<br/>submodule 有改動或無法檢查"}
    B -->|"有"| KEEP
    B -->|"沒有"| C{"讀不到 repo config 的 filter driver<br/>（見 4_pitfalls §4 的四種情況）？"}
    C -->|"是"| KEEP
    C -->|"否"| DEL["刪除"]
```

- [`cleanupPeriodDays`](https://code.claude.com/docs/en/settings-reference#cleanupperioddays) 是 settings 裡的保留天數。
- Agent 執行期間，Claude 會對它的 worktree 加 `git worktree lock`，結束時釋放，避免並行的清理把它刪掉。
- submodule 檢查需要 v2.1.274+；檢查 Claude marker 需要 v2.1.246+（在那之前，sweep 可能刪掉你自己建的 worktree）。
- （本節引自官方文件，未實測。）

### 7.3 「有 commit」在兩個地方的定義不同

| 檢查 | 保留條件 | 來源 |
|---|---|---|
| 互動式離開（§3） | base 之後有**新的 commit** | 官方文件 |
| Periodic sweep（§7） | 有**未 push 的 commit** | 官方文件 |

**推論**（依文件措辭，未實測）：commit 一旦 push，sweep 就會認為沒有東西會遺失，可能刪除這個 worktree 和它的 branch。工作仍保存在 remote，但本地的 worktree 目錄會消失。離開時的檢查則不管有沒有 push，只要有新 commit 就會詢問。

---
## 8. Self-Test

**Q1.** 用 `claude -w demo` 開了一個互動式 session，什麼都沒改就直接離開，也沒有用 `/rename`。會發生什麼事？

<details>
<summary>答案</summary>

worktree 和 `worktree-demo` branch 都會被自動刪除。這是 §3.2 裡唯一不詢問的情況：狀態查得清楚、沒有改動、session 沒有命名。
</details>

**Q2.** CI 裡每次都執行 `claude -p -w ci-run "..."`，跑了一個月。repo 會變成什麼樣子？

<details>
<summary>答案</summary>

`-p` 不清理，所以 `.claude/worktrees/ci-run/`、`worktree-ci-run` branch 和 lock 都會留著。因為每次都用同一個 name，所以不會一直新增，而是重用同一個 worktree（§6；**推論**，未實測「重用一個仍被舊 lock 鎖住的 worktree」是否順利）；如果每次的 name 都不同，就會累積大量 locked worktree。這兩種情況都需要在 CI 結束時加上 §4.3 的清理步驟。
</details>

**Q3.** 執行 `git worktree remove .claude/worktrees/demo` 時出現 `cannot remove a locked working tree`。應該怎麼做？為什麼不直接用 `remove -f -f`？

<details>
<summary>答案</summary>

先 `git worktree unlock .claude/worktrees/demo`，再 `remove`。`remove -f -f` 會同時跳過 lock 和改動檢查，裡面未 commit 的工作會一起被刪除。先 unlock 再 remove，如果有改動，git 仍會拒絕並提醒你。
</details>

**Q4.** `git worktree remove` 成功之後，還需要做什麼？怎麼確認？

<details>
<summary>答案</summary>

`remove` 只刪目錄，branch 還在，要再執行 `git branch -d worktree-<name>`（有未 merge 的 commit 時用 `-D`）。可以用 `git branch --list 'worktree-*'` 確認：前面沒有 `+` 的 branch 表示已經沒有 worktree 在使用，但 branch 本身還存在。
</details>

**Q5.** 在 main checkout 執行 `claude -p --continue`，為什麼沒有回到剛才的 worktree session？

<details>
<summary>答案</summary>

`--continue` 找的是「啟動目錄底下最近的 session」。在 main 啟動，找到的就是 main 的 session，不一定是 worktree session。要回到特定的 worktree session，應該用 `--resume <session-id>`。
</details>

**Q6.** 某個 worktree 被手動刪除後，你又 `--resume` 了綁定它的 session。這時請 Claude 修改檔案，會改到哪裡？

<details>
<summary>答案</summary>

會改到 main checkout。Claude Code 會印出 Notice、清除 worktree 綁定，然後在啟動目錄繼續，而且不再隔離。
</details>

**Q7.** `claude -w scratch` 第二次打開時，一次會 reset 到最新的 main，另一次卻停在舊的 commit。可能的原因有哪些？

<details>
<summary>答案</summary>

停在舊 tip 的情況（§6.2）：worktree 裡有改動或 untracked 檔、有自己的 commit、已經不在 Claude 建立的 branch 上、`worktree.baseRef` 設為 `"head"`，或 Claude Code 無法驗證它的狀態。只有全部條件都成立時才會 reset。
</details>

**Q8.** 你用 `git worktree add ../exp -b exp` 建了一個 worktree，放了半年。Periodic sweep 會刪掉它嗎？

<details>
<summary>答案</summary>

不會。sweep 只刪除有 Claude marker 的 worktree（Claude Code v2.1.246+），手動建立的 worktree 沒有這個 marker。
</details>