# Plugins

> **Note:** The source export this file was split from was truncated mid-sentence at the end (item 2, listing where project-level plugins live). The content below is everything that was captured, reformatted for readability — nothing was added or paraphrased.

## Basics

在 Claude Code 中，**插件 (Plugins)** 是將多種功能（如技能、鉤子、指令等）打包在一起的**版本化捆綁包 (Versioned Bundles)**。它們是跨團隊或透過公共市場分享可重用擴展功能的正規方式。

### 1. 插件可以包含的內容

一個插件可以作為單一安裝單位，同時封裝以下多個核心組件：

- **技能 (Skills)**：指令、腳本與輔助檔案的組合。
- **子代理人 (Subagents)**：具備獨立上下文與任務範圍的 Claude 會話。
- **斜槓指令 (Slash Commands)**：自定義的提示模板快捷鍵。
- **鉤子 (Hooks)**：攔截生命週期事件的 Shell 指令（如 `PreToolUse`）。
- **輸出風格 (Output Styles)**：自定義的回應格式與 Verbosity 設定。
- **MCP 伺服器定義**：與外部工具伺服器的連接配置。

---

### 2. 安裝與加載範圍

插件可以存在於不同的層級，其配置與加載邏輯如下：

- **使用者級 (User-level)**：位於 `~/.claude/plugins/`，適用於該使用者的所有專案。
- **專案級 (Project-level)**：位於 `...` — *source cuts off here*
