---
title: 00–02 總結：為什麼要 Routing → 分幾類 → 怎麼判斷
aliases: [routing 00-02 summary]
tags: [rag, routing, summary]
created: 2026-08-07
related: ["[[static-vs-agentic]]"]
---

# 00–02 總結：為什麼要 Routing → 分幾類 → 怎麼判斷

> 涵蓋範圍：[00-foundations](../00-foundations/) · [01-taxonomy](../01-taxonomy/) · [02-implementation](../02-implementation/)
> 三者是同一條推導鏈：**00 證明「需要分類」是必然的 → 01 定義「分成哪幾類」→ 02 決定「用什麼方法判斷屬於哪類」。**

---
## 一、全局關係圖

```mermaid
flowchart LR
    subgraph F00["00 foundations · WHY"]
        A["標準 RAG 的 4 個隱含假設"] --> B["5 種 Crash<br/>(假設被違反)"]
        B --> C["每種 Crash 需要<br/>不同子系統"]
    end
    subgraph F01["01 taxonomy 分類 · WHAT"]
        D["5 正交維度<br/>定位任何 routing 系統"] --> E["Query Taxonomy<br/>LOOKUP/GLOBAL/METADATA/<br/>MULTI_HOP/OUT_OF_SCOPE"]
    end
    subgraph F02["02 implementation · HOW"]
        F["規則 → Embedding → LLM<br/>三層混合分類器"]
    end
    C -->|"子系統 = 路徑"| E
    E -->|"類別需要被判斷"| F
```

**一句話**：Routing 不是技巧選項，而是「承認問題有種類」之後的必然結果（00）；種類要以「下游處理路徑」而非語意來劃分（01）；判斷方法則沿「快、準、貴」三層漸進混合（02）。

---
## 二、00 Foundations：為什麼需要 Routing

### RAG 三層架構中 Routing 的位置

```mermaid
flowchart TB
    I["Ingestion<br/>載入→切分→嵌入→索引"] --> R
    subgraph R["Retrieval"]
        direction LR
        R1["★Routing★<br/>(最上游，決定走哪條路)"] --> R2["改寫"] --> R3["檢索"] --> R4["融合/重排"]
    end
    R --> G["Generation<br/>組裝→生成→引用→驗證"]
```

Routing 錯了不是分數掉一點，是**整題送錯子系統**，而且答案「看起來很正常」——這是它與 rerank/hybrid 等「路徑內優化」本質不同之處：

```mermaid
flowchart LR
    Q["Query"] --> Rt{"Routing<br/>系統層"}
    Rt -->|"走錯路徑"| X["答案品質 ↓80%<br/>且難以察覺"]
    Rt -->|"走對路徑"| P["Query Rewrite / Hybrid / Rerank<br/>（路徑內優化，做壞了只降 ~10%）"]
```

- 兩條路的代價差很多：路徑選錯，品質掉約 80%；路徑對了但優化做壞，只掉約 10%。
- 所以要先確認 routing 對，再去調 rewrite、hybrid、rerank。

---
### 標準 RAG 的假設與五種 Crash

`chunks = retriever.get_relevant_documents(query, k=5)` 隱含四個假設；每個假設被違反，就是一種 Crash，也對應一條必須存在的獨立路徑：

| # | 被違反的假設 | 場景例子 | 需要的路徑 |
|---|---|---|---|
| ① | 答案存在於語料中 | 「今天天氣如何」 | 拒答 |
| ② | 答案集中在少數 chunk | 「總結這份文件」 | 全域摘要 / map-reduce |
| ③ | 答案在文件內容裡 | 「我上週上傳了哪些檔案」 | SQL / metadata 查詢 |
| ④ | 語意相似度能找到答案 | 「型號 XR-2200」 | Hybrid（多為參數層，不必然需要 router） |
| ⑤ | 一次檢索就足夠 | 「A 的結論和 B 的數據矛盾嗎」 | 迭代檢索 / decomposition |

**判準**：若差異能用參數表達（如 k 值），就不需要 router；只有當答案必須走**不同路徑**時才需要。這五種 Crash 直接構成 01 taxonomy 的雛型。

---
## 三、01 Taxonomy：分成哪幾類

### 五個正交維度（定位任何 routing 系統）

```mermaid
%%{init: { 'theme': 'forest' }}%%
mindmap
  root((Routing<br/>五維度))
    決策時機
      Pre-retrieval（主流）
      Post-retrieval（CRAG，性價比最高）
      Iterative（Self-RAG／Agent）
    決策依據
      Logical（用什麼工具/資料源）
      Semantic（屬於什麼主題）
    決策次數 ★最重要
      Static 1次（80%+ 流量夠用）
      Agentic N次（僅留給真需要迭代的類別）
    輸出形態
      Single-label
      Multi-label
      Execution plan
    routing對象
      資料源
      索引
      Prompt
      Model（RouteLLM，省成本）
      Tool（Agent 本質）
```

