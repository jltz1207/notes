---
title: Claude Code — `claude --worktree` 概念
aliases: [claude -w, claude --worktree, worktree session]
tags: [claude-code, git-worktree, parallel-sessions]
created: 2026-09-29
related:
  - "[[02-lifecycle]]"
  - "[[03-practical-usage]]"
  - "[[04-pitfalls]]"
  - "[[02-isolation-guards]]"
---

# Claude Code — `claude --worktree` 概念

> [!summary] TL;DR
> - `claude -w <name>` 會建立 `.claude/worktrees/<name>/` 和新 branch `worktree-<name>`，然後把 session 開在裡面。之後這個 session 的改動不會碰到 main checkout。
> - 預設從 **remote 的 default branch** 開 branch（`worktree.baseRef: "fresh"`），所以**不會帶到本地未 push 的 commit**。要從目前 `HEAD` 開，就設成 `"head"`。
> - 隔離是**強制執行**的：Claude 用 Edit/Write 改 main checkout 的檔案、對 main 做 git 操作（`git -C`、`cd main && git` 等），都會被擋。讀取和非 git 的指令（`ls`、`cat`）不會被擋。
> - 會共用的：`.git`、permission approvals、untracked 的 skills/agents/commands。**不會**共用的：gitignored 檔（`.env`，可用 `.worktreeinclude` 複製）、未 commit 的 `CLAUDE.md`。

> [!info] 查證
> - 查證日期：2026-09-29；Claude Code 2.1.284、git 2.53.0、WSL2 Linux。
> - 來源：官方文件 <https://code.claude.com/docs/en/worktrees>、`claude --help`。
> - 標了「實測」的部分都用 `claude -p --worktree` 在拋棄式 repo 跑過。輸出裡的 `<lab>` 代表 demo repo 的絕對路徑。
> - git worktree 本身的概念這裡不重講，請見 [git worktree 概念](../../git/advanced-concept/worktree/01-concept.md)。

---
## 1a. 一條指令做了什麼

```bash
claude --worktree feature-auth   # 等同 claude -w feature-auth
claude -w feature-auth 
claude -w                        # 省略 name → 自動產生，例如 bright-running-fox
```

```mermaid
flowchart LR
    A["claude -w feature-auth"] --> B["建立目錄<br/>.claude/worktrees/feature-auth/"]
    B --> C["建立 branch<br/>worktree-feature-auth"]
    C --> D["依 .worktreeinclude<br/>複製 gitignored 檔"]
    D --> E["Session cwd = worktree<br/>開始強制隔離"]
```

- 一個指令包了三件事：建目錄、建 branch、複製 `.worktreeinclude` 列出的檔案。
- Session 啟動時 cwd 已經在 worktree 裡，之後才開始強制隔離。

---
### 這一行等於幫你做了這些事：

```bash
git worktree add .claude/worktrees/feature-auth -b worktree-feature-auth origin/main
cd .claude/worktrees/feature-auth
claude
```

---
## 1b. `claude -p --worktree demo-a`: 在隔離的 worktree 裡一次性執行
- `-p（--print）`：非互動模式。Claude 接收一個 prompt，執行完後把結果印到 stdout 就結束，不會進入對話介面。常用在 script、CI 或 pipe 裡
- `--worktree demo-a`：先建立（或重新開啟）.claude/worktrees/demo-a/ 這個 worktree，並在其中建立 branch worktree-demo-a，然後讓 Claude 在裡面執行

> 在一個隔離的 worktree 裡，讓 Claude 一次性執行完一個任務後直接結束
```text
claude -p --worktree demo-a "run pwd and git branch --show-current, report the results"

pwd: <lab>/demo/.claude/worktrees/demo-a
git branch --show-current: worktree-demo-a
```

---
### 查看 worktree status
```bash
$ git worktree list # 查看 worktree status
<lab>/demo                          a9323fd [main]
<lab>/demo/.claude/worktrees/demo-a f4e3252 [worktree-demo-a] locked
```

- `locked` 的原因是 `claude session demo-a (pid 36098 ...)`：Claude Code 建 worktree 時會加上 `git worktree lock`，防止被並行的清理程序刪掉（詳見 [02-lifecycle.md](02-lifecycle.md)）。
    - 被 lock 的 worktree 不會被 `git worktree prune` 或 Claude 的定期 sweep 刪掉，`git worktree remove` 也會拒絕執行（要先 `unlock`）。reason 欄位寫著是哪個 session 和 pid 鎖的
