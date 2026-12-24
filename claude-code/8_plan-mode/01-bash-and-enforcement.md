---
title: Claude Code — Plan Mode 中的 shell 指令與強制力
aliases: [plan mode Bash, ExitPlanMode]
tags: [claude-code, plan-mode, permissions, auto-mode, classifier]
created: 2026-09-29
related: ["[[claude-code/8_plan-mode/00-concept]]", "[[02-settings-and-model]]"]
source: https://code.claude.com/docs/en/permission-modes#analyze-before-you-edit-with-plan-mode
---

# Claude Code — Plan Mode 中的 shell 指令與強制力

> [!summary] TL;DR
> - Plan mode **不是**「`Bash` 全部封鎖」。Claude 可以跑 shell 指令來探索，每個指令怎麼處理要看 session 的狀況。
> - 預設（auto mode 可用、`useAutoModeDuringPlan` 沒被關掉）：由 **auto mode classifier** 審查 shell 指令，**不會 prompt 你**。
> - Interactive terminal 且 `bypassPermissions` 在 mode cycle 中時：plan mode 的封鎖**不會被強制執行**，只剩「請 Claude 不要改」的指示。
> - 非 interactive 的環境（`-p`、Agent SDK、VS Code chat panel）：封鎖**一定會**強制執行。

---
## 1. 規劃期間的 shell 指令：由上往下，套用第一個符合的情況

```mermaid
flowchart TD
  S["Claude 在 plan mode 中<br>想跑一個 shell 指令"] --> Q1{"Interactive terminal<br>而且 bypass permissions 可用？"}
  Q1 -->|"是"| R1["不經 classifier，也不 prompt<br>直接執行"]
  Q1 -->|"否"| Q2{"auto mode 可用<br>而且 useAutoModeDuringPlan 開著？<br>（預設是開）"}
  Q2 -->|"是"| R2["classifier 審查<br>核准 → 執行；拒絕 → 擋下<br>（critical-path removal 例外）"]
  Q2 -->|"否"| R3["內建 read-only set 以內的指令 → 直接執行<br>其他 → prompt 你<br>（sandbox 開了 auto-allow 也一樣會 prompt）"]
```

「bypass permissions 可用」的意思是：session 是用 `--permission-mode bypassPermissions`、`--dangerously-skip-permissions`、`--allow-dangerously-skip-permissions`，或 user/`--settings`/managed settings 中的 `permissions.defaultMode: "bypassPermissions"` 啟動的，因此 `bypassPermissions` 出現在 `Shift+Tab` 的 cycle 裡。

> [!note] Classifier 也會審 `SendMessage`
> 在「plan mode 且由 classifier 審查指令」的情況下，Claude 每次用 `SendMessage` 傳給其他 agent 的訊息，也會先經 classifier 審查才送出（需要 v2.1.222 以上，見 `tools/01-all-tools.md:535`）。

---
## 2. 強制力矩陣：Plan mode 的封鎖什麼時候真的有效

| 執行環境 | Edit / shell 的封鎖 |
|---|---|
| Interactive terminal，**沒有** bypass permissions | ✅ 強制執行 |
| Interactive terminal，**有** bypass permissions | ❌ **不強制執行**：Claude 仍被指示「只規劃、不改」，但如果它真的嘗試 edit 或跑指令，會直接執行而不 prompt。仍然會 prompt 的只有：明確的 **ask rules**，以及針對 critical path 的 `rm`/`rmdir` |
| Non-interactive（`claude -p`） | ✅ 強制執行 |
| Agent SDK session | ✅ 強制執行 |
| VS Code extension 的 chat panel | ✅ 強制執行 |

> [!warning] 陷阱
> 如果你習慣用 `--dangerously-skip-permissions` 或 `--allow-dangerously-skip-permissions` 開 session，**plan mode 在這個 session 裡只剩提示作用**。想靠 plan mode 保證「核准前不改檔」，就不要在這種 session 裡用它。

---
## 3. 兩類特殊路徑

### 3.1 Protected paths（寫入）

| Mode | 寫入 protected path |
|---|---|
| `default`、`acceptEdits` | prompt |
| **`plan`** | 有 bypass permissions 的 interactive terminal → **允許**；否則，auto mode 在規劃期間可用 → 交給 classifier；不可用 → prompt |
| `auto` | 交給 classifier |

---
### 3.2 Critical paths（`rm` / `rmdir`）

`permissions.allow` rule 或回傳 `"allow"` 的 `PreToolUse` hook，都**永遠無法**核准針對 critical path 的 `rm`/`rmdir`（這是防模型出錯的 circuit breaker）。符合的 deny rule 則仍然會直接擋下。

| Mode | Critical-path removal |
|---|---|
| `default`、`acceptEdits` | 問你 |
| **`plan`** | 問你；但如果 classifier 在規劃期間審查指令、且沒有 bypass permissions，就按 `auto` mode 的方式處理 |
| `auto` | 在 terminal 中問你，有時間限制；在其他環境 deny |
| `dontAsk` | deny |
| `bypassPermissions` | 問你，在 terminal 中有時間限制 |

---
## 4. 和既有筆記的差異（2026-09-29 已修正）

- **已修正**：`permissions/00-concept.md`（plan mode「禁止的工具」）寫著「任何會改動系統狀態的 `Bash` 指令」都會被封鎖。現在的行為是：預設交給 classifier 審查（核准就會執行），而且在有 bypass permissions 的 terminal 中完全不強制執行。
- **已修正**：`permissions/00-concept.md`（plan mode「允許的工具」）列出的允許工具（「唯讀性質的 `Task`」）是舊的 tool 名稱，現在是 `Agent`。
- **已修正**：`decisions/01-plan-mode-vs-tight-claude-md.md:18` 說 client 端會把「會改動狀態的 `Bash` 整批鎖死」，也有同樣的問題。

---
## References

- 官方文件：[Permission modes](https://code.claude.com/docs/en/permission-modes)，其中的 Plan mode、bypassPermissions、Protected paths、Critical paths 各節
- `permissions/01-sandbox-and-dangerous-skip.md`
