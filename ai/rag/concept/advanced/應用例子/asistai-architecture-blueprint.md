---
title: AsistAi 架構藍圖 — 把 Concept Map 落到 NotebookLM-style 應用
aliases: [AsistAi blueprint, NotebookLM-style architecture]
tags: [rag, architecture, asistai]
created: 2026-08-03
related: ["[[應用心得]]"]
---

# AsistAi 架構藍圖 — 把 Concept Map 落到 NotebookLM-style 應用

> **核心命題**：概念不是平均套用的。**產品形態決定了哪些概念是核心、哪些是雜訊。**
> 這份文件回答：在 NotebookLM 這種形態下，concept map 的 100 多個概念該如何取捨、擺在哪裡、按什麼順序做。

---
## 目錄

1. [先定義產品，再談技術](#1-先定義產品再談技術)
2. [產品特性 → 系統含義](#2-產品特性--系統含義)
3. [概念的重新排序](#3-概念的重新排序關鍵)
4. [完整架構圖](#4-完整架構圖)
5. [資料模型](#5-資料模型)
6. [模組結構](#6-模組結構)
7. [四階段實作藍圖](#7-四階段實作藍圖)
8. [關鍵取捨決策](#8-關鍵取捨決策)
9. [這個形態下不要做的事](#9-這個形態下不要做的事)

---
# 1. 先定義產品，再談技術

## NotebookLM 的核心使用者旅程

```text
建立 notebook
   ↓
上傳來源（PDF / 網頁 / 純文字 / 影片字幕），通常 5–50 份
   ↓
系統自動生成：摘要、關鍵主題、建議問題
   ↓
使用者提問 → 得到「每一句都有引用」的答案
   ↓
一鍵生成衍生物：FAQ、學習指南、時間軸、簡報大綱
   ↓
把答案存成筆記，繼續累積
```

---
## 從旅程反推出的四個硬需求

| # | 需求 | 為什麼是硬需求 |
|---|---|---|
| **A** | **嚴格 grounding** | 產品承諾是「只根據你的來源回答」。答了來源以外的東西 = 產品定位崩壞 |
| **B** | **可驗證引用** | 使用者信任的唯一機制。點擊引用要能跳到原文那一段 |
| **C** | **全域操作是一等公民** | 「摘要」「FAQ」「學習指南」是產品功能，不是邊緣案例 |
| **D** | **上傳到可用的延遲** | 使用者盯著進度條。Ingestion 延遲是 UX 指標，不是後台指標 |

**這四點就是你的技術決策的憲法。** 任何技術選擇都要回答：它服務哪一個？

---
# 2. 產品特性 → 系統含義

| 產品特性 | 系統含義 | 影響的層 |
|---|---|---|
| **每個 notebook 語料很小（5–50 份）** | ⭐ ANN 調校幾乎無意義，暴力搜尋就夠。**Recall 是容易的，Precision 與 grounding 才是難題** | Layer 0 大幅降級 |
| **語料是使用者自己上傳的** | 領域不可預測 → 通用 embedding + hybrid 必要；不可能為語料 fine-tune | Layer 8 降級 |
| **來源異質（PDF/網頁/字幕）** | 解析層是最大的品質變數 | Layer 1.1 升級 |
| **全域操作是產品功能** | Summary index 不是優化，是**基礎設施** | Layer 2.5 大幅升級 |
| **引用是信任機制** | Span-level citation 是 P0 | Layer 3 大幅升級 |
| **只能用來源回答** | 拒答能力是產品特性，不是防禦措施 | Layer 3 升級 |
| **多輪對話** | Query resolution 必須有 | Layer 2.1 升級 |
| **B2C 多租戶** | 隔離必須確定性；成本敏感 | Layer 6/7 |
| **上傳等待可見** | Ingestion 延遲要優化，且要可觀測進度 | Layer 6 升級 |
| **notebook 是使用者的私有空間** | Injection 風險較低（自己害自己），但**分享功能一開就變高風險** | Layer 7 中等 |

---
# 3. 概念的重新排序（關鍵）

這是這份文件最重要的一節。**同樣的 concept map，在不同產品形態下優先級完全不同。**

---
## ⬆️ 升級為核心（在通用 RAG 中只是「重要」）

| 概念 | 原優先 | 在此形態 | 原因 |
|---|---|---|---|
| **Document summary index** | ★★ | **★★★★** | 「摘要這個 notebook」是產品的第一功能。沒有它整個產品站不住 |
| **Span-level citation** | ★★★ | **★★★★** | 引用是產品的信任機制。無引用 = 無產品 |
| **Faithfulness 驗證** | ★★★ | **★★★★** | 「只根據來源回答」是產品承諾 |
| **拒答機制** | ★★★ | **★★★★** | 來源沒提到就必須說沒提到 |
| **文件解析品質** | ★★★ | **★★★★** | 使用者上傳什麼你都要能處理，解析爛 = 全鏈路爛 |
| **Routing（GLOBAL 分支）** | ★★★ | **★★★★** | 全域 vs 局部問題的分流是產品的骨架 |
| **Parent-child 檢索** | ★★★ | **★★★★** | 小 chunk 精準定位（引用）+ 大 chunk 完整語境（生成），**同時解決 B 和答案品質** |
| **Ingestion 延遲與進度** | ★★ | **★★★★** | 使用者可見 |

---
## ⬇️ 降級（在通用 RAG 中很重要，這裡不是）

| 概念 | 原優先 | 在此形態 | 原因 |
|---|---|---|---|
| **ANN 參數調校（HNSW）** | ★★ | ★ | 每個 notebook 幾百到幾千個 chunk，暴力搜尋延遲 < 50ms |
| **向量 DB 分片/擴展** | ★★ | ★ | 瓶頸不在單一 collection 大小，在 collection 數量 |
| **Embedding fine-tuning** | ★★ | — | 語料不可預測，沒有固定領域可 fine-tune |
| **GraphRAG** | ★★ | ★ | 語料太小，建圖成本高於收益 |
| **複雜的 multi-hop agentic** | ★★ | ★ | 5–50 份文件，多數「跨文件」問題可用擴大 k + 好的 rerank 解決 |
| **Semantic cache** | ★★ | ★ | 每個 notebook 私有，跨使用者命中率極低 |

---
## 保持不變

Eval（Layer 4）在任何形態下都是 `★★★★`。**產品形態不影響這一點。**

---
# 4. 完整架構圖

```text
┌───────────────────────── INGESTION（Celery，非同步） ─────────────────────────┐
│                                                                              │
│  上傳 → 型別偵測 → 解析器分派                                                  │
│           ├─ PDF（有文字層）→ layout-aware parser                             │
│           ├─ PDF（掃描）→ OCR                                                 │
│           ├─ 網頁 → readability 抽取                                          │
│           └─ 字幕/純文字 → 直通                                                │
│                    ↓                                                          │
│         正規化（統一成 markdown-ish + 位置資訊）  ← 保留 page/offset 供引用      │
│                    ↓                                                          │
│         SHA-256 去重                                                          │
│                    ↓                                                          │
│    ┌───────────────┴───────────────┐                                         │
│    ↓                               ↓                                         │
│  【文件級】                      【Chunk 級】                                   │
│  ├ 生成 summary                  ├ adaptive chunking（你已有）                 │
│  ├ 抽取 key topics               ├ parent-child 雙層切分                       │
│  ├ 生成建議問題                   ├ contextual retrieval 前綴                   │
│  └ 存入 document.summary         ├ 保留 char_offset / page                    │
│                                  └ embedding → ChromaDB                       │
│                    ↓                                                          │
│         進度事件推送（WebSocket/SSE）→ 前端進度條                                │
└──────────────────────────────────────────────────────────────────────────────┘

┌───────────────────────── QUERY（FastAPI + LangGraph） ───────────────────────┐
│                                                                              │
│  使用者提問                                                                    │
│      ↓                                                                        │
│  [Query Resolver]  對話歷史 → standalone query（啟發式先過濾）                  │
│      ↓                                                                        │
│  [Router]  cascade：規則 → embedding → LLM                                    │
│      ↓                                                                        │
│  ┌───────┬──────────┬──────────┬──────────┬─────────┐                        │
│  │LOOKUP │  GLOBAL  │ METADATA │ MULTI_HOP│ REFUSE  │                        │
│  ├───────┼──────────┼──────────┼──────────┼─────────┤                        │
│  │hybrid │讀 summary│參數化 SQL │decompose │固定回覆  │                        │
│  │ ↓RRF  │  index   │          │ + 迭代   │         │                        │
│  │ ↓rerank│ ↓map-   │          │          │         │                        │
│  │ ↓parent│  reduce │          │          │         │                        │
│  └───┬───┴────┬─────┴────┬─────┴────┬─────┴────┬────┘                        │
│      └────────┴──────────┴──────────┴──────────┘                             │
│                    ↓                                                          │
│      [Post-retrieval Gate]  分數過低 → rewrite 重試 or 拒答  ← CRAG 精神        │
│                    ↓                                                          │
│      [Context Assembly]  去重、排序（高分放頭尾）、標記 chunk id                 │
│                    ↓                                                          │
│      [Generation]  強制引用格式 [^chunk_id]，streaming                         │
│                    ↓                                                          │
│      [Citation Resolver]  chunk_id → document + page + char_offset            │
│                    ↓                                                          │
│      [Faithfulness Check]（非同步，不阻塞回應）                                 │
│                    ↓                                                          │
│      持久化（Celery）+ trace 記錄                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

---
## 三個架構決策的理由

**① Ingestion 同時產出文件級與 chunk 級產物**
文件摘要必須在 ingestion 就生成，不能查詢時才算——那樣「摘要這個 notebook」要等 30 秒。這是需求 C 與 D 的交集。

**② Parent-child 是這個產品的核心資料結構**
```text
child chunk（~300 token）→ 用來檢索 + 精確引用定位
parent chunk（~1500 token）→ 用來生成，提供完整語境
```
一個結構同時解決引用精度與答案品質，這是這個形態下投入產出比最高的設計。

**③ Faithfulness check 非同步**
同步做會讓延遲翻倍。改成回應後背景執行，結果寫進 trace 供離線分析與品質監控。

---
# 5. 資料模型

```python
# ── 租戶與容器 ────────────────────────────
class Notebook(Base):                      # = NotebookLM 的 notebook
    id, user_id, title, created_at
    # ChromaDB collection = user_{user_id}, filter by notebook_id

# ── 文件級 ────────────────────────────────
class Document(Base):
    id, notebook_id, filename, source_type   # pdf/web/text/transcript
    content_hash                             # SHA-256 去重
    status                                   # pending/parsing/chunking/embedding/ready/failed
    progress                                 # 0-100，供前端進度條
    error_message

    # 文件級產物（GLOBAL 路徑的基礎）
    summary                                  # 預生成摘要
    key_topics          # JSONB
    suggested_questions # JSONB
    summary_version                          # 摘要 prompt 版本
    summary_source_hash                      # 對應的內容 hash → 判斷是否需重算

    page_count, char_count, parsed_at

# ── Chunk 級（雙層）─────────────────────────
class DocumentChunk(Base):
    id, document_id, notebook_id
    parent_id                                # None = parent chunk
    level                                    # 'parent' | 'child'
    content
    # 引用定位（★核心）
    page_number, char_start, char_end
    # 檢索用
    embedding_version                        # 換模型時的遷移依據
    contextual_prefix                        # contextual retrieval 加的脈絡句
    token_count
    metadata          # JSONB: section, heading path, lang

# ── 對話 ─────────────────────────────────
class Conversation(Base):
    id, notebook_id, title

class Message(Base):
    id, conversation_id, role, content
    # 可觀測性（★）
    route, route_confidence, router_version
    retrieved_chunk_ids   # JSONB
    citations             # JSONB: [{text_span, chunk_id, page, offset}]
    faithfulness_score    # 非同步回填
    latency_breakdown     # JSONB: {router: 45, retrieval: 210, generation: 1800}
    cost_usd

# ── 使用者筆記 ────────────────────────────
class Note(Base):
    id, notebook_id, content, source_message_id
```

---
## 三個容易漏掉的欄位

| 欄位 | 為什麼必要 |
|---|---|
| `char_start` / `char_end` | 沒有它，引用只能到 chunk 級，無法在原文高亮。這是需求 B 的實作基礎 |
| `embedding_version` | 沒有它，換 embedding model 就只能停機重建全部 |
| `summary_source_hash` | 沒有它，文件更新後摘要會靜默過期 |

---
# 6. 模組結構

```text
src/
├── ingestion/
│   ├── parsers/
│   │   ├── base.py              # BaseParser(ABC)
│   │   ├── pdf_text.py          # 有文字層
│   │   ├── pdf_ocr.py           # 掃描件
│   │   ├── web.py
│   │   └── dispatcher.py        # 型別偵測 → 選 parser
│   ├── normalizer.py            # 統一格式 + 保留位置資訊
│   ├── chunking/
│   │   ├── base.py
│   │   ├── adaptive.py          # ← 你已有的 adaptive_splitter
│   │   └── parent_child.py      # 雙層切分
│   ├── enrichment/
│   │   ├── contextual.py        # contextual retrieval 前綴
│   │   └── metadata.py
│   └── document_level.py        # summary / topics / suggested questions
│
├── retrieval/
│   ├── base.py                  # BaseRetriever(ABC)
│   ├── dense.py
│   ├── sparse.py                # BM25
│   ├── hybrid.py                # RRF fusion
│   ├── rerank/
│   │   ├── base.py
│   │   ├── cross_encoder.py
│   │   └── noop.py              # ← ablation 用，關鍵
│   └── parent_expansion.py      # child hit → 取回 parent
│
├── routing/
│   ├── base.py                  # BaseRouter(ABC)
│   ├── rule.py
│   ├── embedding.py
│   ├── llm.py
│   ├── cascade.py
│   └── noop.py                  # ← ablation 用
│
├── generation/
│   ├── context_builder.py       # 去重、排序、標記
│   ├── prompts/
│   ├── citation.py              # 解析 [^id] → 定位到 page/offset
│   └── faithfulness.py          # 非同步驗證
│
├── graph/
│   ├── state.py
│   ├── nodes/
│   │   ├── resolve.py
│   │   ├── route.py
│   │   ├── lookup.py
│   │   ├── global_summary.py
│   │   ├── metadata_sql.py
│   │   ├── multi_hop.py         # subgraph
│   │   └── refuse.py
│   └── builder.py               # 依 config 組裝
│
├── config.py                    # ← 所有 ablation 開關集中在這
└── observability/
    └── trace.py

evals/
├── datasets/
│   ├── golden_set.jsonl         # query + expected_route + gt_chunks + reference
│   └── injection_payloads.jsonl
├── metrics/
│   ├── retrieval.py             # recall@k, MRR, NDCG
│   ├── generation.py            # faithfulness, citation precision
│   └── routing.py               # accuracy, confusion matrix
├── run_eval.py                  # 吃 config，吐 metrics
└── results.db                   # config_hash → metrics 歷史
```

---
## 一個 config 控制全部

```python
@dataclass
class PipelineConfig:
    # ingestion
    chunking: str = "adaptive"          # fixed | recursive | adaptive
    use_parent_child: bool = True
    parent_size: int = 1500
    child_size: int = 300
    use_contextual_prefix: bool = True

    # retrieval
    dense_k: int = 30
    use_bm25: bool = True
    fusion: str = "rrf"                 # none | rrf | weighted
    reranker: str | None = "bge-m3"
    rerank_top_n: int = 5
    expand_to_parent: bool = True

    # routing
    router: str = "cascade"             # noop | rule | embedding | llm | cascade
    route_confidence_threshold: float = 0.70

    # generation
    context_order: str = "score_edges"  # naive | score_edges
    require_citations: bool = True
    post_retrieval_gate: bool = True
    gate_threshold: float = 0.35
```

**每個實驗 = 改一個欄位 → 跑 `run_eval.py` → 記 delta。**
`noop` 實作讓「關掉某元件」與「開啟」走同一條程式碼路徑，實驗不會被 `if x is not None` 汙染。

---
# 7. 四階段實作藍圖

## Phase 0 — 測量地基（2 週）★不可跳過

**做什麼**
- 準備 3 個測試 notebook：純中文、純英文、中英混合 + 含表格 PDF
- 每個 notebook 寫 30 條 query（共 90 條），標註 `expected_route` + `gt_chunks` + `reference`
- 刻意加入：全域問題、metadata 問題、無答案問題、跨 chunk 邊界問題、多跳問題
- 實作 `run_eval.py`，分開量 retrieval / generation / routing

**用到的概念**：Layer 4 全部

**驗收**：跑一次 baseline RAG，能產出一張表說明「哪一類問題答錯、佔比多少」

**這階段最容易被跳過，跳過的代價是後面所有工作都無法歸因。**

---
## Phase 1 — 產品核心（4 週）

這階段直接對應四個硬需求。

---
### 1a. 解析與 ingestion（需求 D）
```text
概念：型別偵測、layout-aware parsing、正規化保留位置資訊、進度事件
產出：上傳 20MB PDF < 60s ready，前端有真實進度
```
⚠️ 正規化時**必須保留 page/char offset**，否則後面引用做不出來，要回頭重做。

---
### 1b. Parent-child chunking（需求 B + 品質）
```text
概念：parent-child、adaptive chunking（已有）、contextual retrieval
產出：child 用於檢索與引用定位，parent 用於生成
```

---
### 1c. Summary index（需求 C）
```text
概念：document summary index、map-reduce
產出：ingestion 時生成 summary/topics/questions，存 DB
      「摘要這個 notebook」延遲 < 3s
```

---
### 1d. Citation pipeline（需求 B）
```text
概念：span-level citation、citation resolver
產出：答案每句帶 [^chunk_id]，前端可跳轉到原文高亮
```

---
### 1e. 拒答（需求 A）
```text
概念：abstention、post-retrieval gate
產出：無答案問題的拒答率 > 90%
```

**驗收**：四個硬需求各有一個可量測的數字

---
## Phase 2 — 檢索品質（3 週）

```text
BM25 接入 → RRF 融合 → cross-encoder rerank → parent expansion
    → (k, n) 網格掃描 → contextual prefix 的 A/B
```

**概念**：Layer 2.2 / 2.4

**驗收**：recall@5 相對 Phase 1 提升 > 20%，且每項提升有獨立數據歸因

**這階段的紀律**：一次只改一個 config 欄位。你會發現某些技術的 delta 小到不值得它的延遲成本——那就砍掉。

---
## Phase 3 — Routing 與對話（3 週）

```text
Query resolver（對話歷史）→ cascade router → 各分支實作
    → routing status 事件（streaming 透明度）
```

**概念**：routing 筆記全部

**驗收**：router accuracy > 85%，confusion matrix 無單一格 > 10%

---
## Phase 4 — Production 與安全（4 週）

```text
延遲預算拆解 → embedding 快取 → 完整 trace → 增量索引
    → embedding 版本遷移演練 → injection 自我測試 → ACL（若有分享功能）
```

**概念**：Layer 6 + Layer 7

**驗收**：
- p95 < 3s，且能說出每個階段佔多少 ms
- 能在不停機下換 embedding model（實際演練一次）
- 自己寫的 10 個 injection payload 全部無效

---
# 8. 關鍵取捨決策

| 決策點 | 選項 | 在此形態的建議 | 理由 |
|---|---|---|---|
| **Collection 策略** | per-user vs per-notebook vs 單一 | **per-user + notebook_id filter**（你現在的做法） | Notebook 數量可能很多，per-notebook 會產生大量小 collection，管理成本高 |
| **Chunk 大小** | — | child 250–400 / parent 1200–1800 token | Child 要小到能精確引用，parent 要大到有完整語境 |
| **摘要生成時機** | ingestion vs 查詢時 | **Ingestion** | 查詢時生成延遲不可接受（需求 C+D） |
| **Faithfulness 檢查** | 同步 vs 非同步 | **非同步** | 同步延遲翻倍；用於監控而非攔截 |
| **Router 實作** | LLM vs embedding | **先 LLM 驗證 taxonomy，再換 cascade** | 冷啟動速度 vs 最終延遲 |
| **Rerank** | 開 vs 關 | **量了再決定** | 小語料下 recall@30 可能已經很高，rerank 的 delta 可能不值 200ms |
| **多跳處理** | agentic vs 擴大 k | **先試擴大 k + rerank** | 5–50 份文件，多數跨文件問題不需要真正的迭代 |
| **Metadata 查詢** | text-to-SQL vs 參數化 | **參數化** | 多租戶安全 > 彈性 |
| **Embedding model** | 本地 vs API | **多語言 API 模型起步** | 語料含中英混合，本地小模型的多語言能力通常不足 |

---
# 9. 這個形態下不要做的事

| ❌ 不要做 | 為什麼 |
|---|---|
| **調 HNSW 參數** | 每個 notebook 幾百到幾千 chunk，暴力搜尋 < 50ms。花時間在這裡是純浪費 |
| **建 GraphRAG** | 語料太小，建圖成本遠高於收益。除非未來支援跨 notebook 查詢 |
| **Fine-tune embedding** | 使用者上傳什麼你不知道，沒有固定領域可 fine-tune |
| **Semantic cache** | Notebook 私有，跨使用者命中率接近零 |
| **一開始就做 multi-agent** | 這個形態的問題複雜度撐不起來 |
| **text-to-SQL** | 多租戶下的安全風險換不到對等價值 |
| **同時做完所有 Phase 1 子項** | 1a 的位置資訊保留是 1d 的前提，順序不能亂 |

---
## 最後：一句話的落地邏輯

> **產品的四個硬需求（grounding、citation、全域操作、ingestion 延遲）決定了哪些概念升級為核心。**
>
> 把 concept map 當成零件目錄，不是待辦清單。
> 每加一個零件，先問：**它服務哪個硬需求？delta 是多少？值不值那個延遲？**
>
> 答不出來的零件，不要裝上去。