- **實測**：Claude 會在 `.git/worktrees/<name>/` 多寫一個 `CLAUDE_BASE` 檔，內容是建立時的 base commit SHA。官方文件說 Claude 會在自己建的 worktree 的 git metadata 裡「寫一個 marker」，sweep 靠它辨認哪些是 Claude 建的。**推論**：`CLAUDE_BASE` 就是這個 marker，未查證。

---
## 1c. Session 自動綁定 worktree 的目錄
 ```mermaid
flowchart LR
    A["claude -w review-claude-code"] --> B["工作目錄 = .claude/worktrees/review-claude-code"]
    B --> C["session 紀錄存在該目錄對應的資料夾"]
```
> 綁定是在 session 啟動時就建立的，不需要做任何設定。Session 的工作目錄一開始就在 worktree 裡，Claude Code 會記住這個 session 屬於哪個 worktree。

---
### 綁定的效果

1. **隔離立即生效**：四道 check（檔案編輯、cwd、git redirect、command shape）從第一個 tool call 就開始套用，subagent 也一樣受限。
2. **Resume 會自動回到 worktree**：你筆記裡的實測就是證據，從 main 執行 `claude -p --resume <id>` 後，`pwd` 落在 `.claude/worktrees/demo-r`。
3. **Transcript 記錄在 worktree 底下**：`/desktop` 和 `--resume` 都能找到（v2.1.198+）。

---
### 綁定什麼時候會解除

| 情況 | 綁定 |
|---|---|
| Session 結束時還在 worktree 裡（keep，或 `-p` 結束） | 保留，resume 會回來 |
| Claude 在 session 中呼叫 `ExitWorktree` | 解除，回到原本的目錄 |
| 離開時選 remove，或 worktree 被自動刪除 | worktree 已經不存在 |
| Worktree 被刪除後再 resume | 印出 Notice 並**清除綁定**，之後在 main 繼續，不再隔離 |
| Resume 時驗證失敗（例如 worktree 的 git metadata 指回 main） | 依錯誤類型保留或清除綁定，本次不進入 worktree |
| `--fork-session` | 新 session 沒有綁定，原 session 的綁定不受影響 |

---
### 不只 `-w` 會綁定
Session 中途用 `EnterWorktree` 進入的 worktree 也會綁定，行為相同。差別只在 `CLAUDE_PROJECT_DIR`：用 `-w` 啟動時它指向 worktree，中途進入時則仍指向 main（你筆記 <u>Section 5.2</u> 的實測）。

---
## 1.d 找出 worktree session 的方式

| 方式 | 效果 |
|---|---|
| picker 裡按 `Ctrl+W` | 放寬到這個 repo 的所有 worktree，再按一次恢復原狀（repo 有多個 worktree 時才會出現這個選項） |
| picker 裡按 `Ctrl+A` | 放寬到這台電腦上的所有專案 |
| `claude --resume <name>` / `/resume <name>` | 會在目前的 repo 和它所有的 worktree 中搜尋，名稱完全符合就直接 resume |
| `claude --resume <session-id>` | 從任何目錄都能找到，先搜尋目前的專案和它的 worktree，再搜尋其他專案 |

在 picker 選中 worktree 的 session 後，會**原地 resume**，也就是回到那個 worktree，綁定和隔離都跟著恢復。如果那個 worktree 已經被刪除，就會在目前的目錄繼續，而且不再隔離。

---
### 注意：`-p` session 永遠不會出現在 picker

不論是否放寬範圍，用 `claude -p` 建立的 session 都不會列在 picker 裡，`claude --continue` 也會跳過它們。你筆記裡的 `demo-*` 都是用 `-p` 跑的，所以用 `Ctrl+W` 也找不到，只能用 `claude --resume <session-id>` 回去。

如果這個 `-p` session 從未命名，`--resume <name>` 也行不通：直接用 `claude -p` 執行的 session 不會自動產生標題。

---
## 2. Base branch：`fresh` vs `head`

### 2.1 這個設定在決定什麼

`claude -w <name>` 會開一條**新的** branch `worktree-<name>`。新 branch 一定要從某個 commit 長出來，`worktree.baseRef` 決定的就是這個起點：

