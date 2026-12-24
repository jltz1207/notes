---
title: Claude Code — `claude --worktree` 實務用法
aliases: [worktree workflow, parallel claude sessions]
tags: [claude-code, git-worktree, workflow]
created: 2026-09-29
related: ["[[claude-code/7_worktree-with-claude/01-concept]]", "[[02-lifecycle]]", "[[04-pitfalls]]"]
---

# Claude Code — `claude --worktree` 實務用法

> [!summary] TL;DR
> - **一次性設定**：把 `.claude/worktrees/` 加進 `.gitignore`；用 `.worktreeinclude` 列出要複製的 `.env` 等檔；先在 repo 跑過一次 `claude` 接受 trust。
> - **平行開發**：每個 terminal 各跑一個 `claude -w <task>`，彼此不會互相覆蓋。
> - **Review PR**：`claude -w "#1234"`，直接從 PR 的 head 開一個 worktree。
> - **收尾**：在 main checkout `git merge worktree-<name>`，或在 worktree 裡 push 後開 PR，最後清掉 worktree 和 branch。

> [!info] 查證
> - 查證日期：2026-09-29；Claude Code 2.1.284、git 2.53.0。
> - 來源：官方文件 <https://code.claude.com/docs/en/worktrees>、`claude --help`。
> - <u>Section 1</u> `.worktreeinclude` 和 <u>Section 6</u> merge 有實測。<u>Section 3</u> PR（demo repo 沒有 GitHub remote）和 <u>Section 4</u> `--tmux`（需要互動式 terminal）**未實測**。

---
## 1. 一次性設定

```mermaid
flowchart LR
    A["1. .gitignore 加<br/>.claude/worktrees/"] --> B["2. 建 .worktreeinclude<br/>列出 .env 等"]
    B --> C["3. 在 repo 跑一次 claude<br/>接受 workspace trust"]
    C --> D["4.（選用）settings<br/>worktree.baseRef"]
```

1. **`.gitignore`**：加入 `.claude/worktrees/`，不然 main checkout 的 `git status` 會把整個 worktree 列成 untracked。
2. **`.worktreeinclude`**：放在 project root，語法和 `.gitignore` 相同。**只有「符合 pattern 且被 gitignore」的檔才會被複製**，所以 tracked 檔不會重複複製一份。

   ```text
   .env
   .env.local
   config/secrets.json
   ```

   **實測**：`.env` 內容為 `SECRET=1`，並列在 `.worktreeinclude` 裡。`claude -p -w demo-a` 建出的 worktree 裡，`cat .env` 輸出 `SECRET=1`。

   - 使用 `**/` 開頭的 pattern 時，如果目標在「整個被 ignore 的目錄」裡，第一段名稱要是該路徑上的目錄名才會被複製。例如 `**/.claude/skills/*.md` 能從被 ignore 的 `.claude/` 裡複製檔案。比較保險的寫法是直接寫目錄名：`vendor/**/config.json`，而不是 `**/config.json`。
3. **Workspace trust**：互動模式下，沒接受過 trust 的目錄會直接報錯退出。`-p` 模式不檢查 trust。
4. **Dependencies**：worktree 是全新 checkout，`node_modules`、`.venv` 都不會有。可以請 Claude 在 worktree 裡安裝，或自己進 `.claude/worktrees/<name>/` 跑 setup。

---
## 2. 場景 A：平行做 feature 和 bugfix

```mermaid
sequenceDiagram
    participant T1 as Terminal 1
    participant T2 as Terminal 2
    participant G as 共用 .git
    T1->>T1: claude -w feature-auth
    T2->>T2: claude -w fix-login-500
    T1->>G: commit 到 worktree-feature-auth
    T2->>G: commit 到 worktree-fix-login-500
    Note over T1,T2: 檔案互不干擾，commit 都進同一個 .git
    T2->>T2: 離開 → keep → push / merge
    T1->>T1: 繼續開發
```

- 兩個 worktree 的 commit 都在同一個 `.git` 裡，所以不用 push/fetch，就能在另一邊 `merge` 或 `cherry-pick`（見 [git worktree remark](../../git/advanced-concept/worktree/03-remark.md)）。
- 想讓兩個 session 互傳發現，可以搭配 cross-session messaging（本 vault 尚未寫）。

---
## 3. 場景 B：Review 一個 PR

