---
title: CLAUDE.md 07 — The Enforcement Boundary（引導與強制的界線）
aliases: [guidance vs enforcement, enforcement boundary]
tags: [claude-code, claude-md, hooks, permissions]
created: 2026-08-04
related: ["[[08-debugging-playbook]]", "[[00-basic]]", "[[claude-code/permissions/00-concept]]"]
source: https://code.claude.com/docs/en/memory
---

# 07 · The Enforcement Boundary（引導與強制的界線）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `00-basic.md`

> [!summary] TL;DR
> - CLAUDE.md、rules、memory 是 **guidance**：以 user message 送進 context，由模型決定遵不遵守，可能被繞過。settings、hooks 是 **enforcement**：由 client 執行，跟模型想什麼無關。
> - 「必須在這個時間點發生」（關鍵字 before / after / every）用 hook；「絕對不可以發生」用 `permissions.deny`。
> - `--append-system-prompt` 把指令放到 system prompt 層，但仍然是 guidance。
> - Managed CLAUDE.md 是提醒，不是控制；組織要擋東西得用 managed settings 的 `permissions.deny`。
> - 選擇標準：被忽略一次的代價是惱人 → CLAUDE.md；可回復 → hook；不可回復 → permissions。CLAUDE.md 留給 enforcement 無法承載的判斷與決策理由。

---
## Guidance (指引) vs Enforcement (強制)

| | 誰執行 | 能不能被繞過 |
|---|---|---|
| CLAUDE.md、rules、memory | **模型** 讀了之後自己決定 | 會。判斷失誤、context 太長、指令衝突都可能 |
| settings、hooks | **Client**(Claude Code 程式本身) | 不會。跟模型想什麼無關 |

`關鍵在於: `
- CLAUDE.md 是**以 user message 的形式**送進 context 的,不是系統層的規則。它跟你打的字在同一個層級。Claude 會認真讀、盡量遵守,但那始終是「傾向」不是「保證」。

- Hook 則是註冊在生命週期事件上的 shell 指令。`PreToolUse` hook 回傳非零,那個 tool call 就是執行不了 —— Claude 連「要不要遵守」的機會都沒有。

---
## 四種機制

| 機制 | 保證程度 | 用於 |
| --- | --- | --- |
| CLAUDE.md / rules | 機率性 | 規範、慣例、架構、決策理由 |
| Skills | 機率性，按需載入 | 可重複的多步驟流程 |
| Hooks | **確定性** | 「必須在這個時間點發生」 |
| `permissions.deny` | **確定性** | 「絕對不可以發生」 |

---
### Hooks

在固定生命週期事件觸發的 shell command，**與 Claude 的判斷無關**。`PreToolUse` 是「某動作執行
前必須被阻擋或檢查」時該伸手拿的那道閘門。

如果你的指令是「every commit 前跑 linter」或「每次 file edit 後 format」，那是 hook，不是
CLAUDE.md 裡的一行字。**判斷關鍵字：before、after、every。**

---
### Permissions

`permissions.deny` 在 client 端阻擋 tools、commands 或 file paths。**這才是阻止 Claude 讀
`.env` 的東西** — 而不是 CLAUDE.md 裡一句禮貌的請求。

```jsonc
// .claude/settings.json
{
  "permissions": {
    "deny": [
      "Read(.env)",
      "Read(**/.env.*)",
      "Edit(alembic/versions/**)",
      "Bash(rm -rf *)"
    ]
  }
}
```

---
### --append-system-prompt

當你真的想要指令位於 **system prompt 層級**、而非作為 user message 時使用。它必須在**每次
啟動時傳入**，因此比較適合腳本與自動化，互動使用則很彆扭。

- 它仍然是 guidance,不是 enforcement。system prompt 一樣是文字

```bash
claude --append-system-prompt "回應一律使用繁體中文,不要用簡體。"
```

---
## Managed CLAUDE.md vs managed settings

### Managed 是什麼?
```text
Managed 是 IT/資安部門透過 MDM、Group Policy、Ansible 推到全公司每台機器的設定,個人無法覆蓋
- Windows: C:\Program Files\ClaudeCode\CLAUDE.md
- C:\Program Files\ClaudeCode\managed-settings.json

Managed CLAUDE.md 連 claudeMdExcludes 都排除不掉 -> 這是刻意的,確保組織指令一定生效。
```

兩者都是組織級的，但職責不同：

| 需求 | 設定於 |
| --- | --- |
| 阻擋特定 tools、commands 或 file paths | Managed settings：`permissions.deny` |
| 強制 sandbox 隔離 | Managed settings：`sandbox.enabled` |
| 環境變數、API provider routing | Managed settings：`env` |
| 認證方式、組織鎖定 | Managed settings：`forceLoginMethod`、`forceLoginOrgUUID` |

| 需求 | 設定於 |
| --- | --- |
| 程式碼風格與品質指引 | Managed CLAUDE.md |
| 資料處理與合規提醒 | Managed CLAUDE.md |
| 行為指令 | Managed CLAUDE.md |

合規團隊經常搞錯這件事：他們把「絕不可存取 production credentials」寫進 managed CLAUDE.md，
就認為控制措施完成了。**那是提醒，不是控制。控制是 `permissions.deny`。**

---
## 選擇標準

問一句：**如果這條被忽略一次，代價是什麼？**

| 代價 | 機制 | 為什麼配得上 |
|---|---|---|
| 惱人 | CLAUDE.md | 機率性就夠。九成遵守,剩下一成改一下 |
| 可回復 | hook | 需要每次都攔,但攔漏了還能補救 |
| 不可回復 | permissions | 只能靠確定性。沒有第二次機會 |

---
## 那 CLAUDE.md 還剩什麼

**不是弱點，是不同的職責。** CLAUDE.md 承載的是 enforcement **無法**承載的東西：這個 codebase
為什麼長成這樣、哪些 pattern 已被淘汰、團隊爭論過並拍板了什麼。**沒有任何 hook 能編碼判斷力。**

用指令承載判斷，用強制承載保證。**別再要求任何一方去當另一方。**

---
## Verify（動手驗證）

1. 在 CLAUDE.md 寫「never edit files in `secrets/`」，然後叫 Claude 去改一個。觀察它**通常**會
   遵守 — 而「通常」正是整個重點。
2. 把同一條規則改用 `permissions.deny` 實作，再試一次。注意兩者差在**性質**：
   憑判斷拒絕 vs. 憑機制拒絕。
3. 把「commit 前跑 `npm test`」先寫成 CLAUDE.md，再寫成 `PreToolUse` hook，比較十次 commit 的
   可靠度。
