---
title: Part 4：Routing 實作方法
aliases: [routing methods, embedding router, LLM router, cascade router]
tags: [rag, routing, implementation]
created: 2026-08-04
related: ["[[langgraph-implementation]]", "[[01-query-taxonomy-design]]"]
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
```text
LLM structured output（驗證 taxonomy）
    ↓ 累積 500+ 標註（從 log + 人工修正）
Embedding routing（延遲 500ms → 20ms）
    ↓ 流量夠大、taxonomy 穩定
Fine-tuned classifier（最終優化）
```

---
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

---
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

---
### 三個容易踩錯的點

1. **取 max 而非 centroid。** Centroid 會被類別內的多樣性稀釋。`GLOBAL` 裡「總結」和「列出所有風險」的中心點可能誰都不像。
2. **相似度分數天然就是 confidence。** 這是此法最大的隱藏優勢——LLM 自報的 confidence 不可信，這個可信。
3. **門檻要用資料調。** 拿 100 條標註 query 掃 0.5→0.9，畫 accuracy vs coverage 曲線，選拐點。

---
## 4.4 LLM structured output

冷啟動最快，適合驗證 taxonomy 是否合理。

```python
from langchain_core.prompts import ChatPromptTemplate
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

router_chain = ChatPromptTemplate.from_template(ROUTER_PROMPT) | llm.with_structured_output(RouteDecision)
```

---
### `filters` 是划算的搭便車

Router 已經在讀問句，順便抽出 `date_range`、`doc_type`、`document_ids` 幾乎不增加成本，卻省掉一次獨立的 filter extraction 呼叫。

> 「上個月那份財報裡的營收數字」
> → `route=LOOKUP`, `filters={"date_range": "last_month", "doc_type": "financial"}`

---
### Confidence 的取得

LLM 自報的 confidence 普遍過度自信，不要用。替代方案：

1. **Logprobs**（若模型支援）：取 route token 的機率，最準
2. **Embedding similarity**：天然連續值 ← 推薦
3. **一致性檢查**：temp=0 與 temp=0.7 各跑一次，不一致視為低信心（成本翻倍，只用於離線分析）

---
## 4.5 混合式（實務最佳解）

```python
class RouteResult(BaseModel):
    route: str
    confidence: float | None = None     # None：LLM 決定的，不用它自報的分數
    filters: dict = Field(default_factory=dict)

async def route(query: str) -> RouteResult:
    # L1: 規則 fast path（~30% 命中，<1ms）
    if r := rule_route(query):
        return RouteResult(route=r, confidence=1.0)

    # L2: embedding（~60% 命中，20ms）
    r, score = emb_router.route(query)
    if score >= emb_router.threshold:   # 0.70，和 4.3 同一個值
        return RouteResult(route=r, confidence=score)

    # L3: LLM（~10% 流量，500ms）
    d = await router_chain.ainvoke({"query": query})
    return RouteResult(route=d.route, filters=d.filters)
```

- `RouteDecision`（4.4）是 LLM 的輸出 schema，刻意沒有 `confidence`。
- `RouteResult` 是整個 router 的回傳值，只有 L1、L2 會填 `confidence`。
- 下游用 `confidence < 0.70` 保底走 `LOOKUP` 時，要先處理 `None`，否則比較會出錯（見 [langgraph-implementation.md](../04-engineering/langgraph-implementation.md) <u>Section 6.3</u>）。
- `None` 時直接採用 LLM 的 route，不走保底（推論）：L3 只收 L2 低於門檻的 query，全部保底等於白跑 L3。要對 L3 也設門檻，就用 4.4 的 logprobs 填 `confidence`。

三層串接讓平均延遲降到 ~70ms，同時保有 LLM 在困難案例上的準確率。

---

⬅ [Taxonomy 設計](../01-taxonomy/01-query-taxonomy-design.md) ｜ [回索引](../README.md) ｜ 下一篇 → [進階技術](../03-advanced-techniques/README.md)
