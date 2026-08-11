---
type: mechanism
status: draft
prerequisites: [plugins/1_plugin-anatomy]
related: []
last_reviewed: 2026-08-06
checked_against_version: null
---

# Plugin Marketplace 與生命週期管理

## 是什麼

依既有 `slash-cmd/cmd.md` 的真實記載,`/plugin <subcommand>` 指令直接操作 plugin:

```
/plugin list                                    # 列出已安裝的 plugin
/plugin install skill-creator@claude-plugins-official   # 從 marketplace 安裝
/plugin enable <name>
/plugin disable <name>
```

`install` 的定址語法是 `<plugin-name>@<marketplace-name>`——先指定要裝哪個 plugin,再指定從哪個 marketplace 來源取得。

**Vault 內部的一個不一致**:`claude-code-progress.md` 的審計提到還有 `/plugin marketplace add` 這個子指令(用來註冊一個新的 marketplace 來源),但 `slash-cmd/cmd.md` 現有的 `/plugin` 條目只列了 `list`/`install`/`enable`/`disable` 四個子指令,沒有列出 `marketplace add`。

> [VERIFY]: `/plugin marketplace add` 是否真的存在、確切語法為何,`slash-cmd/cmd.md` 未記載,`claude-code-progress.md` 僅提及但未展開,兩份既有筆記本身就對不上,本 session 未能親自查證何者正確或是否兩者都對(例如 `marketplace add` 存在但漏收進 `slash-cmd/cmd.md` 的表格)。

## 選用判準

這篇談的是「怎麼發布/安裝」,不是「plugin 裡面長什麼樣」(見 `plugins/1_plugin-anatomy.md`)。子指令的選用很直觀:`list` 查現況、`install` 新增、`enable`/`disable` 切換啟用而不移除——四者對應的是明確不同的操作意圖,不需要額外的判準表。

## Context 成本

Plugin 的啟用/停用狀態本身是 client 端的設定狀態,不直接對應到 context 用量——真正的 context 成本來自它打包的個別組件(見 `plugins/1_plugin-anatomy.md` 的 Context 成本段落),`disable` 一個 plugin 應該等同於讓它打包的 skills/hooks 全部失效,回到未安裝的狀態。

> [VERIFY]: `disable`(停用但不移除)與完全未安裝之間,在 context 載入行為上是否真的完全等價,未查證。

## 失效模式

**症狀**:同一個 plugin 名稱,在不同 marketplace 上可能有不同來源、不同版本,`install` 時裝到不是你預期的那個版本。

**根本原因**:定址語法 `<plugin-name>@<marketplace-name>` 若省略 marketplace 部分,行為未知(是報錯要求指定,還是有預設 marketplace)。

**Debug 路徑**:安裝時盡量明確帶上完整的 `@marketplace` 部分,並用 `/plugin list` 確認安裝後的來源與版本是否符合預期。

> [VERIFY]: 省略 `@marketplace` 時的實際行為,以及版本 pin 語法(是否能指定特定版本號而非永遠拿最新版)均未查證——這是 gap-analysis 原本列出的「版本 pin」項目,本篇未能給出確定答案。

## 我什麼時候會用它,什麼時候不會
> TODO: 填寫後才可將 status 改為 solid

## 我實際跑出來的觀察
> TODO: 填寫後才可將 status 改為 solid

## 未解問題
> TODO: 填寫後才可將 status 改為 solid

## References
- 既有筆記:`slash-cmd/cmd.md`(`/plugin` 子指令與範例)、`claude-code-progress.md`(`/plugin marketplace add` 的唯一出處)
- `plugins/1_plugin-anatomy.md`

> [VERIFY]: Marketplace 官方文件確切 URL 未查證,不可捏造連結。
