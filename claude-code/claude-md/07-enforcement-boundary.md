# 07 · The Enforcement Boundary（引導與強制的界線）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `00-mental-model.md`

---

## 那條界線

`01`–`06` 講的所有東西都是 **context**。Claude 讀它、盡量遵守。**沒有任何一項是被強制執行的。**

> Settings 規則由 client 強制執行，與 Claude 的判斷無關。CLAUDE.md 指令會塑造行為，但**不是**
> 硬性的 enforcement layer。

當你需要「保證」時，指令就是錯的工具 — **再怎麼改寫、加粗、換位置，都不會把 guidance 變成
enforcement。要換機制。**

---

## 四種機制

| 機制 | 保證程度 | 用於 |
| --- | --- | --- |
| CLAUDE.md / rules | 機率性 | 規範、慣例、架構、決策理由 |
| Skills | 機率性，按需載入 | 可重複的多步驟流程 |
| Hooks | **確定性** | 「必須在這個時間點發生」 |
| `permissions.deny` | **確定性** | 「絕對不可以發生」 |

### Hooks

在固定生命週期事件觸發的 shell command，**與 Claude 的判斷無關**。`PreToolUse` 是「某動作執行
前必須被阻擋或檢查」時該伸手拿的那道閘門。

如果你的指令是「every commit 前跑 linter」或「每次 file edit 後 format」，那是 hook，不是
CLAUDE.md 裡的一行字。**判斷關鍵字：before、after、every。**

### Permissions

`permissions.deny` 在 client 端阻擋 tools、commands 或 file paths。**這才是阻止 Claude 讀
`.env` 的東西** — 而不是 CLAUDE.md 裡一句禮貌的請求。

### `--append-system-prompt`

當你真的想要指令位於 **system prompt 層級**、而非作為 user message 時使用。它必須在**每次
啟動時傳入**，因此比較適合腳本與自動化，互動使用則很彆扭。

---

## Managed CLAUDE.md vs managed settings

兩者都是組織級的，但職責不同：

| 需求 | 設定於 |
| --- | --- |
| 阻擋特定 tools、commands 或 file paths | Managed settings：`permissions.deny` |
| 強制 sandbox 隔離 | Managed settings：`sandbox.enabled` |
| 環境變數、API provider routing | Managed settings：`env` |
| 認證方式、組織鎖定 | Managed settings：`forceLoginMethod`、`forceLoginOrgUUID` |
| 程式碼風格與品質指引 | Managed CLAUDE.md |
| 資料處理與合規提醒 | Managed CLAUDE.md |
| 行為指令 | Managed CLAUDE.md |

合規團隊經常搞錯這件事：他們把「絕不可存取 production credentials」寫進 managed CLAUDE.md，
就認為控制措施完成了。**那是提醒，不是控制。控制是 `permissions.deny`。**

---

## 實務上怎麼選

問一句：**如果這條被忽略一次，代價是什麼？**

- 有點惱人（縮排錯、少了 docstring）→ CLAUDE.md。
- 有代價但可回復（漏跑測試、commit 沒 format）→ hook。
- 不可回復（洩漏 secret、動到 prod、force-push 到 main）→ permissions。

錯誤在於：第三列明明該寫設定，卻因為「寫一句話比較容易」而預設用了 CLAUDE.md。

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

---

## Next

`08-debugging-playbook.md` — 你真正會反覆打開的那一篇。
