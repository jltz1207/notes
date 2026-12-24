---
title: Parallel Claude Code + Git Worktrees：10x AI Coding 的 Playbook（影片筆記）
aliases: [parallel claude code, five pillars, Cole Medin worktree]
source_audio: parallel-claude-code.mp3
duration: 23:53
created: 2026-09-29
tags: [claude-code, parallel-agents, git-worktree, code-review, neon, database-branching, ai-coding-workflow]
related: ["[[claude-code/7_worktree-with-claude/01-concept]]", "[[03-practical-usage]]"]
status: draft
---

# Parallel Claude Code + Git Worktrees：10x AI Coding 的 Playbook

> [!summary] TL;DR
> - **五大支柱**：① issue 就是 spec（輸入是 issue、輸出是 PR）② 每個 issue 一個 Git worktree ③ 每個 agent 在自己的 worktree 走 plan → build → 開 PR ④ 在全新的 context window 做 review（`/clear` + `/review-pr`，可再加 `/codex:adversarial-review`）⑤ self-healing layer：發現 bug 時修正讓它能發生的 rules / skills / workflows。
> - **Parallel end-to-end validation 的五個問題**：port conflict（依 worktree 名稱分配 port）、dependencies（setup script 預先安裝 `node_modules`）、database 衝突（Neon branching 或每個 worktree 一個 SQLite）、token blowout（依任務切換到 Haiku / Sonnet）、PR pileup（靠 self-healing layer 減輕人工 review）。
> - 講者的經驗：5 個 PR 經 Claude review 後 1 個直接通過、3 個小改、1 個有 critical issue；再經 Codex review，4 個被標記 needs attention。
![2x 與 10x 對比：solo + AI 卡在 review backlog（throughput -19%）；5 個 parallel agents 各用一個 worktree，午餐前 merge 5 個 PR](images/parallel-2x-vs-10x.png)

講者 Cole Medin 分享他每天同時跑多個 Claude Code session 的系統。內容分成兩部分：

1. **五大支柱（Five Pillars）**：parallel agentic development 能運作所需的五件事，核心是 Git worktree。
2. **進階工程問題**：agent 在 parallel 下做 end-to-end validation 時一定會遇到的問題，包括 port conflict、dependency 安裝、database 衝突、token blowout 與 PR pileup。

> 錄音是英文，筆記內文以繁體中文撰寫，technical terms 保留英文。示範用的 repo 是講者為這支影片做的 **GitHub issue triager dashboard**（幫 repo 分類 GitHub issues，後端是 Neon 上的 Postgres，存 issues、plans、classifications），開了 5 個 issue 讓 5 個 agent 平行處理。講者說整個 repo（commands、scripts、參考文件）連結在影片描述中，建議直接讓 coding agent 去讀、把概念搬進你自己的系統。

---
## 為什麼要 10x 而不是 2x (00:00)

- 只開一個 coding agent session 是好的開始，大約能 **2x** 產出；講者主張要追求 parallel agents 帶來的 **10x 甚至更多**。
- 10x vs 2x 的框架來自書 **《10x Is Easier Than 2x》**（Dan Sullivan & Dr. Benjamin Hardy）。書的核心論點：以 10x 為目標反而**更容易**，因為它逼你換一種思考方式。
- 套用到 AI coding：10x 逼你去**建一個系統**，讓 coding agent 更 self-sustainable，否則根本無法 scale。

講者排除的兩種「假解法」：

| 做法 | 問題 |
|---|---|
| Coding agent 內建的 parallel 功能（例如 Claude Code 的 **agent teams**） | 講者認為不太可靠，也不是讓 agent 能自我維持的真正系統 |
| 直接開 5 個 Claude Code / Codex instance，各丟一個 feature request | Agents 會互相踩腳、覆寫彼此的變更 |

→ 需要一個**以 worktree 為中心**的系統。

---
## 影片結構與 Archon (01:46)

- **Part 1 — 五大支柱**：簡單易懂，大量圍繞 Git worktree。
- **Part 2 — 進階工程**：agent 在 parallel 下做 end-to-end validation 時會遇到 port conflicts、installing dependencies、token blowout 等問題，以及怎麼解決。

**Archon**：講者的開源 harness builder（免費、open source），已內建 isolation 與 worktree 支援，可以直接做大規模的 parallel agentic development。這支影片講的很多東西 Archon 都幫你處理好了，但講者認為仍值得理解，原因有三：

