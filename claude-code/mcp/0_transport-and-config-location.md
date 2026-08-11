---
type: mechanism
status: draft
prerequisites: []
related: [mcp/1_permission-namespacing, decisions/0_mcp-trust-boundary]
last_reviewed: 2026-08-06
checked_against_version: null
---

# MCP:Transport 類型與設定位置

## 是什麼

MCP(Model Context Protocol)是 Claude Code 動態擴充工具集的機制——透過連接一個 MCP server,Claude 可以取得原本不存在的工具(例如連接資料庫、GitHub API、Google Drive),見既有 `tools/0_concept.md:47` 的一句話定義。本篇要補的是這句話背後的實際組態機制。

**設定共用範圍**:vault 既有 `workflows/3_study-plan.md:65` 記載「MCP settings apply uniformly across CLI, IDE, and Desktop via the same settings tree」——意即同一份 MCP server 設定,不論你在終端機、IDE 擴充套件、還是桌面版用 Claude Code,吃的是同一套設定,不需要分別配置三次。

**斷線重連**:vault 既有 `slash-cmd/cmd.md` 記載 `/mcp reconnect <server>` 指令,可在某個已連線的 server 中途斷線時單獨重連它,不需要重開整個對話框。

> [VERIFY]: 以下內容為根據 MCP 協議一般知識的推論,**vault 內目前沒有任何一篇筆記記載過這些細節**,均未在本 session 查證,是本篇信心最低的部分:
> - Transport 類型:stdio(本機子行程,透過標準輸入輸出通訊)vs SSE/HTTP(遠端服務,透過網路連線)——兩者存在與否、確切命名、選型邏輯均待確認。
> - Server 定義的實際存放位置:是否確實是 `.mcp.json`,還是整合進 `settings.json` 底下的某個區塊,或兩者並存(例如 `.mcp.json` 給 server 清單、`settings.json` 給對應的權限)。

## 選用判準

這篇談的是「MCP server 定義在哪、怎麼連」的機制本身,不是「該不該裝這個 server」——後者是 `decisions/0_mcp-trust-boundary.md` 的範圍。本篇內部唯一可能有的選用判準是 transport 類型的選擇,但因上方 VERIFY 標記的緣故,此節暫不展開,待查證後補。

## Context 成本

> [VERIFY]: 一個 MCP server 提供的工具定義,是否會像內建工具一樣佔用 system prompt 的固定前綴(進而影響 `context-and-cost/0_prompt-cache-invalidation.md` 提到的 cache 失效風險)——這是本篇與該篇共同留下、尚未驗證的交集問題,不在此重複展開。連線的 server 數量與工具數量是否有上限或建議值,同樣未查證。

## 失效模式

**症狀**:`/mcp reconnect` 需要用到——即某個 server 連線中途斷掉。

**根本原因**:未知,vault 目前沒有記載常見的斷線原因(網路問題?server process 本身崩潰?權限被收回?)。

**Debug 路徑**:`/mcp reconnect <server>` 是已知的復原手段,但診斷「為什麼斷線」本身目前沒有已知方法可寫。

> [VERIFY]: 斷線的常見成因與更完整的診斷路徑待查證。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- MCP 官方文件(URL 待查證)
- 既有筆記:`tools/0_concept.md:47`、`workflows/3_study-plan.md:65`、`slash-cmd/cmd.md`(`/mcp reconnect`)

> [VERIFY]: References 裡官方文件確切 URL 未查證,不可捏造連結。本篇是目前 vault 對 MCP 覆蓋最單薄的一個主題,建議實際連一次真實 MCP server 後大幅補寫。