**決策次數的判準（背下來）**：正確路徑能否從 query 本身決定？能 → static；必須先看到中間結果 → agentic。

---
### 落地的 Query Taxonomy（承接 00 的五種 Crash）

```mermaid
flowchart TD
    Q["使用者 Query"] --> Router{"Router"}
    Router -->|"答案在少數 chunk<br/>(default)"| LOOKUP["LOOKUP<br/>hybrid→rerank→生成+引用"]
    Router -->|"需涵蓋整份/整組文件"| GLOBAL["GLOBAL<br/>summary index / map-reduce"]
    Router -->|"問文件屬性,非內容"| METADATA["METADATA<br/>參數化 SQL"]
    Router -->|"需交叉比對,依賴前次結果"| MULTIHOP["MULTI_HOP<br/>decomposition + 迭代 (唯一 agentic)"]
    Router -->|"與知識庫無關"| OOS["OUT_OF_SCOPE<br/>零檢索,直接回覆"]
```

`FOLLOW_UP` **不是**一個類別——缺 context 無法分類，正確解法是在 router **前**加一層對話歷史處理，而非加類別。

---
### Taxonomy 設計原則

| 原則 | 說明 |
|---|---|
| 4–7 類 | 少於 4 通常不需要 router；多於 7 開始互相混淆 |
| 互斥 | 有重疊＝定義不清 |
| 可判定 | 三人獨立標註 50 條，一致率須 > 90% |
| 有下游差異 | 講不出「沒有它會怎樣」就合併 |
| 有 default | 通常是 `LOOKUP`，信心不足時退回 |

> **核心原則**：Router 準確率的上限由 taxonomy 品質決定，不是模型能力。分群依語意，但**分類要依處理路徑**——路徑相同的群必須合併。

---
## 四、02 Implementation：怎麼判斷屬於哪類

### 方法比較與演進路徑

| 方法 | 延遲 | 準確率 | 冷啟動 |
|---|---|---|---|
| 規則/關鍵字 | <1ms | 低–中 | ✅ |
| Embedding 相似度 | ~20ms | 中–高 | ✅ |
| LLM structured output | ~300–800ms | 高 | ✅ |
| Fine-tuned encoder | ~10ms | 最高 | ❌ 需大量標註 |

```mermaid
flowchart LR
    S1["LLM structured output<br/>(先驗證 taxonomy)"] -->|"累積 500+ 標註"| S2["Embedding routing<br/>(延遲 500ms→20ms)"]
    S2 -->|"流量夠大、taxonomy 穩定"| S3["Fine-tuned classifier<br/>(最終優化)"]
```

- 順序是由左到右：先用 LLM 驗證 taxonomy，有標註資料之後才換成更快的方法。
- 每一步都有前提：累積 500+ 標註才換 embedding；流量夠大、taxonomy 穩定才 fine-tune。

---
### 實務最佳解：三層混合 Router

```mermaid
flowchart TD
    Q["Query"] --> L1{"L1 規則 fast path<br/>~30% 命中, 低於 1ms"}
    L1 -->|"命中"| OUT1["回傳 route"]
    L1 -->|"未命中"| L2{"L2 Embedding 相似度<br/>~60% 命中, ~20ms"}
    L2 -->|"score ≥ 門檻(0.70)"| OUT2["回傳 route + score當confidence"]
    L2 -->|"低於門檻"| L3["L3 LLM structured output<br/>~10% 流量, ~500ms"]
    L3 --> OUT3["回傳 route + reasoning<br/>+ 順便抽取 filters"]
```

三層串接後平均延遲 ~70ms，同時保留 LLM 在困難案例上的準確率。

**三個關鍵細節**：
1. Embedding 用「範例 query」而非「類別名稱」去 embed；取 **max** 相似度而非 centroid（類別內多樣性會稀釋 centroid）。
2. 相似度分數本身就是可信的 confidence；**LLM 自報的 confidence 不可信**，需用 logprobs 或 embedding 相似度替代。
3. LLM router 判斷的同時可「順便」抽出 `date_range`／`doc_type` 等 metadata filters，幾乎零額外成本。

---
## 五、三份筆記如何串成一條產線

```mermaid
flowchart LR
    P1["00: 為什麼<br/>(假設會 Crash)"] --> P2["01: 分幾類<br/>(依 Crash 對應的路徑)"] --> P3["02: 怎麼判斷<br/>(規則→Embedding→LLM)"] --> P4["下游子系統<br/>(LOOKUP/GLOBAL/METADATA/...)"]
```

⬅ [回索引](../README.md)