- `"fresh"`（預設）：從 **remote 上的 default branch** 開始，也就是 `origin/HEAD`，通常等於 `origin/main`。
- `"head"`：從**你現在所在的 commit** 開始，也就是 main checkout 的 `HEAD`，未 push 的 commit、正在做的 feature branch 狀態都會一起帶過去。

兩者只有在「本地和 remote 不一致」時才會有差別，最常見的情況是本地有**還沒 push 的 commit**。

---
### 2.2 圖解：同一個 repo，兩個不同起點

實測 demo repo 的狀態：`init` 已經 push 了，`unpushed commit` 只在本地。

```mermaid
flowchart LR
    C1["18bf82d init<br/>← origin/main 指在這"] --> C2["a9323fd unpushed commit<br/>← 本地 main（HEAD）指在這"]
    C1 -.->|"fresh：從這裡開 branch"| WF["worktree-demo-c<br/>看不到 a9323fd"]
    C2 -.->|"head：從這裡開 branch"| WH["worktree-demo-b<br/>包含 a9323fd"]
```

**實測**：在新 worktree 裡執行 `git log --oneline` 的結果：

| 建立方式 | 結果 |
|---|---|
| `claude -p -w demo-c`（預設 fresh） | `18bf82d init` |
| `claude -p -w demo-b --settings '{"worktree":{"baseRef":"head"}}'` | `a9323fd unpushed commit`<br/>`18bf82d init` |

> [!warning] 兩種模式都**不會**帶走未 commit 的改動
> worktree 是從某個 **commit** checkout 出來的。working directory 裡還沒 commit 的修改不屬於任何 commit，所以 `fresh` 和 `head` 都看不到。想讓 worktree 用到這些改動，要先 commit，並且用 `head`。

---
### 2.3 該選哪一個

```mermaid
flowchart TD
    Q{"新 worktree 要做的事<br/>需要用到我本地還沒 push 的工作嗎？"}
    Q -->|"不需要：獨立的新任務<br/>（另一個 feature、bugfix、實驗）"| F["fresh（預設）<br/>起點乾淨，和 remote 一致"]
    Q -->|"需要：延續目前的工作<br/>（接著改、分工給 subagent）"| H["head<br/>起點 = 你現在的 commit"]
```

- **fresh 的好處**：不會把你手上做到一半、甚至是壞掉的 commit 帶進新任務。新 branch 將來開 PR 時，也只會包含這個任務的 commit。
- **head 的典型用途**：你在一條 feature branch 上已經 commit 了幾次，想讓 subagent（`isolation: worktree`）接著這些 commit 平行改。如果用 fresh，subagent 會從 `origin/main` 開始，完全看不到你的 feature branch。

---
### 2.4 怎麼設定

長期設定：寫進 settings 檔，例如專案的 `.claude/settings.json`：

```json
{ "worktree": { "baseRef": "head" } }
```

只想這一次用 head：啟動時加 `--settings`（上面的實測就是這樣做的）：

```bash
claude -w demo-b --settings '{"worktree":{"baseRef":"head"}}'
```

---
### 2.5 fresh 如何取得 `origin/HEAD`（引自官方文件，未實測）

```mermaid
flowchart TD
    A["要用 origin/HEAD"] --> B{"過去 24 小時內 fetch 過嗎？"}
    B -->|"有"| U["直接用本地 cached 的 origin/HEAD"]
    B -->|"沒有"| F["先 fetch default branch（最多 5 秒）"]
    F -->|"成功"| U2["用剛 fetch 到的 origin/HEAD"]
    F -->|"失敗"| U
    A --> N{"沒有 remote，或本地沒有<br/>cached origin/HEAD 又 fetch 不到？"}
    N -->|"是"| L["退回用 local HEAD<br/>（效果等於 head）"]
```

- 所以在**沒有 remote** 的本地 repo 裡，fresh 和 head 的結果是一樣的。

---
### 2.6 限制

- `baseRef` **只能**填 `"fresh"` 或 `"head"`，不能填 branch 名稱。要從某個既有 branch 開始，就自己用 `git worktree add`（見 [03-practical-usage.md](03-practical-usage.md) <u>Section 7</u>）。
- 在 worktree **裡面**再開 worktree（例如 worktree session 裡 spawn 的 subagent）時，`"head"` 指的是**所在那個 worktree 的 HEAD**，不是 main checkout 的 HEAD。

