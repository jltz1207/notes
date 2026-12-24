---
title: Website Generator 專案
aliases: [website generator, 網站產生器]
tags: [langgraph, agent, project, map-reduce, human-in-the-loop, rag]
created: 2026-08-17
related: ["[[02-dynamic-breakpoints]]", "[[02-map-reduce]]"]
updated: 2026-10-28
---
# Website Generator 專案

用到的 pattern：human-in-the-loop（<u>Section 1</u>）、Map-Reduce（<u>Section 2</u>）、parallel branch（<u>Section 3</u>）、conditional edge（<u>Section 5</u>）。

---
## 1. 規劃階段（「Architect」）

不要直接跳去寫 code，第一個 node 應該是 **Architect**。

- **Node：`analyze_requirements`**
  - 拿 user 的需求細節，拆成一份 `SiteMap`（Home、About、Contact）和一份 `DesignSystem`（顏色、字型、版面風格）。
- **Node：`human_review`（Interrupt）**
  - 網站是高度視覺化的東西，graph 應該在這裡停下來。
  - 你審核提出的結構並「Approve」，AI 才開始花 token 產生 10 頁的 HTML。
  - 做法見 [02-dynamic-breakpoints.md](../agent/07-human-in-the-loop/02-dynamic-breakpoints.md)。

---
## 2. 執行階段（Map-Reduce）

sitemap 核准後，用 **`Send()` API** 產生平行的 developer。

- **Sub-graph：`page_developer`**
  - **角色 1：Coder**。替某一頁（例如「Services」頁）產生 HTML / JSX 和 CSS。
  - **角色 2：Critic（專家）**。檢查 code 有沒有壞掉的 tag、無障礙（WCAG），並確認符合 Architect 定的 `DesignSystem`。
  - **邏輯**：兩者 loop，直到 code 有效為止。

![軟體開發生命週期（Software Development Life Cycle）示意圖：1 Planning → 2 Analysis → 3 Design → 4 Implementation → 5 Testing & Integration → 6 Maintenance，六個階段繞成一圈（圖片來源：Shutterstock）](images/software-development-life-cycle.png)

- `Send()` 的用法見 [02-map-reduce.md](../agent/08-subgraph-and-parallel/02-map-reduce.md)。

---
## 3. 素材階段（平行 tools）

頁面在建的同時，可以跑另一條分支處理素材。

- **Node：`generate_assets`**
  - 依需求用 tools 產生 placeholder 圖片、favicon 或自訂 SVG icon。

---
## 4. 整合階段（「DevOps」node）

- **Node：`assemble_site`（Reduce）**
  - 收集所有 `page_developer` sub-graph 產生的 HTML / CSS 檔。
  - 確認頁面之間的導覽連結真的能用（routing）。
  - 把產生的素材放進正確的資料夾。

---
## 5. 最後打磨（「QA Tester」）

- **Node：`quality_assurance`**
  - 對「完整版本」做最後檢查。
  - 有連結壞掉時，用 **Conditional Edge** 把專案送回 `assemble_site` node 修正。

---
## 6. 建議的 State Schema

state 需要追蹤產生出來的網站的「檔案系統」：

```python
class WebsiteState(TypedDict):
    requirements: str
    sitemap: List[str] # ["index.html", "about.html"]
    design_system: dict # {"primary_color": "#3498db", ...}
    files: Annotated[dict, operator.merge] # {"index.html": "<html>...</html>"}
    assets: List[str] # List of image URLs
    is_valid: bool
```

---
### 6.1 為什麼比「單一 prompt」好

1. **一致性**：`design_system` 放在 Parent State 裡，「About」頁和「Home」頁看起來才會真的像同一家公司。
2. **可擴展**：user 要 20 頁的網站時，**Map-Reduce** pattern 平行產生 20 個 sub-graph 就輕鬆處理。
3. **Debug**：「Contact」頁失敗時，不用重新產生整個網站，只要重跑那一條 sub-graph 分支。

---
## 7. 在 Website Generator 裡用 RAG 的 3 種策略

### 7.1 Component Library RAG（「UI 專家」）

不讓 AI 猜怎麼寫 CSS 或元件，而是把特定 library（例如 Tailwind CSS、Bootstrap 或你自己的 UI kit）index 進 Vector DB（例如 Pinecone、Chroma 或 Milvus）。

- **好處**：agent 要做一個「Pricing Table」時，去 Vector DB 查「Tailwind pricing table examples」。
- **可以寫在 CV 上的技能**：「Implementation of Contextual RAG for UI/UX consistency.」

---
### 7.2 Boilerplate 與 Template 檢索

從頭寫 `package.json`、`Dockerfile` 或標準 `index.html` 是浪費 token。

- **設計**：用 RAG 依 user 的 tech stack（例如「Next.js + TypeScript」）拉出最相關的 boilerplate code。
- **Agent 流程**：Architect node 判斷 stack → RAG 抓 boilerplate → Developer agent 修改它。

---
### 7.3 文件 Grounding

LLM 常常是用較舊的資料訓練的。

- 想讓 generator 用某個 framework 的最新版本（例如 Next.js 15 或最新的 LangGraph 功能）時，LLM 不會知道。
- **設計**：爬最新的文件，存進 Vector DB。
- **流程**：Developer Agent 寫 code 之前，先對最新文件做「Similarity Search」，確保沒用到 deprecated function。