```bash
claude --worktree "#1234"                                         # 要加引號，否則 # 會被 shell 當成 comment
claude --worktree https://github.com/org/repo/pull/1234
claude --worktree https://gitlab.com/group/repo/-/merge_requests/123
```

- Claude 只會讀 URL 裡的**數字**，而且一律從 `origin` fetch：

| `origin` host | fetch 的 ref |
|---|---|
| github.com | `pull/<n>/head` |
| gitlab.com | `merge-requests/<n>/head` |
| 其他（GHE、自架 GitLab） | 先試 `pull/<n>/head`，再試 `merge-requests/<n>/head` |

- Worktree 會建在 `.claude/worktrees/pr-<n>`。
- PR 形式的 name **重用時不會 reset**，會停在舊 tip（見 [02-lifecycle.md](02-lifecycle.md) <u>Section 6</u>）。

---
## 4. 場景 C：`--tmux`

```bash
claude -w feature-auth --tmux           # 有 iTerm2 時用原生 pane
claude -w feature-auth --tmux=classic   # 強制用傳統 tmux
```

- 必須搭配 `--worktree` 使用（`claude --help`：「Create a tmux session for the worktree (requires --worktree)」）。
- 適合一次開好幾個 worktree session，再用 tmux 切換。**未實測**。

---
## 5. 場景 D：讓 subagent 各自在 worktree 裡改

大量機械式修改（例如 rename、改 import）拆給多個 subagent 平行做時，每個 subagent 各用一個 worktree 就不會互相衝突。

```markdown
---
name: refactorer
description: Applies mechanical refactors across many files
isolation: worktree
---

Apply the requested refactor across every affected file, then run the tests
and report the results.
```

- 臨時用也可以，直接對 Claude 說「use worktrees for your agents」。
- Subagent worktree 使用同一個 `worktree.baseRef`。如果 subagent 要基於**進行中、還沒 push** 的工作，要設 `"baseRef": "head"`，否則它看不到你本地的 commit（對照 [01-concept.md](01-concept.md) <u>Section 2</u> 的實測）。

---
## 6. 收尾：把成果帶回 main

**實測**：`demo-a` 從 `18bf82d` 開出來後 commit 了 `f4e3252`，這段期間 main 前進到 `a9323fd`。在 main checkout 執行：

```text
$ git merge --no-edit worktree-demo-a
Merge made by the 'ort' strategy.
 feature.txt | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 feature.txt

$ git log --oneline --graph -5
*   340a1ac Merge branch 'worktree-demo-a'
|\
| * f4e3252 add feature
* | a9323fd unpushed commit
|/
* 18bf82d init
```

收尾有三種選擇：

| 做法 | 在哪裡執行 | 適合 |
|---|---|---|
| `git merge worktree-<name>` | main checkout | 個人專案、直接併入 |
| `git cherry-pick <sha>` | main checkout | 只要其中幾個 commit |
| `git push -u origin worktree-<name>` 後開 PR | worktree 裡（可以請 Claude 做） | 團隊流程 |

- merge 完之後，離開 session 選 remove，或手動 `unlock` + `remove` + `git branch -d`（見 [02-lifecycle.md](02-lifecycle.md) <u>Section 3</u>、<u>Section 4.3</u>）。
- **不要**在 worktree session 裡請 Claude 對 main checkout 執行 merge，會被 git redirect check 擋下（[01-concept.md](01-concept.md) <u>Section 3</u>）。要自己在 main 執行。

---
## 7. 什麼時候改用 `git worktree add` 自己建

`claude -w` 做不到以下兩件事：

- 從**某個既有 branch** checkout（`baseRef` 不能填 branch 名）
- 把 worktree 放在 repo **外面**（例如 `../project-feature-a`）

```bash
git worktree add ../project-bugfix fix-issue-456   # 既有 branch
cd ../project-bugfix && claude
```

- 這樣建的 worktree 仍然共用 plugins、permission approvals、skills read-through（[01-concept.md](01-concept.md) <u>Section 4</u>）。
- 但它**沒有** Claude marker，所以 sweep 永遠不會清它，要你自己 `git worktree remove`。
- Non-git 的 VCS（SVN、Perforce 等）可以用 `WorktreeCreate` / `WorktreeRemove` hook 取代預設邏輯，本 vault 尚未寫。
