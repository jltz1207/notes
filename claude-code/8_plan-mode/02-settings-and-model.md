---
title: Claude Code — Plan Mode 相關設定與 opusplan
aliases: [opusplan, defaultMode plan]
tags: [claude-code, plan-mode, settings, model]
created: 2026-09-29
related: ["[[claude-code/8_plan-mode/00-concept]]", "[[01-bash-and-enforcement]]"]
source: https://code.claude.com/docs/en/settings-reference
---

# Claude Code — Plan Mode 相關設定與 opusplan

> [!summary] TL;DR
> - 起始 mode：terminal 讀 `permissions.defaultMode: "plan"`；VS Code 讀 `claudeCode.initialPermissionMode`（**不讀** project settings）。
> - 3 個 plan mode 專屬的設定：`plansDirectory`、`showClearContextOnPlanAccept`、`useAutoModeDuringPlan`。
> - `opusplan` model alias：在 plan mode 用 `opus`，執行時自動換成 `sonnet`。
> - `/ultraplan` 已經移除，改用一般的 plan mode。

---
## 1. 設定一覽

| Setting | 作用 | Type / 預設 | Scope |
|---|---|---|---|
| `permissions.defaultMode` | 新 session 的起始 permission mode，設成 `"plan"` 就是預設進 plan mode | string / unset | 任何 settings 檔 |
| `plansDirectory` | plan mode 寫 plan file 的目錄 | string（目錄路徑）/ unset | 任何 settings 檔 |
| `showClearContextOnPlanAccept` | 在核准畫面**最前面**加一個「核准並清掉 planning context」的選項 | boolean / unset | 任何 settings 檔 |
| `useAutoModeDuringPlan` | 規劃期間由 auto mode classifier 審 shell 指令；設 `false` 改成 prompt 你 | boolean / unset（**行為上預設是開**） | **只限** user、local、managed |

```json
{
  "permissions": { "defaultMode": "plan" },
  "plansDirectory": "~/.claude/plans",
  "showClearContextOnPlanAccept": true,
  "useAutoModeDuringPlan": false
}
```

> [!note] `useAutoModeDuringPlan` 不能寫在 project 的 `.claude/settings.json`（scope 只有 user、local、managed）。
>
> 我的推測（官方文件沒有寫明原因）：這是為了避免 repo 自己開啟「不經你同意就跑指令」的行為。

> [!note] `plansDirectory` 在官方文件中的預設值是「unset」。上面範例裡的 `~/.claude/plans` 只是官方文件的示範值，**不代表**沒設定時計畫會寫到那裡。沒設定時計畫存在哪裡，我還沒實際驗證。

---
## 2. 設 plan mode 為預設：不同介面有不同規則

| 介面 | 怎麼設定 | 注意 |
|---|---|---|
| CLI（terminal） | `.claude/settings.json` 中的 `permissions.defaultMode: "plan"` | 可以只對單一 project 生效 |
| VS Code extension | VS Code user settings 中的 `claudeCode.initialPermissionMode: "plan"` | extension 開的對話**不讀** project settings 的起始 mode。從 mode indicator 選 Plan **只對當前對話有效**，不會被記住 |
| Desktop app | mode selector | 大部分 mode 會依資料夾記住，**Plan 是例外**：只對當前 session 有效 |
| Cloud session | dropdown 中有 Plan | 可選的 mode 有 Accept edits、Plan、Auto |

---
## 3. `opusplan` model alias

| 階段 | 用的 model |
|---|---|
| plan mode 中 | `opus`（負責推理和 architecture 決策） |
| 執行階段（離開 plan mode 後） | 自動換成 `sonnet` |

- Context window：規劃階段用 `opus` 的 window，執行階段用 `sonnet` 的 window。想讓兩個階段都強制使用 1M context，就設成 `opusplan[1m]`。用 `/model opusplan[1m]` 設定需要 v2.1.265 以上；更早的版本要用 `--model` 或 `model` setting。
- 受 `availableModels` 限制時（例如 `["sonnet", "claude-opus-4-6"]`）：規劃階段會用**允許範圍內最新的 Opus**；只有所有 Opus 都被排除時，才會留在 Sonnet（v2.1.205 起；在 Bedrock、Agent Platform、Foundry、Mantle 上則直接留在 session 的 model）。
- 官方文件同一段提到「Haiku session 在 plan mode 通常會升級到 Sonnet」。這表示**不用 `opusplan` 時，plan mode 也可能自動換 model**。這個行為我還沒實際驗證，先記下來。

---
## 4. 已移除：`/ultraplan`

`/ultraplan <prompt>` 以前會把規劃任務送到 cloud session，讓你在瀏覽器中審核。**現在已經移除**，官方文件要你改用一般的 plan mode。

---
## References

- 官方文件：[Settings reference](https://code.claude.com/docs/en/settings-reference)、[Model config → opusplan](https://code.claude.com/docs/en/model-config)、[Commands](https://code.claude.com/docs/en/commands)、[Permission modes → Switch permission modes](https://code.claude.com/docs/en/permission-modes#switch-permission-modes)
- `permissions/00-concept.md:74`：`defaultMode: "plan"` 的原始記載
