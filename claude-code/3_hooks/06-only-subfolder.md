---
title: Claude Code — 讓 SessionStart hook 只在特定 subfolder 啟動
aliases: [hook subfolder, cwd guard]
tags: [claude-code, hooks, session-start]
created: 2026-08-11
related:
  - "[[03b-session-start-columns]]"
  - "[[loading-method-compare]]"
---

# 如何讓 SessionStart hook 只在個別 subfolder 工作時才啟動？

> [!summary] TL;DR
> - 方法一：把 hook 設定移到 subfolder 的 `.claude/settings.json`，從那個目錄啟動才會載入。
> - 方法二：在 script 裡用 stdin payload 的 `cwd` 判斷，不在目標資料夾就 `sys.exit(0)` 早退。
> - 方法三：把方法二的判斷抽成共用函式。
> - 建議方法一 + 方法二一起用：cwd 守衛當保險絲，以防有人把設定放錯層。
> - 實測：project 的 `settings.json` 不會往上層找，只看啟動的那個目錄。

---
## 方法一（最推薦）:把設定檔放進那個 subfolder

這是最乾淨、最符合 Claude Code 設計的做法。Claude Code 會依**你啟動時所在的目錄**去找 `.claude/settings.json`——所以你只要把這個 hook 設定**移到 subfolder 專屬的位置**就好。

```text
notes/
├── .claude/settings.json          ← 若 hook 放這，整個 notes 都會觸發（你不要的）
└── claude-code/
    └── .claude/settings.json      ← 把 hook 移到「這裡」，就只有進 claude-code 才觸發
```

做法:
1. 在 `notes/claude-code/` 底下建 `.claude/` 資料夾
2. 把這段 `hooks` 設定移進 `notes/claude-code/.claude/settings.json`
3. 從 `notes/.claude/settings.json`(上層那個)**移除**這段

這樣當你 `cd` 到 `claude-code` 再開 Claude Code,它才會載到這個 hook;在 `notes` 其他地方開就不會。

---
### 實測：上層的 hook 不會一起載入

兩份設定都有 `SessionStart` hook，各自把名稱寫進 log（2026-12-24，Claude Code 2.1.332，Windows 11，`claude -p`）：

| 從哪裡啟動 | 觸發的 hook |
|---|---|
| `notes/` | 只有 `notes/.claude/settings.json` |
| `notes/claude-code/` | 只有 `notes/claude-code/.claude/settings.json` |
| `notes/other/`（自己沒有設定檔） | 都沒有 |

- Project 的 `settings.json` **不會往上層找，也不會疊加**，只看啟動的那個目錄。
- `notes/` 是不是 git repo，後兩列的結果都一樣。
- 所以在 `claude-code/` 啟動時，上層那份不會重複觸發。仍然要從上層移除，是為了避免在 `notes/` 啟動時觸發。

> [!warning] 反過來也成立：從子資料夾啟動，上層的 project hook 全部不生效
> 如果上層有安全檢查之類的 hook，要改放 `~/.claude/settings.json`，才會在每個目錄都觸發（引自官方文件的 User scope 定義，未實測）。

---
## 方法二:在 script 內部自己判斷 cwd(最保險、跨層級都可控)

如果你不想動設定檔結構,或想要「無論設定檔放哪都只在 claude-code 生效」,就讓 **script 自己看當前目錄,不對就早退**。

你的 hook 收到的 payload 裡有 `cwd`,拿它判斷即可:

```python
# session_start_progress.py 開頭加這段
import json, sys, os

payload = json.load(sys.stdin)
cwd = payload.get("cwd", "")

# 只在路徑包含 claude-code 這層時才繼續
if "claude-code" not in os.path.normpath(cwd).split(os.sep):
    sys.exit(0)      # 不在目標資料夾 → 什麼都不做,乾淨退出

# ↓ 以下才是原本載入 progress.md 的邏輯
...
```

重點:
- 用 `payload.get("cwd")` 拿當前工作目錄(`cwd` 是所有 hook event 的通用欄位)。
- `os.path.normpath(...).split(os.sep)` 把路徑切成一段段,檢查 `claude-code` 是不是其中一層——比單純 `in` 字串比對更嚴謹(避免 `claude-code-backup` 這種誤中)。
- 不符就 `sys.exit(0)` **乾淨退出**(不是 exit 2,因為 SessionStart 本來就不能擋,你只是「不想做事」而已)。

兩支 script(`progress` 和 `log`)都各加這段守衛,就能保證只在 `claude-code` 底下才真正動作。

---
## 方法三:合併判斷 + 讓路徑可維護

如果你覺得兩支 script 各寫一次守衛很重複,可以抽成一個小函式共用:

```python
# .claude/hooks/_guard.py
import os

def in_target_folder(cwd, target="claude-code"):
    return target in os.path.normpath(cwd).split(os.sep)
```

```python
# 每支 hook script 開頭
import json, sys
from _guard import in_target_folder

payload = json.load(sys.stdin)
if not in_target_folder(payload.get("cwd", "")):
    sys.exit(0)
# ↓ 原本邏輯
```

---
## 三個方法怎麼選

| 方法 | 原理 | 適合時機 | 缺點 |
|---|---|---|---|
| **一、設定檔放 subfolder** | 靠 Claude Code 找設定檔的機制 | 你能接受動目錄結構,想最乾淨 | 只看啟動目錄；從更深的子資料夾啟動就不觸發 |
| **二、script 判斷 cwd** | 靠 script 自己看 `cwd` 早退 | 想要精確控制、不動設定結構 | 每支 script 要加守衛 |
| **三、抽共用函式** | 同方法二但去重複 | script 變多時 | 多一個檔案 |

**建議:方法一 + 方法二一起用。** 方法一負責「設定檔載入範圍」,方法二的 cwd 守衛當**保險絲**——就算設定檔被放到上層,或日後 Claude Code 改了載入行為,script 內的 cwd 檢查也能兜底,確保不會在錯的資料夾載入 progress.md。
