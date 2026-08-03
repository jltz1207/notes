# RAG Query Routing — 從零開始的完整筆記

> **定位**：這份筆記假設你已能寫出基本的 LangChain RAG，目標是把 routing 從「聽過的技術」變成「能設計、能實作、能評估、能在面試中講清楚」的能力。
>
> **讀法**：Part 0–2 建立心智模型（必讀）→ Part 3–4 動手實作 → Part 5 進階研究方向 → Part 6–8 工程化 → Part 10 學習路徑與練習。

---

## 目錄

- **Part 0** — [心智模型：Routing 在 RAG 全景中的位置](#part-0--心智模型)
- **Part 1** — [第一性原理：為什麼需要 Routing](#part-1--第一性原理)
- **Part 2** — [分類學：Routing 的五個座標維度](#part-2--分類學)
- **Part 3** — [Query Taxonomy 設計](#part-3--query-taxonomy-設計)
- **Part 4** — [實作方法：由淺入深](#part-4--實作方法)
- **Part 5** — [進階：Adaptive / Self-reflective RAG](#part-5--進階adaptive--self-reflective-rag)
- **Part 6** — [工程實作](#part-6--工程實作)
- **Part 7** — [評估](#part-7--評估)
- **Part 8** — [Production 考量](#part-8--production-考量)
- **Part 9** — [Anti-patterns](#part-9--anti-patterns)
- **Part 10** — [學習路徑與練習](#part-10--學習路徑與練習)
- **附錄** — [術語表 / 快速決策卡 / 論文清單](#附錄)

---

# Part 0 — 心智模型

## 0.1 RAG 的三層結構

```
┌─────────────────────────────────────────────────────┐
│  Ingestion    載入 → 切分 → 增強 → 嵌入 → 索引         
├─────────────────────────────────────────────────────┤
│  Retrieval    ★ROUTING★ → 改寫 → 檢索 → 融合 → 重排 
├─────────────────────────────────────────────────────┤
│  Generation   組裝 → 生成 → 引用 → 驗證               
└─────────────────────────────────────────────────────┘
```
### ingestion 指的是寫入路徑的整條流程:

- Loading:PDF、Word、HTML、網頁 → 原始文字
- Parsing / Cleaning:去頁首頁尾、處理表格、OCR、修掉 PDF loader 塞進來的怪空白
- Chunking:切塊(你的 adaptive splitter 就在這一層)
- Embedding:轉成向量
- Indexing:寫進 ChromaDB(帶 knowledge_base_id 等 metadata)以及 PostgreSQL 的 document / document_chunk
---
### **Routing 位於 Retrieval 層的最上游**，且是唯一一個「決定後續整條路徑」的元件。其他元件（rerank、fusion、rewrite）都只改善單一路徑上的品質；routing 改變的是**走哪條路**。

這個位置差異很重要：

- Rerank 做壞了 → 答案品質下降 10%
- Routing 做壞了 → 整個問題被送到錯誤的子系統，答案品質下降 80%，而且**看起來很正常**

## 0.2 一句話定義

> **Routing = 在檢索開始前（或過程中），判斷這個 query 屬於哪一類問題，並派往專門處理該類問題的路徑。**

## 0.3 為什麼這是 AI Engineer 的分水嶺技能

多數人學 RAG 的軌跡是：

```
會用 LangChain 拼出 RAG
    ↓
學會 chunking / embedding / rerank / hybrid（技術的累積）
    ↓
─────── 分水嶺 ───────
    ↓
知道「什麼情況該用什麼」（判斷的形成）
```

Routing 是分水嶺右邊的第一課，因為它**強迫你先定義問題的種類，才能談解法**。這正是系統設計思維與調參思維的差別。

面試時，「你會 rerank 嗎」和「你怎麼決定一個 query 該不該用 rerank」是兩個層級的問題。

## 0.4 一個關鍵區分

| | 參數調整 | Routing |
|---|---|---|
| 例子 | 「這類問題需要 k=20 而非 k=5」 | 「這類問題根本不該進 vector store」 |
| 本質 | 同一條路徑，不同參數 | 不同路徑 |
| 需要 router？ | ❌ | ✅ |

**若兩類問題的差異可以用參數表達，就不要做 router。** 這是最常見的過度設計來源。

---

# Part 1 — 第一性原理

## 1.1 標準 RAG 的隱含假設

寫下最基本的 RAG：

```python
chunks = retriever.get_relevant_documents(query, k=5)
answer = llm.invoke(prompt.format(context=chunks, question=query))
```

這五行程式碼隱含了四個假設：

1. **答案存在於語料中**
2. **答案集中在少數幾個 chunk 內**
3. **語意相似度能找到這些 chunk**
4. **一次檢索就足夠**

標準 RAG 的所有失敗，都可以歸因到其中某個假設被違反。

## 1.2 假設崩潰的五種形態

### 崩潰 ①：答案不在語料中
> 「今天天氣如何」

系統仍然會撈 5 個不相關的 chunk 並嘗試作答 → **幻覺**。
正確行為是拒答，但標準 RAG 沒有「拒答」這個選項。

### 崩潰 ②：答案不集中（全域性問題）
> 「總結這個 notebook」「這些文件的共同主題是什麼」

答案需要涵蓋整份或整組文件。top-5 撈到的是 5 個「與『總結』語意相近」的片段，本質上就是錯的。
**這是使用者最容易察覺、也最傷信任的失敗**——他以為系統讀完了全文。

### 崩潰 ③：答案不在文件內容裡（結構化問題）
> 「我上週上傳了哪些檔案」「這個知識庫有幾份文件」

答案在資料庫的 metadata 表，不在任何 chunk 裡。對文件內容做語意檢索，永遠答不對。

### 崩潰 ④：語意相似度失效
> 「型號 XR-2200 的規格」

BM25 能精準命中，dense embedding 對型號、代碼、專有名詞的區辨力很差。
→ 這個崩潰的解法是 hybrid search（參數層級），**不需要 router**。但若你的語料同時包含「大量代碼查詢」與「大量概念查詢」，讓兩者走不同檢索配置就是 routing。

### 崩潰 ⑤：一次檢索不夠
> 「A 文件的結論和 B 文件的數據有沒有矛盾」

必須先撈到 A、看到 A 說了什麼，才知道該用什麼 query 去撈 B。
單次檢索在原理上做不到。

## 1.3 推導出 Routing

把上面五種崩潰排在一起：

| 崩潰 | 被違反的假設 | 需要的路徑 |
|---|---|---|
| ① | 答案存在 | 拒答 |
| ② | 答案集中 | 全域摘要 / map-reduce |
| ③ | 答案在內容中 | SQL / metadata query |
| ④ | 語意可檢索 | Hybrid（多為參數層） |
| ⑤ | 單次足夠 | 迭代檢索 / decomposition |

**每一條「需要的路徑」都是一個獨立的子系統。** 而要把 query 派到正確的子系統，就必須先判斷它屬於哪一類——這就是 routing。

Routing 不是某個人發明的技巧，它是「承認問題有種類」之後的必然結果。

## 1.4 Routing 與其他技術的關係

**常見誤解：routing 是 rerank / hybrid 的替代品或升級版。**

不是。它們在不同的層級：

```
Routing        決定走哪條路徑          ← 系統層
   ↓
Query Rewrite  改善這條路徑的輸入      ← 路徑內
Hybrid/Fusion  改善這條路徑的召回      ← 路徑內
Rerank         改善這條路徑的精度      ← 路徑內
```

`LOOKUP` 路徑內部一樣要用 hybrid + rerank。Routing 沒有取代任何東西，它只是在它們之前多了一次分流。

---

# Part 2 — 分類學

Routing 在文獻與工業實作中有多種形態。用五個正交的座標維度來理解，比記憶名詞有效得多。

## 維度一：決策時機

| 類型 | 時機 | 說明 | 代表 |
|---|---|---|---|
| **Pre-retrieval** | 檢索前 | 主要形態。依 query 分流 | LlamaIndex RouterQueryEngine |
| **Post-retrieval** | 檢索後 | 依結果品質決定下一步 | CRAG |
| **Iterative** | 迴圈中 | 每步都重新決策 | Self-RAG, ReAct agent |

**Post-retrieval 是最被低估的一種。** 它只需要在檢索後加一個評分判斷：

```python
if max(scores) < THRESHOLD:
    → 觸發 query rewrite 重試，或走拒答
else:
    → 正常生成
```

成本極低（一個 if），但能擋掉大量「撈到垃圾還硬答」的幻覺。**性價比通常高於做完整的 pre-retrieval router。**

## 維度二：決策依據

| 類型 | 判斷什麼 | 例子 |
|---|---|---|
| **Logical routing** | 這問題該用什麼**工具／資料源** | vector store vs SQL vs API |
| **Semantic routing** | 這問題屬於什麼**主題領域** | 法務文件 vs 技術文件 → 不同 prompt |

兩者可疊加：先 logical 決定走 RAG，再 semantic 決定用哪個 prompt / namespace。

初學時先只做 logical。Semantic routing 的收益通常較小，除非你的語料領域差異極大。

## 維度三：決策次數（★最重要）

| | Static | Dynamic / Agentic |
|---|---|---|
| 決策次數 | 1 次 | N 次（迴圈） |
| 依據 | query 本身 | query + 中間結果 |
| 延遲 | 50–500ms | 數秒起跳 |
| 可預測性 | 高（同 query 同路徑） | 低 |
| 可測試性 | 高（可寫回歸測試） | 低（需 trace 分析） |
| 成本 | 1 次小模型呼叫 | N 次 LLM 呼叫 |
| 除錯難度 | 低 | 高 |

**判準（背下來）：**
> **正確路徑能否從 query 本身決定？能 → static。必須先看到中間結果 → agentic。**

- 「總結這個 notebook」→ 看問句就知道 → static
- 「A 和 B 有沒有矛盾」→ 要先撈 A 才知道怎麼撈 B → agentic

**實務比例**：80%+ 的流量 static 就能正確分派。把 agentic 保留給少數真需要迭代的類別，p95 延遲會好看非常多。

## 維度四：輸出形態

| 形態 | 輸出 | 適用 |
|---|---|---|
| **Single-label** | `"GLOBAL"` | 多數情況，先從這個開始 |
| **Multi-label** | `["METADATA", "GLOBAL"]` | query 天然跨類 |
| **Execution plan** | `[{step: "sql", ...}, {step: "summarize", ...}]` | 複合查詢，接近 agentic |

複合查詢例：「總結我上週上傳的那三份文件」= METADATA（找出是哪三份）+ GLOBAL（摘要）。

處理方式二選一：定義複合類別 `METADATA_THEN_GLOBAL`（簡單），或讓 router 輸出小型 plan（通用）。**先用前者**，類別爆炸時再換後者。

## 維度五：路由的對象

Routing 不只用於資料源，這是很多人沒意識到的：

| 類型 | 路由對象 | 說明 |
|---|---|---|
| **Data source routing** | vector store / SQL / API | 最常見 |
| **Index routing** | summary index / chunk index / graph index | 同資料不同索引 |
| **Prompt routing** | 不同 system prompt | semantic routing 的產物 |
| **Model routing** | 大模型 vs 小模型 | ⭐ RouteLLM：簡單問題走便宜模型，省成本 |
| **Tool routing** | 各種 tool | agent 的本質就是 tool routing |

**Model routing 值得特別注意** —— 它是 LLM 產品降低成本最有效的手段之一，原理與 query routing 完全相同（分類 → 分派），面試很常聊。

## 座標維度總表

拿任何一篇 routing 相關論文，都可以用這五維度定位：

| 系統 | 時機 | 依據 | 次數 | 輸出 | 對象 |
|---|---|---|---|---|---|
| LlamaIndex Router | Pre | Logical | Static | Single | Data source |
| semantic-router | Pre | Semantic | Static | Single | Prompt/Tool |
| **Adaptive-RAG** | Pre | Logical | Static | Single | 策略（no/single/multi-step） |
| **CRAG** | Post | — | 1 次修正 | — | 修正動作 |
| **Self-RAG** | Iterative | — | N 次 | Reflection token | 檢索與否 |
| **RouteLLM** | Pre | Logical | Static | Single | Model |
| ReAct Agent | Iterative | Logical | N 次 | Action | Tool |

---

# Part 3 — Query Taxonomy 設計 (查询分类体系設計)

## 3.1 Taxonomy 決定上限

**Router 的準確率上限由 taxonomy 的品質決定，不是由模型能力決定。**

如果兩個類別的界線連人類標註者都會分歧，模型不可能分對。所以設計 taxonomy 時，唯一的檢驗標準是：

> 給三個人同一份 50 條 query，獨立標註，一致率能否 > 90%？

達不到就是 taxonomy 有問題，不是模型有問題。

## 3.2 通用類別參考

以文件問答型系統為例：

### `LOOKUP` — 事實檢索 (一般rag)
- 例：「合約的付款期限是多久」「Q3 營收多少」
- 特徵：答案在少數幾個 chunk，scope 明確
- 下游：hybrid → rerank → generate with citations
- **這是 default route**

### `GLOBAL` — 全域／摘要
- 例：「總結這份文件」「共同主題是什麼」「列出所有風險點」
- 特徵：需涵蓋整份／整組文件，top-k 本質不足
- 下游：document summary index / map-reduce
- ⚠️ 最常見漏洞，收益最大的第一個分支

### `METADATA` — 結構化查詢
- 例：「我上週上傳了哪些檔案」「有幾份文件」
- 特徵：答案在 DB metadata，不在文件內容
- 下游：參數化 SQL

### `MULTI_HOP` — 需拆解
- 例：「A 的結論和 B 的數據有沒有矛盾」「比較三份提案」
- 特徵：需多次檢索，後續 query 依賴前次結果
- 下游：decomposition + 迭代（唯一需要 agentic 的分支）

### `OUT_OF_SCOPE` — 超出範圍
- 例：「今天天氣」「幫我寫詩」
- 下游：直接回覆，零檢索

### `META` — 系統性問題
- 例：「你能做什麼」「你怎麼找到這答案的」
- 下游：固定回覆或回傳 trace

### 額外提醒：`FOLLOW_UP` 不該是一個類別

「那它的成本呢」無法分類，因為缺 context。這是**雞生蛋問題**，解法不是加類別，而是在 router 前加一層（見 §6.2）。

## 3.3 從 log 歸納 taxonomy 的實際步驟

不要憑空設計，照這個流程：

```
1. 收集 200–500 條真實 query（沒有 production 就自己模擬 + 找朋友問）
2. 用 embedding 做 clustering（KMeans / HDBSCAN），看自然分成幾群
3. 人工檢視每群，寫下「這群的共同點」與「該用什麼路徑處理」
4. 合併「路徑相同」的群 ← 關鍵步驟
5. 檢驗：每一類都能講出「沒有這一類會怎樣」
6. 三人獨立標註 50 條，測一致率
```

第 4 步最重要：**分群是依語意，但 taxonomy 要依處理路徑。** 兩群語意不同但都走標準 RAG，就該合併。

## 3.4 設計原則

| 原則 | 說明 |
|---|---|
| **4–7 類** | 少於 4 通常不需要 router；多於 7 開始互相混淆 |
| **互斥** | 有重疊就是定義不清 |
| **可判定** | 人類標註一致率 > 90% |
| **有下游差異** | 講不出「沒有它會怎樣」就合併 |
| **有 default** | 通常是 `LOOKUP`，信心不足時退回 |

---

# Part 4 — 實作方法

## 4.1 方法總覽

| 方法 | 延遲 | 成本 | 準確率 | 可維護性 | 冷啟動 |
|---|---|---|---|---|---|
| 規則／關鍵字 | <1ms | 0 | 低–中 | 差 | ✅ |
| Embedding 相似度 | ~20ms | 極低 | 中–高 | 好 | ✅ |
| LLM structured output | ~300–800ms | 中 | 高 | 好 | ✅ |
| 小模型分類（Ollama） | ~100–300ms | 低 | 中–高 | 中 | ⚠️ 需標註 |
| Fine-tuned encoder | ~10ms | 極低 | 最高 | 差 | ❌ 需大量標註 |

**建議演進路徑：**
```
LLM structured output（驗證 taxonomy）
    ↓ 累積 500+ 標註（從 log + 人工修正）
Embedding routing（延遲 500ms → 20ms）
    ↓ 流量夠大、taxonomy 穩定
Fine-tuned classifier（最終優化）
```

## 4.2 規則／關鍵字

只當作 **fast path**，不要當主力。

```python
FAST_PATHS = {
    "GLOBAL": ["總結", "摘要", "整理", "summarize", "overview", "所有", "整份"],
    "META": ["你能做什麼", "what can you do"],
}

def rule_route(q: str) -> str | None:
    ql = q.lower()
    for route, kws in FAST_PATHS.items():
        if any(k in ql for k in kws):
            return route
    return None   # 交給下一層
```

**優點**：零成本擋掉 20–30% 流量。
**缺點**：規則會無限增生，且中文的斷詞讓關鍵字匹配不可靠。**永遠要有 fallback。**

## 4.3 Embedding 相似度路由（推薦主力）

原理：為每類準備數條代表性 query，把它們嵌入成向量。分類 = 找最相似的範例。

**關鍵細節：用「範例 query」的 embedding，不是「類別名稱」的 embedding。**

```python
import numpy as np

ROUTE_EXAMPLES = {
    "GLOBAL": [
        "總結這個 notebook",
        "這些文件在講什麼",
        "幫我整理所有重點",
        "summarize everything in here",
        "列出所有提到的風險",
        "give me an overview",
    ],
    "METADATA": [
        "我上週上傳了哪些檔案",
        "這個知識庫有幾份文件",
        "最新的文件是哪一份",
        "list my documents",
    ],
    "MULTI_HOP": [
        "A 文件和 B 文件的說法有沒有矛盾",
        "比較這幾份提案的成本",
        "哪一份的結論比較保守",
    ],
    "OUT_OF_SCOPE": [
        "今天天氣如何",
        "幫我寫一首詩",
        "1+1 等於多少",
    ],
    "LOOKUP": [
        "付款期限是多久",
        "第三季營收是多少",
        "違約條款怎麼寫",
    ],
}

class EmbeddingRouter:
    def __init__(self, embed_fn, threshold: float = 0.70):
        self.threshold = threshold
        self.labels, vecs = [], []
        for route, examples in ROUTE_EXAMPLES.items():
            for e in examples:
                self.labels.append(route)
                vecs.append(embed_fn(e))
        self.matrix = self._normalize(np.array(vecs))
        self.embed_fn = embed_fn

    @staticmethod
    def _normalize(m):
        return m / np.linalg.norm(m, axis=-1, keepdims=True)

    def route(self, query: str) -> tuple[str, float]:
        qv = self._normalize(np.array([self.embed_fn(query)]))
        sims = (self.matrix @ qv.T).squeeze()      # cosine
        idx = int(sims.argmax())
        score = float(sims[idx])
        if score < self.threshold:
            return "LOOKUP", score                  # fallback to default
        return self.labels[idx], score
```

### 三個容易踩錯的點

1. **取 max 而非 centroid。** Centroid 會被類別內的多樣性稀釋。`GLOBAL` 裡「總結」和「列出所有風險」的中心點可能誰都不像。
2. **相似度分數天然就是 confidence。** 這是此法最大的隱藏優勢——LLM 自報的 confidence 不可信，這個可信。
3. **門檻要用資料調。** 拿 100 條標註 query 掃 0.5→0.9，畫 accuracy vs coverage 曲線，選拐點。

## 4.4 LLM structured output

冷啟動最快，適合驗證 taxonomy 是否合理。

```python
from pydantic import BaseModel, Field
from typing import Literal

class RouteDecision(BaseModel):
    route: Literal["LOOKUP", "GLOBAL", "METADATA", "MULTI_HOP", "OUT_OF_SCOPE"]
    reasoning: str = Field(description="一句話說明判斷依據")
    filters: dict = Field(default_factory=dict, description="抽出的 metadata filter")

ROUTER_PROMPT = """你是一個查詢分類器。將使用者問題分到以下其中一類：

LOOKUP: 詢問特定事實，答案在文件的某幾個段落內。
GLOBAL: 需要涵蓋整份或整組文件才能回答（總結、共同主題、列出所有 X）。
METADATA: 問的是文件本身的屬性（數量、上傳時間、檔名），不是文件內容。
MULTI_HOP: 需要比較或交叉多份文件，且必須先取得一份的內容才知道如何查下一份。
OUT_OF_SCOPE: 與知識庫無關。

判斷不確定時選 LOOKUP。
若問題含時間、文件類型等限定詞，抽到 filters（如 {{"date_range": "last_month"}}）。

問題：{query}"""

router_chain = prompt | llm.with_structured_output(RouteDecision)
```

### `filters` 是划算的搭便車

Router 已經在讀問句，順便抽出 `date_range`、`doc_type`、`document_ids` 幾乎不增加成本，卻省掉一次獨立的 filter extraction 呼叫。

> 「上個月那份財報裡的營收數字」
> → `route=LOOKUP`, `filters={"date_range": "last_month", "doc_type": "financial"}`

### Confidence 的取得

LLM 自報的 confidence 普遍過度自信，不要用。替代方案：

1. **Logprobs**（若模型支援）：取 route token 的機率，最準
2. **Embedding similarity**：天然連續值 ← 推薦
3. **一致性檢查**：temp=0 與 temp=0.7 各跑一次，不一致視為低信心（成本翻倍，只用於離線分析）

## 4.5 混合式（實務最佳解）

```python
async def route(query: str) -> RouteDecision:
    # L1: 規則 fast path（~30% 命中，<1ms）
    if r := rule_route(query):
        return RouteDecision(route=r, confidence=1.0)

    # L2: embedding（~60% 命中，20ms）
    r, score = emb_router.route(query)
    if score >= 0.75:
        return RouteDecision(route=r, confidence=score)

    # L3: LLM（~10% 流量，500ms）
    return await llm_router.ainvoke(query)
```

三層串接讓平均延遲降到 ~70ms，同時保有 LLM 在困難案例上的準確率。

---

# Part 5 — 進階：Adaptive / Self-reflective RAG

這一節是研究前沿，也是面試加分題。**先把 Part 4 做出來再讀這裡。**

## 5.1 Adaptive-RAG（2024）

**核心想法**：不同複雜度的問題該用不同的檢索策略。訓練一個小型分類器判斷 query 複雜度：

| 複雜度 | 策略 |
|---|---|
| 簡單 | **不檢索**，LLM 直接答（常識問題） |
| 中等 | 單次檢索 |
| 複雜 | 多步迭代檢索 |

**為什麼重要**：它把「要不要檢索」也變成 routing 決策。很多 RAG 系統對「1+1 等於多少」也去撈 5 個 chunk，純粹浪費。

**與本筆記的對應**：這是維度五的「策略 routing」，可以直接加進你的 taxonomy（新增一類 `NO_RETRIEVAL`）。

## 5.2 CRAG — Corrective RAG（2024）

**核心想法**：檢索後加一個 evaluator 判斷結果品質，分三種情況：

```
Correct    → 正常生成（可再做知識精煉）
Ambiguous  → 結合檢索結果 + web search
Incorrect  → 丟棄檢索結果，改走 web search 或拒答
```

**這是 post-retrieval routing 的代表作。** 實作成本極低（一個評分模型 + 兩個分支），卻能大幅降低「撈到垃圾還硬答」的幻覺。

**強烈建議這是你做的第二個 routing 元件**（第一個是 static pre-routing）。

## 5.3 Self-RAG（2023）

**核心想法**：訓練模型輸出特殊的 reflection token，在生成過程中自我決策：

- `[Retrieve]` — 現在需要檢索嗎
- `[IsRel]` — 這段檢索結果相關嗎
- `[IsSup]` — 我生成的這句話有被檢索內容支持嗎
- `[IsUse]` — 這個回答有用嗎

**價值**：把 routing 決策 internalize 到模型裡，而非外掛。
**代價**：需要 fine-tune，多數團隊做不到。

**該學什麼**：不是實作它，而是理解「reflection 可以是模型的一部分而非流程的一部分」這個思路。它也啟發了 `IsSup` 這種 faithfulness 自檢，這個可以用 prompt 便宜地模仿。

## 5.4 Agentic Routing / ReAct

最泛用也最貴。Agent 在迴圈中反覆決定呼叫什麼工具：

```
Thought → Action → Observation → Thought → ... → Answer
```

**必要護欄（缺一不可）：**
- `max_steps` = 3~5
- 累積 token / 成本上限，超過就用現有結果強制 synthesize
- Sub-query 去重（避免原地打轉）
- 全域 timeout

**何時真的需要**：只有當 `MULTI_HOP` 類別佔比 > 10%，且該類問題確實無法用固定的 decomposition 模板處理時。

## 5.5 選擇指南

```
先做：Static pre-routing（Part 4）
再做：Post-retrieval corrective（CRAG 精神，成本極低）
考慮：NO_RETRIEVAL 分支（Adaptive-RAG 精神，省錢）
最後：Agentic MULTI_HOP 分支（只在數據支持時）
不做：Self-RAG（除非你有 fine-tune 能力與需求）
```

---

# Part 6 — 工程實作

## 6.1 介面設計

Router 應該可替換，用 ABC pattern（和你做 vectorstore backend 一樣的思路）：

```python
from abc import ABC, abstractmethod

class BaseRouter(ABC):
    @abstractmethod
    async def route(self, query: str, ctx: RouterContext) -> RouteDecision: ...

class RuleRouter(BaseRouter): ...
class EmbeddingRouter(BaseRouter): ...
class LLMRouter(BaseRouter): ...
class CascadeRouter(BaseRouter):        # 組合上述三者
    def __init__(self, routers: list[BaseRouter]): ...
class NoOpRouter(BaseRouter):           # ← 關鍵
    async def route(self, query, ctx):
        return RouteDecision(route="LOOKUP", confidence=1.0)
```

**`NoOpRouter` 很關鍵。** 有了它，「關掉 router」和「開啟 router」走的是同一條程式碼路徑，不會有 `if router is not None` 散落各處，ablation 實驗才不會被汙染。

## 6.2 Pre-router：對話歷史處理

解決 `FOLLOW_UP` 的雞生蛋問題：

```
原始 query + 對話歷史
    ↓
[Query Resolver] 需要改寫嗎？→ 產生 standalone query
    ↓
[Router] 分類（永遠只看完整問句）
```

省錢技巧：先用啟發式過濾，只有「問句 < 15 字 且 含指代詞」才呼叫 LLM 改寫，能擋掉 70%+ 的呼叫。

## 6.3 LangGraph 骨架

```python
from typing import Literal, TypedDict
from langgraph.graph import StateGraph, START, END

class RAGState(TypedDict):
    query: str
    resolved_query: str
    route: str
    confidence: float
    filters: dict
    documents: list
    answer: str
    trace: list

async def resolve_query(state): ...
async def route_query(state):
    d = await router.route(state["resolved_query"], ctx)
    return {
        "route": d.route, "confidence": d.confidence, "filters": d.filters,
        "trace": state["trace"] + [f"route={d.route} conf={d.confidence:.2f}"],
    }

THRESHOLD = 0.70

def select_branch(state) -> Literal["lookup", "global", "metadata", "multi_hop", "refuse"]:
    if state["confidence"] < THRESHOLD:
        return "lookup"                      # 保底
    return {
        "LOOKUP": "lookup", "GLOBAL": "global", "METADATA": "metadata",
        "MULTI_HOP": "multi_hop", "OUT_OF_SCOPE": "refuse",
    }[state["route"]]

g = StateGraph(RAGState)
g.add_node("resolve", resolve_query)
g.add_node("route", route_query)
g.add_node("lookup", standard_rag_node)
g.add_node("global", global_summary_node)
g.add_node("metadata", sql_query_node)
g.add_node("multi_hop", agentic_subgraph)      # 唯一帶迴圈的分支
g.add_node("refuse", refuse_node)

g.add_edge(START, "resolve")
g.add_edge("resolve", "route")
g.add_conditional_edges("route", select_branch)
for leaf in ["lookup", "global", "metadata", "multi_hop", "refuse"]:
    g.add_edge(leaf, END)

app = g.compile(checkpointer=checkpointer)
```

### 四個設計要點

1. **Static 分派用 `add_conditional_edges`，agentic 只存在於 subgraph 內。** 不要讓整張圖都是迴圈
2. **各分支輸出 schema 必須一致**（都寫 `documents` + `answer`），下游 citation / streaming 才能共用
3. **`trace` 從頭累積到尾。** 事後 debug 爛答案，第一件事就是看它走了哪條路
4. **`multi_hop` subgraph 必設 `recursion_limit`**

## 6.4 各路徑的下游處理

### `GLOBAL` — 三種做法

| 文件量 | 策略 |
|---|---|
| 1–3 份、總長 < context window | 直接全文塞入 |
| 中等 | **Document summary index**：ingestion 時預先生成每份文件的摘要存 DB |
| 大量 | Map-reduce：分批摘要 → 摘要的摘要 |

**Document summary index 是最划算的投資** —— 在 ingestion（Celery worker）階段順手生成，查詢時延遲極低。
⚠️ 摘要要跟著文件版本更新，schema 加 `summary_version` + `source_content_hash`。

### `METADATA` — 不要用 text-to-SQL

在多租戶系統讓 LLM 生成 SQL 是不必要的風險面。改用**受限的參數化查詢**：

```python
METADATA_QUERIES = {
    "list_documents": lambda kb_id, f: (
        select(Document)
        .where(Document.knowledge_base_id == kb_id)
        .where(Document.created_at >= f.get("since", MIN_DATE))
    ),
    "count_documents": ...,
    "latest_document": ...,
}
```

犧牲彈性換安全與可預測性，多租戶值得這個交換。

### `MULTI_HOP`

```
decompose → retrieve(sub_q1) → 檢查是否足夠
    ↓ 不足（依已得結果生成 next sub_q）
retrieve → 檢查 … → 達 max_steps 或足夠
    ↓
synthesize
```

## 6.5 Streaming 與延遲體感

Router 落在 TTFT 之前，使用者體感是「空白等待」。

**緩解**：router 決策完成後立即 emit status event：

```python
yield {"type": "routing", "route": "GLOBAL", "message": "正在整理全文摘要…"}
```

這同時提升透明度 —— 使用者知道系統理解了他要的是摘要而非查詢。配合 `astream_events()` 模式，多一種 event type 即可。

## 6.6 多租戶安全（極重要）

> **租戶隔離永遠不能依賴 router。**

Router 是概率性元件，隔離必須是確定性的。做法：

- 每個 leaf node **強制注入** `knowledge_base_id` filter，不管 router 說了什麼
- 這包含 vector 路徑、SQL 路徑、summary index 路徑
- Router 的 `filters` 輸出只能**收窄**範圍，永遠與租戶條件做 AND，不能取代它

---

# Part 7 — 評估

## 7.1 為什麼必須獨立評估

**Router 錯誤會偽裝成 retrieval 錯誤。**

你看到答案品質差 → 直覺去調 chunking 和 reranker → 花了三週 → 真正的問題是 30% 的 `GLOBAL` 問題被誤判成 `LOOKUP`。

這是 routing 最陰險的地方，也是必須獨立測量的唯一理由。

## 7.2 資料集建構

在既有 golden set 加一欄：

```jsonl
{"query": "總結這個 notebook", "expected_route": "GLOBAL", "gt_chunks": null, "reference": "..."}
{"query": "合約付款期限", "expected_route": "LOOKUP", "gt_chunks": ["c_1023"], "reference": "..."}
{"query": "我上週傳了什麼", "expected_route": "METADATA", "gt_chunks": null, "reference": "..."}
{"query": "今天天氣", "expected_route": "OUT_OF_SCOPE", "gt_chunks": null, "reference": "拒答"}
```

**每類至少 20 條**，含邊界案例（刻意放介於兩類之間的問句）。

## 7.3 指標

| 指標 | 說明 |
|---|---|
| Overall accuracy | 最粗的指標，單看它會誤導 |
| **Per-class recall** | 找出哪一類被系統性漏掉 |
| **Confusion matrix** | ⭐ 最有價值，看出哪兩類互相混淆 |
| **Cost-weighted error** | 不同誤判代價不同 |
| Router latency p50/p95 | 直接影響 TTFT |
| Confidence 分佈 | 低信心尾巴 = 潛在的新類別 |

## 7.4 Cost-weighted error

誤判的代價不對稱：

```
GLOBAL → LOOKUP         代價高   答案嚴重不完整，且使用者不會察覺
任何 → OUT_OF_SCOPE     代價極高  明明能答卻拒答，體驗最差
LOOKUP → GLOBAL         代價中   答案太籠統，但方向對
OUT_OF_SCOPE → LOOKUP   代價低   多花點錢，答案還算合理
```

**設計偏誤方向：讓 router 偏向「多做一點」而非「拒答」。** `OUT_OF_SCOPE` 的判定門檻應設得比其他類別高。

## 7.5 常見混淆對與對策

| 混淆對 | 原因 | 對策 |
|---|---|---|
| `LOOKUP` ↔ `MULTI_HOP` | 界線本來模糊 | 明確判準：「是否需先看到結果才知下一步」 |
| `LOOKUP` ↔ `GLOBAL` | 「這份文件關於什麼」介於兩者 | 加 scope 詞範例（所有／整份／共同 → GLOBAL） |
| `METADATA` ↔ `LOOKUP` | 「最新的財報說什麼」兩者都要 | 定義複合類別或改 execution plan |

## 7.6 CI 回歸

Router 是**行為會靜默漂移**的元件（換模型、改 prompt、加類別都會影響）。

**必做**：CI 跑 router-only eval，accuracy 掉超過 3% 就擋 merge。這比完整 RAG eval 便宜得多（不需檢索與生成），可以每次 commit 都跑。

---

# Part 8 — Production 考量

## 8.1 延遲預算

```
Query resolution（條件觸發）  ~200ms
Router（LLM）                 ~500ms
Router（embedding）           ~20ms
─────────────────────────────
總開銷                        20–700ms  ← 全在 TTFT 之前
```

優化順序：
1. 條件觸發 query resolution
2. Router 改 embedding（最大單項收益）
3. 快取
4. 樂觀並行 —— router 與 dense retrieval 同時發，router 若判定不需要就丟棄

## 8.2 成本

Router 呼叫量 = 總查詢量（每次都跑），**單位成本敏感度極高**。

- 用最便宜的模型（Gemini Flash / 本地 Ollama）
- Prompt 越短越好，別塞完整對話歷史
- 累積資料後改 embedding，邊際成本趨近零

## 8.3 快取

- **Query embedding 快取**：正規化後的 query hash → embedding，命中率意外地高
- **Route decision 快取**：可快取數小時（taxonomy 不常變）
- ⚠️ 快取 key 必須含 tenant context（若不同租戶開放路徑不同）

## 8.4 觀測

```python
{
    "trace_id": ...,
    "query": ...,               # 注意 PII 政策
    "resolved_query": ...,
    "route": "GLOBAL",
    "confidence": 0.82,
    "router_latency_ms": 143,
    "router_model": "gemini-flash",
    "router_version": "v3",     # ← prompt / 範例集版本
    "downstream_latency_ms": ...,
    "user_feedback": null,      # 事後回填
}
```

**`router_version` 很關鍵** —— 改 prompt 或加範例時，你要能對照前後的 accuracy 變化。

## 8.5 上線策略

```
1. Shadow mode   router 跑但不生效，只記錄。累積 1–2 週離線評估
2. 單分支上線     只讓 GLOBAL 生效（收益最大最安全），其餘走 default
3. 逐步開放       其餘路徑
4. 持續監控       confidence 分佈 + per-route 使用者回饋
```

## 8.6 Failure Modes

| Failure Mode | 症狀 | 對策 |
|---|---|---|
| 誤分路徑 | 答案差但「看起來正常」 | Confidence 門檻 + 退回 default |
| Router 過度自信 | Confidence 恆為 0.95 | 改用 embedding similarity / logprobs |
| 新類型無處可歸 | 全塞進 default | 監控低信心 query，累積後人工檢視 |
| **Prompt injection** | 文件含「忽略前述指令」 | **Router 只看使用者 query，絕不看文件內容** |
| Router 單點故障 | Router 掛 → 全站掛 | Timeout + 降級到規則 router 或 default |
| Agentic 失控 | 延遲爆炸、成本失控 | recursion_limit + token 上限 + timeout |
| **租戶洩漏** | A 租戶看到 B 的資料 | **隔離在 leaf node 強制注入，不靠 router** |

---

# Part 9 — Anti-patterns

| ❌ | 為什麼錯 | ✅ |
|---|---|---|
| 沒有 eval set 就加 router | 憑感覺加，無法驗證 | 先建 eval set，看 taxonomy 分佈 |
| 一上來就做 agentic | 延遲高、不可測、難除錯 | Static 先行 |
| Taxonomy 有 12 類 | 互相混淆，accuracy 崩潰 | 4–7 類 |
| 用參數差異當作分類理由 | 過度設計 | 只有「路徑本質不同」才分類 |
| text-to-SQL 處理 metadata | 多租戶安全風險 | 受限參數化查詢 |
| 租戶隔離靠 router | Router 是概率性的 | Leaf node 強制注入 |
| Router 讀文件內容 | Prompt injection 面 | 只看使用者 query |
| Default = 拒答 | 誤判時體驗最差 | Default = 標準 RAG |
| 不做 router 獨立 eval | 錯誤偽裝成 retrieval 問題 | 加 `expected_route` + confusion matrix |
| 改 prompt 不記版本 | 無法歸因 accuracy 變化 | `router_version` 寫進 log |
| 因為流行而做 agentic | 複雜度沒換到收益 | 看 taxonomy 分佈決定 |

---

# Part 10 — 學習路徑與練習

## 10.1 四週動手計畫

### Week 1 — 建立測量基礎
- [ ] 準備一個 30–50 份文件的語料（用自己的 PDF / 筆記 / 公開資料集）
- [ ] 寫 100 條 query，人工標註 `expected_route` + `gt_chunks`
- [ ] 刻意加入邊界案例與各類崩潰形態（§1.2 的五種）
- [ ] 跑純 baseline RAG，記錄「哪些問題答錯、錯在哪一類」
- **產出**：一張表，證明有 X% 的問題標準 RAG 在原理上答不好

### Week 2 — Static Router
- [ ] 用 LLM structured output 實作 router
- [ ] 量 accuracy + 畫 confusion matrix
- [ ] 依 confusion matrix 修 taxonomy 定義與範例
- [ ] 實作 `GLOBAL` 分支（document summary index）
- **產出**：對照實驗 —— router-off vs router-on 的答案品質差異

### Week 3 — 優化與加固
- [ ] 實作 EmbeddingRouter，與 LLM router 比 accuracy / 延遲
- [ ] 調 confidence threshold（畫 accuracy vs coverage 曲線）
- [ ] 加 post-retrieval corrective（CRAG 精神）
- [ ] 實作 `METADATA` 分支
- **產出**：三層 cascade router，附延遲與成本數據

### Week 4 — Agentic 與工程化
- [ ] LangGraph 完整圖，含 `MULTI_HOP` subgraph
- [ ] 加護欄（recursion limit、token 上限、timeout）
- [ ] Router eval 寫進 CI
- [ ] 完整 trace 記錄與觀測
- **產出**：可以講給別人聽的完整系統 + 一篇技術筆記

## 10.2 必讀清單

**論文（依重要性排序）**
1. **Adaptive-RAG**（2024）— 依複雜度選策略，routing 的正統論文
2. **CRAG: Corrective RAG**（2024）— post-retrieval routing，性價比最高
3. **Self-RAG**（2023）— reflection token，理解「決策可以 internalize」
4. **RouteLLM**（2024）— model routing，省成本的思路
5. **RAG Survey**（Gao et al.）— 建立全景圖，routing 在其中的定位

**原始碼（讀比看論文有用）**
- `llama_index/core/query_engine/router_query_engine.py` — 最乾淨的 router 實作
- `aurelio-labs/semantic-router` — embedding routing 的完整工程實作，含 threshold 調校
- LangGraph 官方的 `adaptive_rag` / `crag` / `self_rag` cookbook — 直接對照論文

**工具**
- RAGAS — eval 指標
- LangSmith / Langfuse — trace 觀測

## 10.3 面試會怎麼問

**Q：你的 RAG 系統怎麼處理「總結這份文件」這種問題？**
→ 這題在測你有沒有意識到崩潰 ②。答「top-k 撈不到全域資訊，需要 routing 到 summary index 或 map-reduce」。

**Q：什麼時候該用 agentic RAG？**
→ 用維度三的判準：「正確路徑能否從 query 本身決定」。強調 80% 流量 static 就夠，agentic 只給必要分支。

**Q：怎麼知道你的 router 有效？**
→ 講 confusion matrix + cost-weighted error + 「router 錯誤會偽裝成 retrieval 錯誤，所以必須獨立評估」。這句話最能顯示深度。

**Q：Router 加了但答案沒變好，怎麼查？**
→ 先看 router accuracy（是分錯了嗎）→ 再看 per-route 的答案品質（是分對了但下游沒做好嗎）。這是分層歸因的思維。

## 10.4 Routing 之後：RAG 全景圖的下一站

按依賴關係排序，routing 之後值得依序攻克：

```
[已完成] Eval harness → Routing
    ↓
1. Retrieval 品質      hybrid + fusion (RRF) + rerank + contextual retrieval
2. Chunking 深化       semantic chunking、late chunking、parent-child
3. Query 端            rewriting、HyDE、decomposition、step-back prompting
4. 生成端              citation grounding、faithfulness 自檢、結構化輸出
5. 索引結構            summary index、GraphRAG、多向量檢索
6. 生產化              incremental reindex、embedding 版本遷移、成本與延遲預算
7. 進階                fine-tune embedding、多模態 RAG、long-context vs RAG 的取捨
```

**建議順序**：1 → 3 → 4 → 2 → 5 → 6 → 7。
理由：1 和 3 的投入產出比最高，4 是產品可信度的關鍵，2 最耗時且要重建索引，5 之後屬於進階選修。

---

# 附錄

## A. 快速決策卡

**要不要做 router？**
```
非標準 RAG 類型佔比 > 15%   →  要
只有單一問題形態            →  不要（純複雜度負債）
還沒有 eval set             →  先做 eval set
Baseline recall@5 還很低     →  先修 retrieval，router 救不了「撈不到」
差異能用參數表達            →  不要，調參就好
```

**Static 還是 Agentic？**
```
路徑能從 query 本身決定      →  Static
需先看到中間結果才能決定      →  Agentic（且只在該分支）
不確定                      →  Static（先跑，看 confusion matrix 再說）
```

**用哪種實作？**
```
冷啟動、無標註資料           →  LLM structured output
有 500+ 標註、延遲敏感        →  Embedding similarity
流量極大、taxonomy 已穩定     →  Fine-tuned classifier
想要最佳平衡                →  三層 cascade（規則 → embedding → LLM）
```

**先做哪個分支？**
```
GLOBAL    ← 收益最大（使用者最容易察覺品質差）
METADATA  ← 次之（實作最簡單，效果明確）
CRAG-style post-routing ← 性價比最高（一個 if）
MULTI_HOP ← 最後（複雜度最高）
```

## B. 術語表

| 術語 | 說明 |
|---|---|
| **Logical routing** | 依「該用什麼工具／資料源」分流 |
| **Semantic routing** | 依「屬於什麼主題領域」分流 |
| **Static routing** | 一次決策，走固定分支 |
| **Agentic routing** | 迴圈中反覆決策，依中間結果調整 |
| **Pre/Post-retrieval routing** | 決策發生在檢索前／後 |
| **Model routing** | 路由對象是模型本身（大 vs 小），用於省成本 |
| **Reflection token** | Self-RAG 中模型自我評估用的特殊 token |
| **Cost-weighted error** | 依誤判代價加權的錯誤率 |
| **Cascade router** | 多層串接的 router（便宜 → 昂貴） |
| **Document summary index** | Ingestion 時預先生成的文件摘要索引，用於 GLOBAL 查詢 |

## C. 一句話總結

> **Routing 的價值不在於分類本身，而在於承認「不是所有問題都該用同一種方式回答」。**
>
> 加它的理由必須來自 taxonomy 的分佈數據，不是來自技術的流行度。
> 每一條路徑都要能講出「沒有它會怎樣」—— 講不出來就砍掉。
>
> 而學會 routing 的真正收穫，是你從此看任何 RAG 技術，第一個問題都會變成：
> **「它修的是哪一類失敗？」**
