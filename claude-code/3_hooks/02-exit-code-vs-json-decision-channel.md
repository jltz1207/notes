---
title: Claude Code — Hook 的兩種決策通道：Exit Code vs JSON Stdout
aliases: [exit code 2, permissionDecision, hookSpecificOutput, additionalContext]
tags: [claude-code, hooks]
created: 2026-08-07
type: mechanism
status: draft
prerequisites: [3_hooks/01-hook-config-schema]
related:
  - "[[01-hook-config-schema]]"
  - "[[04-event-decision-matrix]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# Exit Code vs JSON Stdout：Hook 的兩種決策輸出通道

> [!summary] TL;DR
> - **Exit code**：`0` 放行（Claude 看不到 hook）；`2` 阻擋，stderr 回饋給 Claude；其他非 0 是一般錯誤、不阻擋。
> - **JSON stdout**：`hookSpecificOutput.permissionDecision` 可以表達 `allow` / `deny` / `ask` 三態，`ask` 是 exit code 做不到的；用 JSON 時 script 要 `exit 0`。
> - 只要二元判斷用 exit code；要三態、附理由，或要不阻擋地餵資訊（`additionalContext`）用 JSON。
> - stderr 和 JSON 裡的文字欄位都會進 Claude 的 context，是要花 token 的。
> - 不要同時用 exit 2 和 JSON 決策：兩者的優先順序未確認。

---
一個 hook 指令執行完後，要把「允許 / 擋下 / 警告」這個決策傳回給 Claude Code，有兩條粒度不同的通道。

---
## **通道 1:Exit code**(三種狀態)

- `0`:允許,正常繼續。Claude **不會**在對話裡看到這個 hook 存在過。
- `2`:阻擋(僅對可阻擋的 event,如 `PreToolUse`)。這個 tool call 不執行,stderr 內容會回饋給 Claude 作為阻擋原因。
- 非 0、非 2 的其他碼(例如 1):視為一般性錯誤,不阻擋執行,行為細節依 event 而異。

---
- exit code 在「程式結束的那一刻」出現
  - 任何程式——不只 hook——跑完、結束的那一瞬間，一定會回傳一個 exit code 給啟動它的人。這是作業系統的鐵律，沒有例外。
  - `程式啟動 → 執行中… → 程式結束 ←── 就在這一刻，吐出 exit code`
- 例子
```text
① Claude 用了 Edit 改某個檔案 → 檔案「已經改好了」
        ↓
② Claude Code 看到 matcher 命中 (Write|Edit) → 觸發這一組 hooks
        ↓
③ 三支 script「同時」發車，各自被灌進同一包 JSON payload
        ├─ format_file.py  執行中…
        ├─ lint_file.py    執行中…
        └─ audit_log.py    執行中…
        ↓
④ 每支 script 各自「結束」→ 各自在結束那一刻吐出自己的 exit code
        ├─ format_file.py  結束 → exit 0
        ├─ lint_file.py    結束 → exit 2   (假設它發現程式有問題)
        └─ audit_log.py    結束 → exit 0
        ↓
⑤ Claude Code 收集這三個 exit code，綜合判斷
```

> [VERIFY]: `hooks/concept.md:56-57` 舊版筆記主張「exit 1 = 允許但顯示警告給 AI」,`claude-code-progress.md` 的審計認為這個說法過度簡化,真正「跟 AI 溝通」的機制是 exit 2 與下方的 JSON channel,exit 1 本質是一般錯誤、stderr 顯示給使用者而非必然進 Claude context。本節未在本 session 對照官方文件重新確認,以 `claude-code-progress.md` 的修正版為準,但仍標記待查證。

---
## **通道 2:JSON stdout**(細粒度,可攜帶額外語意)
- 印 JSON 到 stdout 這條更精細的管道
```text
allow → 直接放行
deny  → 直接擋掉
ask   → 不自己決定，「跳出來問使用者」    ← exit code 做不到這個
```

---
Hook 可以在 stdout 印出結構化 JSON,而非只靠 exit code:
- ask 這個第三態很有用：比方說某個操作你不想直接擋、也不想無條件放行，而是想把決定權丟回給人。這用單一數字的 exit code 是表達不出來的。
```json
{
  "hookSpecificOutput": {
    "permissionDecision": "deny",
    "permissionDecisionReason": "偵測到 rm -rf 對受保護路徑"
  }
}
```


---

這條通道能表達 exit code 表達不了的三態決策(`allow`/`deny`/`ask`),而非只是「擋/不擋」的二元決定。部分 event(如 `Stop`/`SubagentStop`)還能透過 JSON 回傳 `additionalContext`,把內容餵回 Claude 而不算作阻擋。

> [VERIFY]: 上方 JSON 結構的確切欄位名稱(`hookSpecificOutput`、`permissionDecision`、`permissionDecisionReason`)未在本 session 對照 `/hooks` 或官方 hooks-guide 重新確認,僅整理自 `claude-code-progress.md` 的審計紀錄。實際使用前務必核對官方文件目前版本的欄位名。

---
## 在哪裡決定？script

### 通道 1：exit code——用「程式怎麼結束」回話
```python
# check.py
import sys, json
payload = json.load(sys.stdin)

if 有問題:
    print("這裡有問題", file=sys.stderr)   # 訊息寫 stderr
    sys.exit(2)                            # 用 exit code 2 表達「擋」
else:
    sys.exit(0)                            # 0 = 放行
```

---
### 通道 2：JSON stdout——用「印一段 JSON」回話
```python
# check.py
import sys, json
payload = json.load(sys.stdin)

if 有問題:
    print(json.dumps({                      # 印 JSON 到 stdout
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "這裡有問題"
        }
    }))
sys.exit(0)                                 # ⚠️ 注意：這裡要 exit 0
```

---
## 選用判準

- 只需要「這個動作准不准」的二元判斷,理由不需要傳回給 Claude → exit code(0/2)就夠,寫法最簡單。
- 需要「允許/拒絕/詢問」三態,或需要附帶理由讓 Claude 據以調整下一步 → JSON stdout channel。
- 需要在**不阻擋**任何動作的前提下,單純餵給 Claude 一段補充資訊(例如 `Stop` 事件結束時提醒還有未完成的 TODO)→ JSON 的 `additionalContext`,exit code 做不到這件事。

---
## Context 成本

- Exit code 本身不佔 token。
- Stderr(exit 2 時)與 JSON 裡的文字欄位(`permissionDecisionReason`、`additionalContext`)**會**進入 Claude 看到的內容,字數即為這次 hook 觸發的 context 成本——寫 hook 訊息時,這筆訊息跟你自己在對話裡打字是同一個成本量級,不是免費的。

---
## 失效模式

**症狀**:同時使用 exit 2 又印出 JSON 決策,結果出現「訊息有印出來但工具還是被擋」或反過來的困惑行為。

**根本原因**:兩通道同時給出決策時,優先順序未定義(或至少本篇未確認),混用容易讓行為變得不可預期。

**Debug 路徑**:先用純 exit code 版本驗證阻擋邏輯本身正確,再疊加 JSON 通道驗證訊息有無正確傳回,不要一次到位同時改兩件事。

> [VERIFY]: 兩通道同時出現時的實際優先順序,本 session 未實測。

---
## References
- Hooks guide:`/docs/en/hooks-guide`(版本敏感,連結不抄表)
- `/hooks`(即時檢查生效設定)
- 修正依據:`claude-code-progress.md`
