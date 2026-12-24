# AI 專案：索引

把 [agent/](../agent/README.md) 的概念組合起來的完整專案。

---
## 單檔專案

- [memory-agent.md](memory-agent.md) — Memory Agent：用 Trustcall 更新 profile、to-do list、instruction 三種 long-term memory
- [website-generator.md](website-generator.md) — Website Generator：human-in-the-loop 規劃、map-reduce 產生頁面、平行素材 tools、RAG 的 3 種用法

---
## claims-agent/

- [claims-agent/design-spec.md](claims-agent/design-spec.md) — 醫療保險理賠審核 agent 的 design spec（draft，還沒寫 code）：LLM 負責讀和找、程式負責算、人負責批

---
## research-assistant/

依序閱讀：
1. [research-assistant/01-project-design.md](research-assistant/01-project-design.md) — 整體設計、demo 流程、parent graph 實作
2. [research-assistant/02-generate-analysts-subgraph.md](research-assistant/02-generate-analysts-subgraph.md) — 用 structured output 一次產生多個 analyst，並讓人類審核
3. [research-assistant/03-conduct-interview-subgraph.md](research-assistant/03-conduct-interview-subgraph.md) — 每個 analyst 的訪談 subgraph：提問、平行搜尋、回答、寫 section