1. 要理解 Archon 如何運作，才能有效使用它
2. Part 2 的策略是你會想**寫進自己 Archon workflows** 裡的東西
3. 講者不預設你一定用他的工具
![五個支柱：01 Issue is the Spec、02 Plan / Build / Validate、03 Parallel Worktrees、04 Fresh-Session Review、05 Self-Healing Layer](images/parallel-five-pillars.png)
![5 個 issue（#42 到 #46）平行走過 Plan、Build、Validate、Review、Merge，最後全部 merged](images/parallel-five-issues-to-prs.png)

---
## Pillar 1：Issue 就是 Spec (03:11)

- 講者所有 agentic coding 的**實作輸入**永遠是一個 **GitHub issue**；若用 Linear、Jira 之類的 task management 平台，就是那張 ticket。
- **驗證（validation）的輸入**永遠是 **pull request**。

```mermaid
flowchart LR
  A["Issue / Ticket"] -->|"input"| B["Plan → Build"]
  B -->|"output"| C["Pull Request"]
  C -->|"input"| D["Validation / Review"]
  D --> E["Merge"]
```

**為什麼用 issue 當輸入**：每一塊工作已經事先 scope 好了。

**Fan-out pattern**（講者的實際做法）：

1. 開發通常以 sprint 為單位，一次有一批 bugs 與 features 要做。
2. 先用**一個** coding agent session 幫忙把這批工作拆成多個 GitHub issues（批次建立）。
3. 再把這些 issues **同時**發給多個 agent 去實作。

---
## Pillar 2 & 3：Git Worktrees + Plan / Build (04:52)

Issue scope 好之後，每個 agent 都走 **planning → building → validating**，但**每個 agent 在自己的 local copy 上工作**，互不覆寫——這就是 **Git worktree** 提供的東西。

---
### Claude Code 原生的 worktree 支援

```bash
claude --worktree issue-10   # 或 claude -w issue-10
```

- 名稱可以是 issue 編號（如 `issue-10`），也可以是 feature 描述。
- Worktree 建立在 repo 的 `.claude/worktrees/<name>/` 底下，裡面是整份 codebase 的複本；session 的工作路徑就在這個 worktree 裡。
- 講者提到，對於**沒有原生支援 worktree 的 coding agent**，後面會介紹用 script 補上（見下方〈Worktree Setup Script〉一節）。

> 講者口誤：他說 "worktrees are supported natively in GitHub"，以及稍後說 "even ones that don't support it natively, like Claude Code"。依上下文，原意是 **Claude Code 原生支援**，其他 agent 不一定支援。

---
### 示範流程

講者事先（off camera）建好 5 個 worktree。他用的不是單純的 `claude -w`，而是自訂 script，順便**預先安裝 dependencies、建立 database branch**（見 Part 2）。

每個 worktree 裡的 Claude Code 指向一個 issue：

> "Use the GitHub CLI to view issue 1, and help me make a plan for it."

- 你平常的 plan / build / validate 流程照用即可，不管是自己的 skills / commands，還是 **GitHub Spec Kit**、**BMAD** 之類的 framework。唯一的差別是：**不用自己打需求，直接指向 issue**。
- 每個 session 的 prompt 幾乎一樣，**只換 issue 編號**。講者刻意保留這段「重複」，就是為了展示啟動多個 session 有多容易。
- 為了示範，這裡只用自由文字 prompt。講者平常的流程更精細：會和 agent 一起 review、迭代 plan（完整流程在他另一支影片）。
- Plan 回來後，對每個 session 下：「go with what you recommend and implement all the way to a pull request」。因為 codebase 彼此隔離，可以同時實作。
- **重點：實作的 output 必須是一個 pull request**。結果 5 個 issue 各自開出一個 PR。

---
## Pillar 4：在新的 Context Window 做 Validation (09:21)

Pillar 4、5 不直接關於「parallel」，而是關於 **validation 的可靠度**。原因：如果系統本身沒有足夠的 validation，**你自己會變成 bottleneck**，就沒辦法同時跑很多 agent。

---
### 核心原則：Reviewer 永遠不該看到 Writer 的對話

- Agent 在同一個 conversation 裡會累積大量 bias。在同一個 context window 裡叫它 review 自己的 code，就像**叫小孩自己改作業**，它會把問題掃到地毯下，說「看起來很好」。
- 做法：**開全新的 context window 做 review**。

---
### 講者的 `/review-pr` command

在同一個 worktree session 裡：

1. `/clear`：完全清空 context window
2. `/review-pr`：講者自建的 command，會：
   - 自動找出目前 branch 對應的 PR
   - 根據 git diff 分析 code changes
   - **對照原本的 issue**，確認真的解決了 issue
   - Spin up 專門的 sub-agents 檢查實作是否理想

5 個 PR 的 review 結果：

| 結果 | 數量 |
|---|---|
| Approve, ship as is | 1 |
| Approve with changes | 3 |
| Request changes（找到 2 個 critical issues） | 1 |

講者強調：**合併到 production 之前，一定要先讓 coding agent review，然後自己再 review 一次。**

---
### 用另一個 Agent 做 Cross-Review：Codex Plugin

- **Codex plugin for Claude Code**（OpenAI 官方的 `openai/codex-plugin-cc`，可透過 plugin marketplace 安裝）。
- 指令：`/codex:adversarial-review`，會針對目前 branch 相對 `main` 的變更做 review。
- 結果：Codex「把 code 撕爛了」。1 個 PR 被 approve，其餘 4 個都被標記 **needs attention**。
- 講者說不是每次都需要 Claude + Codex 雙重 review，但想徹底一點時很有用。目標是**讓 agent 盡量處理掉 validation**，輪到人 review 時要處理的東西就更少。

>下載指南
>>```text
>>/plugin marketplace add openai/codex-plugin-cc
>>/plugin install codex@openai-codex
>>/reload-plugins
>>/codex:setup
>>```
>

---
### 一個 batch 的完整 loop

```mermaid
flowchart TD
  A["批次建立 issues<br>（一個 agent session）"] --> B["每個 issue 一個 worktree"]
  B --> C["Plan → Implement → 開 PR"]
  C --> D["/clear 後 /review-pr"]
  D --> E["/codex:adversarial-review<br>（選用）"]
  E --> F["Agent 修正 review 發現的問題"]
  F --> G["人工 review"]
  G --> H["Merge PR"]
  H --> A
```

- 這是一個 loop：merge 之後回到第一步，處理下一批 issues。
- Review 前先 `/clear`，讓 agent 不帶著實作時的 context 去看 PR。

---
## Pillar 5：Self-Healing Layer (13:29)

**Mental model**：在 PR 裡發現 bug 時，不是修完 bug 就往下走，而是**修正讓這個 bug 能發生的底層系統**。

- 要演進的是講者所說的 **AI layer**：coding agent 所有的 context engineering，包括 global rules、workflows、skills 等所有餵給 agent 的 context。
- 最簡單的起手式，對 review 找到的任何問題直接問 agent：

  > "Issue XYZ came up. What could we fix in our rules, skills, workflows, etc. so that this doesn't happen again?"

- Agent 手上有 review 的完整 context，可以幫你找出根因。例如：
  - validate skill 的流程不夠完整
  - planning 不夠精細
  - rules 需要補充新的內容，讓 agent 理解你的 codebase
- 以 Claude Code 為例，要改的通常在 `.claude/` 層（commands、skills）或 `CLAUDE.md`。
- 效果：不只 codebase 在演進，**coding agent 的可靠度也在演進**，你當 bottleneck 的程度也會隨時間下降。

---
### 回頭比對 Issue 與 PR (15:13)

因為輸入是 issue、輸出是 PR，兩者可以直接比對：

- 例：PR #12 closes issue #1。打開 PR，對照 issue 的 scope 看 git diff（可以請 agent 幫忙，對不那麼技術背景的人尤其有用）。
- Agent 從 planning 到 implementation 若有任何**偏離（deviation）**，比對後會一目了然。這種偏離很常見。
- 建議在**一批 PR 完成後**做這個回顧，看流程哪裡需要調整。這也是講者喜歡用 issue 和 PR 當驅動所有 AI coding 的 artifacts 的另一個原因。

---
## Part 2：Parallel End-to-End Validation 的五個問題 (16:12)
![同時跑 5 個 agent 的五個問題與解法：Port :3000（hash worktree 成 port）、node_modules x5（pnpm content store）、DB races（每個 worktree 一個 branch DB）、Token blowouts（Haiku triage、Opus reason）、PR pile-up（見 Pillar 04 reviewers）](images/parallel-five-problems.png)

**Static code analysis 不夠**：agent 必須真的**啟動應用程式、像使用者一樣操作**，才算準備好 merge。目標是「早餐時 5 個 issue，午餐前 5 個 PR 等你 review、merge」。

講者說這部分會講得很快，細節都在 repo 裡（README 頂端有說明）。你可以直接叫 agent：「take these ideas from Cole」，把 port conflict、database branching 等做法搬進你自己的系統。

| # | 問題 | 成因 | 講者的解法 |
|---|---|---|---|
| 1 | **Port conflicts** | 多份應用同時啟動會搶同一個 port，嚴重混淆 agent | 依 worktree 名稱分配獨立 port |
| 2 | **Installing dependencies** | 每個 worktree 都是一份新的 local copy，要怎麼快速準備好 | Setup 時預先安裝 `node_modules` |
| 3 | **Database 衝突** | 不同 feature 改 database，如果所有 worktree 指向同一個 DB 會互相弄壞 | Database 也要有「worktree」：**Neon branching**，或每個 worktree 一個 SQLite |
| 4 | **Token blowout** | 完整的 validation / review 流程很耗 token | 依任務切換 model |
| 5 | **PR pileup** | 人成為 review bottleneck | 用 self-healing layer 減輕人工負擔 |

> 錄音在介紹問題 2 的地方有一小段 ASR 缺漏，「每個 worktree 都是新的 local copy，怎麼讓它變快」是依上下文與後面的解法補回的。

---
## Worktree Setup Script：預先安裝 Dependencies + Neon Database Branching (18:14)

講者不是單純跑 `claude -w`，而是用自己的 script：`w.sh`（Windows 用 `w.ps1`），它會執行一個 **worktree setup command**，一次處理前三個問題中的兩個：

1. **建立 worktree**
2. **預先安裝所有 `node_modules`**
   - Agent 從 implementation 轉到 validation 時不用自己處理安裝
   - 讓 agent 保持專注，實際執行時也更快
3. **建立 Neon branch**

---
### Neon Database Branching

- 講者說多數 database 都支援類似功能，但 **Neon** 做得特別好。
- 結構：一個 main production database，**每個 worktree 各有一個專屬 branch**。
- 每個 branch 都會把 main production 的**所有 tables 與 data 複製過來**。
- 在 branch 上測 database 更新、插入測試資料，**不會動到 production data**，也不會和其他 worktree 的 branch 衝突。
- 結果：除了 **codebase isolation**（worktree），還有 **database isolation**。
- 講者強調：只要應用有用到 database（大多數都有），就需要類似 database branching 的機制。

**免費、純本機的替代方案**：每個 worktree 各自起一個 **SQLite** database，也可以請 Claude Code 幫你設定。

```mermaid
flowchart LR
  subgraph Code["Codebase isolation"]
    M["main"] --> W1["worktree issue-1"]
    M --> W2["worktree issue-2"]
    M --> W3["worktree issue-3"]
  end
  subgraph DB["Database isolation (Neon)"]
    P["production DB"] --> B1["branch issue-1"]
    P --> B2["branch issue-2"]
    P --> B3["branch issue-3"]
  end
  W1 -.-> B1
  W2 -.-> B2
  W3 -.-> B3
```

**額外好處**：這個 script 在**任何 coding agent** 都能用。沒有內建 worktree 支援的 agent，也能靠它自動獲得 worktree 能力。

---
## Startup Command：依 Worktree 名稱分配獨立 Port (20:21)

- 講者另有一個 **startup command** 負責啟動應用。
- 它**用 worktree 名稱產生一個 port**（講者說是「random port」，但來源是 worktree 名稱，所以每個 worktree 對應固定、不重複的 port）。
- 範例數字：

| Instance | Port |
|---|---|
| Base port（main） | 4000 |
| 某個 worktree | 4161 |
| 另一個 worktree | 4107 |

- 瀏覽器裡可以同時開著：main 上的應用，以及各 worktree 在不同 port 上的 instance。**Agents 可以平行啟動、平行測試。**
- 例如其中一個 instance 顯示 "class pending" [VERIFY]（ASR 原文；推測是 classification pending 之類的狀態），這是該 PR 實作的新功能，main 上還沒有。

---
## Token Blowout：依任務切換 Model (21:25)

- Agent 要可靠，就要給它完整的 end-to-end 流程，包括大量 validation 與 review，所以一定會花更多 tokens。
- 解法：**不必一直用最高能力的 model**。做便宜、快速、不需要太多推理的工作時，改用 **Haiku** 或 **Sonnet**，例如：
  - Codebase analysis
  - Web research
  - Code review（講者提到甚至可以用 Sonnet）
- Claude Code 裡的做法：
  - `/model`：依接下來的任務切換 model
  - 呼叫 **skills 與 sub-agents** 時也可以指定 model，例如：「use Haiku for a sub-agent and do research for X」
- 講者強烈建議在長 workflow 裡大量這樣做，來控制 token 用量。

---
## PR Pileup：減少人成為 Bottleneck (22:43)

- 關鍵是**減少你自己這個 human bottleneck**。
- 判斷訊號：當你覺得 code review 拖慢你、想趕快進入下一批 issue，或者某些問題讓你花很多時間修，**這就是該做 self-healing layer 的訊號**。
- 在 AI layer 加入更多 validation 或其他機制，減輕你 review 和修 code 的負擔。

---
## 總結 (23:16)

- 這就是用 parallel agents 10x AI coding 的 playbook。
- 講者整套系統都打包在 repo 裡，可以讓你的 coding agent 直接「偷」過去用。
- 就算不照搬流程，這些 **mental models** 也適用於任何 parallel agentic development 的做法：issue 當輸入、PR 當輸出、worktree 隔離、fresh context review、self-healing layer。
