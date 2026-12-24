---
title: Static routing 與 agentic routing
aliases: [static vs agentic, static router, agentic router]
tags: [rag, routing, agent]
created: 2026-08-10
related: ["[[00-to-02-summary]]"]
---

### Question
```用add_conditional_edges，去根據llm的result 去route，是agentic router 還是static router```

---
### Answer
**Static router。** `add_conditional_edges` 決定的是「decision 怎麼做」，不是「誰控制 flow」——這兩件事常被混在一起。

---
## 兩個正交的軸

| | 決策方式（how） | 控制權（who） |
|---|---|---|
| 選項 | rule-based（keyword / metadata / regex）→ embedding similarity → LLM classification | static graph（開發者預先定義拓撲） vs agentic loop（LLM 自行決定軌跡） |

你這個做法是 **決策方式 = LLM-based，控制權 = static**。

判準很簡單：`add_conditional_edges` 的 destination set 在 **compile time 就固定了**。LLM 只是在你預先列好的 `{"vectorstore", "web_search", "direct_answer"}` 裡挑一個 label,挑完就沿著你畫好的邊走下去。LLM 沒有能力發明一條你沒定義的路徑,也不能決定要跑幾輪。它是一個**被呼叫的 classifier**,不是 driver。

Anthropic 的 *Building Effective Agents* 分類法裡,這個 pattern 直接歸在 **workflow**(Routing workflow)而非 agent——workflow 是 LLM 被編排在預定路徑中,agent 是 LLM 自行主導流程與工具使用。

---
## 一個容易踩的陷阱

LangGraph 的 ReAct agent **也是用 `add_conditional_edges` 實作的**(`tools_condition`)。所以「有沒有用 conditional edges」完全無法區分 static 或 agentic。真正的分界是:

- **有沒有 cycle**——邊會不會繞回 LLM node
- **步數是否 unbounded**——是 1 次分流,還是 LLM 決定跑到滿意為止
- **LLM 是否持有 trajectory 狀態**——它看得到自己上一輪的結果並據此改變下一步嗎

單向、一次性、有限 destination = static。回圈、步數不定、self-correction = agentic。

---
## 什麼情況才算 agentic router

```text
LLM ─→ tool_call ─→ result ─┐
 ↑                          │
 └──────────────────────────┘   ← 這條 back edge 才是關鍵
```

例如:retrieve 完發現 relevance 不足 → 自行 rewrite query → 再 retrieve → 還是不行 → 改走 web search。Corrective RAG(CRAG)、Self-RAG 屬於這一類。注意它們仍然用 `add_conditional_edges`,差別在於有 back edge 且迴圈次數由 LLM 的判斷結果決定。

---
## 對 AsistAi 的實務意涵

Static router 正是你 production 該要的,因為它保住三件事:

- **Latency 有上界**——一次 classification call,可預測。Agentic router 的 p99 是災難
- **可測**——query → expected branch 的 golden set 可以直接算 accuracy / confusion matrix。Agentic 的軌跡沒有單一 ground truth,evaluation 成本高一個數量級
- **Cost 有界**——不會出現某個 query 燒掉 8 輪 LLM call