---
## 3. 強制隔離：四種 check

### 3.1 為什麼需要「強制」

worktree 只是另一個資料夾。如果沒有任何限制，Claude 在 worktree session 裡仍然可以：

- 用絕對路徑 Edit main checkout 的檔案
- 執行 `git -C <main> reset --hard`，直接清掉 main 裡的改動

這樣「平行 session 互不干擾」就只是口頭約定。所以 Claude Code 會在 **tool call 層級**檢查，一旦發現會碰到 main checkout，就直接拒絕，不靠 Claude 自己守規矩。

---
### 3.2 擋什麼

| Check | 會擋的 tool | 擋下的情況 | 例子 |
|---|---|---|---|
| ① File edits | `Edit` / `Write` / `NotebookEdit` | 目標路徑在 main checkout | Edit `<main>/app.txt` |
| ② Command cwd | `Bash` / `PowerShell` / `Monitor` | 指令的工作目錄是 main，或無法確認它在 main 以外 | 從 main 目錄啟動的指令 |
| ③ Git redirects | `Bash` / `Monitor` | 把 git 導向 main | `git -C <main>`、`--git-dir`、`GIT_DIR=`、`GIT_WORK_TREE=`、`cd <main> && git ...` |
| ④ Command shape | `Bash` / `Monitor` | 光看指令文字無法確認 git 會留在 worktree | 指令名在 runtime 才算出來、語法無法解析、`${!name}`、`${ command; }` |

- 四種 check 只針對「**啟動 Claude 的那個 repo**」的 main checkout。如果目前這個 worktree 是從別的 checkout link 出來的，那個 checkout 也在保護範圍內。
- PowerShell 只套用 ②。
- ④ **不能關閉**。

---
### 3.3 判斷流程

```mermaid
flowchart TD
    T["Tool call"] --> E{"① Edit / Write / NotebookEdit<br/>目標在 main checkout？"}
    E -->|"是"| X["❌ 擋下<br/>（Claude 收到 tool error 和改寫建議）"]
    E -->|"否"| C{"② Bash / PowerShell / Monitor<br/>cwd 在 main 或無法確認？"}
    C -->|"是"| X
    C -->|"否"| G{"③ git 被導向 main？"}
    G -->|"是"| X
    G -->|"否"| S{"④ 指令文字無法確認<br/>git 留在 worktree？"}
    S -->|"是"| X
    S -->|"否"| OK["✅ 執行"]
```

- 四個 check 依序進行，任何一個回答「是」就擋下，全部通過才執行。
- ④ 是「無法確認就擋」，所以有些其實安全的指令也會被擋。

---
### 3.4 實測：哪些被擋、哪些沒被擋

在 worktree session（`demo-a`、`demo-f`）裡，請 Claude 對 main checkout 做以下操作：

| 操作 | 結果 | 說明 |
|---|---|---|
| `git -C <main> status --short` | ❌ 擋下（③） | 見下方錯誤訊息 |
| Edit `<main>/app.txt` | ❌ 擋下（①） | `Error: This session is isolated in the worktree <lab>/demo/.claude/worktrees/demo-f. Edit the worktree copy of this file instead of the shared-checkout path.` |
| `ls <main>` | ✅ 執行 | 讀取不擋 |
| `cd <main> && ls` | ✅ 執行 | 不是 git 指令，執行完 shell cwd 會被 reset 回 worktree |
| `echo x > <main>/file.txt` | ⚠️ 無法判斷 | 被另一個「sensitive file」保護擋下，原因是 demo repo 放在 `~/.claude/` 底下，不是 isolation check |

`git -C` 被擋時的完整訊息：

```text
Error: This session is isolated in the worktree <lab>/demo/.claude/worktrees/demo-a,
but this command redirects git to the shared checkout via -C. Refusing to run it —
a worktree-isolated session's git operations must target its own worktree.
Run the equivalent from <lab>/demo/.claude/worktrees/demo-a without the redirect.
```

**結論**：隔離保護的是「**寫入檔案**」和「**git 操作**」，**不**保護讀取。

