---
title: Claude Code — Sandbox vs --dangerously-skip-permissions
aliases: [sandbox, dangerously-skip-permissions, bubblewrap]
tags: [claude-code, permissions, sandbox, security]
created: 2026-08-10
type: decision
status: draft
prerequisites: [permissions/00-concept]
related:
  - "[[00-permissions-deny-bypass]]"
  - "[[00-mcp-trust-boundary]]"
last_reviewed: 2026-08-10
checked_against_version: "code.claude.com/docs/en/sandboxing (fetched 2026-08-10)"
---

# Sandbox vs `--dangerously-skip-permissions`：兩種風險邊界

> [!summary] TL;DR
> - Permission rules 是「執行前擋」，對所有 tool 生效；sandbox（`sandbox.enabled`）是「執行中關」，由 OS（Seatbelt / bubblewrap）限制 `Bash` 及子行程能碰的檔案與網路。
> - `--dangerously-skip-permissions` 只關掉執行前那一層；單獨使用風險最高，以 root / sudo 執行時會被擋下（除非在 sandbox 內）。
> - 無人值守自動化相對安全的組合是 sandbox + skip-permissions。
> - sandbox 不是萬能：網域放太寬、`allowUnixSockets` 太寬、允許寫入 `$PATH` 或 shell 設定檔都可能被繞過；依賴缺失時預設退回不 sandbox，要硬性失敗得設 `sandbox.failIfUnavailable: true`。

---
## 兩者各自解決什麼問題

`permissions/00-concept.md` 已經記載三種權限模式(Default / Auto-Accept Edits / Plan Mode)與 `--dangerously-skip-permissions` 這個「跳過所有規則」的旗標,但沒有解釋 sandbox 是什麼、它跟 skip-permissions 是不是同一層機制。依官方文件(`code.claude.com/docs/en/sandboxing`,2026-08-10 查證),兩者控制的是完全不同的東西:

- **Permission modes / rules**:決定「這次工具呼叫**准不准執行**」,在工具真正跑之前評估,對所有工具生效(`Bash`/`Read`/`Edit`/`WebFetch`/`MCP`……)。
- **Sandbox**(`sandbox.enabled`):決定「`Bash` 指令**跑起來之後**能碰到什麼」——OS 層級(macOS 用 Seatbelt、Linux/WSL2 用 bubblewrap)強制的檔案系統與網路邊界,只對 `Bash` 工具與其子行程生效,不管模型當初宣稱要做什麼,實際執行時都被這個邊界卡住。

這是「執行前擋」vs「執行中關」的差別——sandbox 不是 permission mode 的一種,兩者可以獨立開關、也可以疊加。

---
## 決策測試

**要不要開 sandbox**:問「如果 Claude 跑的 Bash 指令做了超出預期的事(讀了不該讀的檔案、連了不該連的網域),我能接受嗎?」——不能接受,尤其是要長時間無人值守跑 Bash 密集的任務(build/test/deploy 腳本),就該開 `sandbox.enabled`,把邊界交給 OS 而不是模型的自我克制。

**要不要用 `--dangerously-skip-permissions`**:這個旗標關掉的是「執行前擋」那一層,不影響 sandbox 的「執行中關」。單獨使用(沒有 sandbox)風險最高——依官方文件,即使加了這個旗標,仍會被檢查的項目只剩:明確的 ask rules、組織設成 `ask` 的 connector tools、標記 `requiresUserInteraction` 的 MCP tool、刪除 `/` 或 home 目錄、以及跨 session 訊息安全檢查——除此之外幾乎不擋。**在 Linux/macOS 上以 root 或 sudo 執行時這個旗標會被直接擋下**,除非是在被辨識的 sandbox 環境內。

**兩者疊加(sandbox + skip-permissions)**:官方文件與社群操作指引都指出,這是無人值守自動化場景下相對安全的組合——`--dangerously-skip-permissions` 拿掉逐次詢問的摩擦,sandbox 在 OS 層繼續圍住檔案與網路存取,即使模型決策出錯,爆炸半徑仍被關在 sandbox 邊界內。**單獨用 skip-permissions、不開 sandbox**,才是官方文件明確警告只該用在「隔離環境、無網際網路存取的容器」這類場景的高風險用法。

---
## 邊界案例

**Sandbox 不是萬能圍籬**:官方文件的 Security limitations 明確列出——預設 proxy 不終止/檢查 TLS 內容,允許寬泛的網域(例如整個 `github.com`)理論上可能被 domain fronting 之類手法繞過;`allowUnixSockets` 設太寬(例如允許 docker socket)等於直接把 host 系統開了後門;filesystem 允許寫入 `$PATH` 上的執行檔或 `~/.bashrc` 等 shell 設定檔,可能導致提權。開 sandbox 不等於不需要謹慎設定 `allowedDomains`/`allowWrite` 的範圍。

**Sandbox 打不開時的預設行為**:依賴缺失(如 Linux 缺 `bubblewrap`)或平台不支援(原生 Windows)時,預設是顯示警告後**退回不 sandbox 執行**,而不是直接失敗——要讓它變成硬性失敗,需要額外設定 `sandbox.failIfUnavailable: true`,這在 managed settings 場景(要求全公司都跑在 sandbox 下)特別重要,否則「開了 sandbox」可能只是心理安慰。

**Escape hatch**:即使開了 sandbox,某些指令(例如 `docker`、`jest` 搭配 `watchman`)天生跟 sandbox 不相容;Claude Code 會嘗試用 `dangerouslyDisableSandbox` 參數重跑,但這次重跑會回到一般權限流程(仍會問你或走 permission rule),除非同時設了 `allowUnsandboxedCommands: false` 完全關掉這個逃生口。

---
## References
- 官方文件:`code.claude.com/docs/en/sandboxing`(fetched 2026-08-10)
- `permissions/00-concept.md`(既有:三種權限模式、`--dangerously-skip-permissions` 一句帶過的既有記載)