> [!warning] 未查證：Bash 直接寫檔到 main
> 官方列出的四種 check 裡，沒有一項明確涵蓋「在 worktree 裡用 Bash 的 `>` / `cp` 等指令寫入 main 的檔案」。實測被另一層保護擋下，所以無法判斷 isolation 本身會不會擋。**推論**：這條路可能沒被擋，不要把 isolation 當成絕對的沙盒。

---
### 3.5 被擋了怎麼辦

| 被擋的寫法 | 改法 |
|---|---|
| Edit main 裡的檔 | 改 worktree 裡**同一個相對路徑**的那份 |
| `git -C <main> ...`、`cd <main> && git ...` | 在 worktree 裡直接跑 `git ...`；真的要在 main 上操作，就自己到 main 的 terminal 執行 |
| `GIT_DIR=... git ...` | 拿掉環境變數 |
| `$cmd --flag`、`${!name}` | 寫成明確的指令名稱，拆成幾條單純的指令 |

---
### 3.6 適用範圍

- 不論 session 是怎麼進入 worktree 的（`--worktree`、`EnterWorktree`、resume 回來），規則都一樣。
- 從這個 session spawn 出去的 subagent 同樣受限；用 `isolation: worktree` 開在自己 worktree 裡的 subagent 也一樣。
- 互動式和 background session 都適用。
- 和 background session 的 [Isolation Guard](../6_session-branching/02-isolation-guards.md) 是**兩回事**：

```mermaid
flowchart LR
    BG["Background session<br/>在 main checkout"] -->|"Isolation Guard：<br/>不進 worktree 就不准寫"| WT["進入 worktree"]
    WT -->|"四種 check：<br/>進來後不准碰 main"| STAY["留在 worktree 裡工作"]
```

- 兩個機制管的方向相反：Isolation Guard 把 session 推進 worktree，四種 check 讓它留在裡面。

---
## 4. 跟 main checkout 共用什麼

| 項目 | 是否共用 | 說明 |
|---|---|---|
| `.git`（objects、refs） | ✅ | `git commit` 會寫進共用的 `.git`；啟用 sandbox 時也允許 |
| Project-scope plugins | ✅ | 不用每個 worktree 重裝（v2.1.200+） |
| Permission approvals | ✅ | 在 worktree 選「don't ask again」會寫到 **main** 的 `.claude/settings.local.json`，worktree 刪掉後仍然有效（v2.1.211+；Windows 例外，會留在 worktree 裡） |
| Untracked `.claude/skills` / `agents` / `commands` | ✅ read-through | 只在 worktree 根目錄**沒有**自己的 `.claude/skills` 時生效；skills 部分需要 v2.1.277+。**實測**：main 裡未 commit 的 `zebra-check` skill，在 worktree session 中看得到 |
| Gitignored 檔（`.env`） | ❌ | worktree 是全新 checkout；可用 `.worktreeinclude` 自動複製。**實測**：`.env` 有列在 `.worktreeinclude` 時，worktree 裡 `cat .env` 輸出 `SECRET=1` |
| 未 commit 的 `CLAUDE.md` | ❌ | **實測**：main 根目錄的 untracked `CLAUDE.md` 內容，在 main session 讀得到，在 worktree session 讀不到（回答 `NONE`）；雖然 worktree 路徑位於 main 底下，walk-up 也沒讀到它 |
| 未 commit 的程式碼改動 | ❌ | 這是 git worktree 本身的行為 |

---
## 5. Hook 裡的路徑

### 5.0 背景
Hook 是 Claude Code 在特定時機自動執行的 shell 指令。例如 `PreToolUse` 會在 Claude **每次執行 tool 之前**觸發。Hook script 常需要知道兩件事：

1. **我的 script 放在哪？** → 通常寫成 `${CLAUDE_PROJECT_DIR}/.claude/hooks/x.sh`
2. **Claude 現在在哪個目錄工作？** → 讀 stdin 傳進來的 JSON 的 `cwd` 欄位

一般情況下這兩個值相同，都是專案根目錄，所以很多人會混著用。進入 worktree 之後，兩者就可能分開。

---
### 5.1 核心規則只有兩條

| 值 | 意義 | 何時改變 |
|---|---|---|
| `CLAUDE_PROJECT_DIR` | **session 啟動時**的專案目錄 | 永遠不變 |
| stdin 的 `cwd` | Claude **現在**所在的目錄 | 隨著 `EnterWorktree`、`cd` 改變 |

可以想成：`CLAUDE_PROJECT_DIR` 是「出生地」，`cwd` 是「目前位置」。

---
### 5.2 實測：兩個值分別指向哪裡

實測方法：用 `--settings` 掛一個 `PreToolUse`（matcher `Bash`）hook，把 `CLAUDE_PROJECT_DIR` 和 stdin 的 `cwd` 寫進 log。`<main>` = `<lab>/demo`。

| 情境 | 當時的 Bash 指令 | `CLAUDE_PROJECT_DIR` | stdin `cwd` |
|---|---|---|---|
| A. `claude -w demo-j` 啟動 | `cd src` | `<main>/.claude/worktrees/demo-j` | `<main>/.claude/worktrees/demo-j` |
| A. 同上，`cd src` 之後 | `pwd` | `<main>/.claude/worktrees/demo-j` | `<main>/.claude/worktrees/demo-j/src` |
| B. 從 main 啟動 `claude` | `pwd`（還沒進 worktree） | `<main>` | `<main>` |
| B. 同一 session 用 `EnterWorktree` 進 `demo-i` 之後 | `pwd` | `<main>` ← **沒變** | `<main>/.claude/worktrees/demo-i` |

```mermaid
flowchart TD
    Q{"怎麼進 worktree 的？"}
    Q -->|"A. claude -w name<br/>一開始就在 worktree"| A["CLAUDE_PROJECT_DIR = worktree root<br/>cwd = worktree（cd 後跟著變）"]
    Q -->|"B. 從 main 啟動<br/>中途 EnterWorktree"| B["CLAUDE_PROJECT_DIR = main root（不變）<br/>cwd = worktree（cd 後跟著變）"]
```

**規則整理**：

- `CLAUDE_PROJECT_DIR` 是「**session 啟動時的專案目錄**」，之後不會改變。用 `-w` 啟動時，啟動時就已經在 worktree 裡，所以它指向 worktree。
- stdin 的 `cwd` 永遠是「**Claude 現在所在的目錄**」，會跟著 `EnterWorktree` 和 `cd` 改變。

> [!note] 和官方文件的差異
> 官方文件說「`${CLAUDE_PROJECT_DIR}` stays put … still points at the project root where the session started」，舉的例子是 Claude **中途進入** worktree（情境 B）。實測確認情境 B 正確。但用 `claude -w` 啟動時（情境 A），「session 啟動的地方」本身就是 worktree，所以 `CLAUDE_PROJECT_DIR` 指向 worktree，**不是** main。

---
### 5.3 實務影響

**用途一：找 hook script 本身。**
`${CLAUDE_PROJECT_DIR}/.claude/hooks/x.sh` 在 A 會執行 worktree 裡的那份，在 B 會執行 main 裡的那份。worktree 只包含 tracked 檔案，所以如果 script 沒有 commit，A 情境下就會找不到。解法是把 hook script commit 進 repo。

**用途二：檢查 Claude 正在修改的程式碼（lint、format）。**
一律讀 stdin 的 `cwd`。A 和 B 都會正確指向 worktree。如果改用 `CLAUDE_PROJECT_DIR`，B 情境下會去 lint main，而 Claude 實際在修改的是 worktree。

一句話總結：**找 script 用 `CLAUDE_PROJECT_DIR`，找程式碼用 `cwd`。**

---
## 6. 三種進入 worktree 的方式

| 方式 | 觸發 | 生命週期 | 適合 |
|---|---|---|---|
| `claude -w <name>` | 啟動時由你指定 | 離開時詢問或自動清理（[02-lifecycle.md](02-lifecycle.md)） | 你自己開多個平行 session |
| 對 Claude 說「work in a worktree」 | Claude 在 session 中呼叫 `EnterWorktree` | 同上；可用 `ExitWorktree` 離開 | 做到一半才決定要隔離 |
| Subagent `isolation: worktree` | subagent frontmatter，或對 Claude 說「use worktrees for your agents」 | 沒有改動就自動刪；有改動就留著等 sweep | 大量平行 subagent 改檔 |

- `EnterWorktree` 的細節（`path` 形式、`.claude/worktrees/` 以外的路徑需要核准）見 [Tools 總覽](../1_basic/tools/01-all-tools.md) 的 `EnterWorktree` 段。
- 用 `EnterWorktree` 切到另一個 worktree 時，前一個會原封不動留在磁碟上。
