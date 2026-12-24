---
title: Contextual Retrieval — LangChain ingestion pipeline code
aliases: [contextual retrieval code, contextual ingestion LangChain]
tags: [rag, contextual-retrieval, langchain, code]
created: 2026-08-17
related:
  - "[[01-concept]]"
  - "[[03-when-to-use]]"
  - "[[02-ensemble-retriever-rrf]]"
---
# Contextual Retrieval — LangChain code

> [!summary] TL;DR
> - 流程：`context_prompt | llm` 用 `abatch` 平行為每個 chunk 產生 context → `"[Context: ...]\n" + chunk` 當 `page_content` → 同一批 `Document` 建 dense 索引和 BM25 → `EnsembleRetriever`（RRF）合併。
> - 原 chunk 另存在 `metadata["raw_chunk"]`：檢索用合併字串，生成時可以只餵原文，省 token、prompt 也比較乾淨。
> - LangChain 1.x 之後 `from langchain.retrievers import EnsembleRetriever` 會 `ModuleNotFoundError`（**實測** langchain 1.4.6），要改成 `from langchain_classic.retrievers import EnsembleRetriever`。
> - 原筆記用的 `claude-3-haiku-20240307` 是舊型號，改用目前的 `claude-haiku-5-5`。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-core 1.6.11、langchain-classic 1.0.8、langchain-community 0.4.2、langchain-anthropic（最新版）、fastembed 0.9.0。
> - **實測範圍**：除了 Claude 呼叫以外整條 pipeline 都跑過；LLM 用 `FakeListChatModel` 回傳固定 context 代替（環境沒有 Anthropic API key）。所以下面輸出裡的 context 文字是假的，檢索與合併的行為是真的。
> - 和原筆記的替換：`HuggingFaceEmbeddings`（要裝 torch）→ `FastEmbedEmbeddings`；`Chroma` → `InMemoryVectorStore`。檢索介面相同。

---
## 1. 完整 code

### 1.1 圖解：資料怎麼流過 code 的 A–E 五步

```mermaid
flowchart TD
    SD["sample_doc<br>ACME Corp FY2025 Financial Performance Report …"] --> C1["raw chunk 1<br>Operating margins … improved to 28.4% …"]
    SD --> C2["raw chunk 2<br>The primary driver … Kubernetes AutoScaler tool."]
    C1 --> A["A. chain.abatch<br>2 次 LLM 呼叫，同時送出"]
    C2 --> A
    A --> DOC1["Document 1<br>page_content = Context …Cloud Infrastructure division. + chunk 1<br>metadata.raw_chunk = chunk 1"]
    A --> DOC2["Document 2<br>page_content = Context …what drove Cloud Infrastructure growth. + chunk 2<br>metadata.raw_chunk = chunk 2"]
    DOC1 --> B[("B. dense<br>InMemoryVectorStore k=2")]
    DOC2 --> B
    DOC1 --> CB[("C. sparse<br>BM25Retriever k=2")]
    DOC2 --> CB
    Q["E. query<br>What are the operating margins for ACME Corp Cloud Infrastructure?"] --> B
    Q --> CB
    B --> D["D. EnsembleRetriever<br>RRF 0.5 / 0.5"]
    CB --> D
    D --> R["結果：Document 1 第一、Document 2 第二<br>兩邊各 2 筆，去重後 2 筆"]
```

- 只有 A 會呼叫 LLM，而且只在 ingestion 時跑一次；E（查詢）不會呼叫 LLM。
- B 和 C 吃的是**同一批** `Document`，也就是合併後的 `page_content`。

---
### 1.2 怎麼跑

- `USE_FAKE = True`：不打 API，用假 LLM 驗證 pipeline。
- `USE_FAKE = False`：需要 `pip install langchain-anthropic` 並設定 `ANTHROPIC_API_KEY`。

```python
import asyncio
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.language_models import FakeListChatModel
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever   # 不是 langchain.retrievers

USE_FAKE = True
if USE_FAKE:
    llm = FakeListChatModel(responses=[
        "This chunk is from ACME Corp's FY2025 Financial Performance Report, describing the Cloud Infrastructure division.",
        "This chunk is from ACME Corp's FY2025 report, explaining what drove Cloud Infrastructure growth.",
    ])
else:
    from langchain_anthropic import ChatAnthropic
    llm = ChatAnthropic(model="claude-haiku-5-5")   # ingestion 用便宜快速的模型

embeddings = FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5")

# Anthropic 原文的 contextualizer prompt
context_prompt = ChatPromptTemplate.from_template(
    """<document>
{document_text}
</document>
Here is the chunk we want to situate within the whole document
<chunk>
{chunk_text}
</chunk>
Please give a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk. Answer only with the succinct context and nothing else.""")

async def generate_contextual_documents(full_doc_text: str, raw_chunks: list[str]) -> list[Document]:
    chain = context_prompt | llm
    # abatch：所有 chunk 平行呼叫 LLM
    responses = await chain.abatch([{"document_text": full_doc_text, "chunk_text": c} for c in raw_chunks])
    return [
        Document(page_content=f"[Context: {r.content.strip()}]\n{c}",   # 檢索用：context + 原文
                 metadata={"raw_chunk": c})                              # 生成用：只有原文
        for c, r in zip(raw_chunks, responses)
    ]

async def main():
    sample_doc = """ACME Corp FY2025 Financial Performance Report.
The Cloud Infrastructure division recorded stellar performance this year.
Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.
The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool."""
    raw_chunks = [
        "Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.",
        "The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool.",
    ]

    docs = await generate_contextual_documents(sample_doc, raw_chunks)          # A. chunk → contextual docs
    dense = InMemoryVectorStore.from_documents(docs, embeddings).as_retriever(search_kwargs={"k": 2})  # B. dense
    bm25 = BM25Retriever.from_documents(docs, k=2)                               # C. sparse
    hybrid = EnsembleRetriever(retrievers=[dense, bm25], weights=[0.5, 0.5])     # D. RRF 合併

    query = "What are the operating margins for ACME Corp Cloud Infrastructure?"
    results = hybrid.invoke(query)                                               # E. query
    for i, d in enumerate(results, 1):
        print(f"[{i}] {d.page_content}")
    print("raw_chunk of #1:", results[0].metadata["raw_chunk"])

asyncio.run(main())
```

---
### 1.3 輸出（`USE_FAKE = True`）

```text
[1] [Context: This chunk is from ACME Corp's FY2025 Financial Performance Report, describing the Cloud Infrastructure division.]
Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.
[2] [Context: This chunk is from ACME Corp's FY2025 report, explaining what drove Cloud Infrastructure growth.]
The primary driver behind this growth was the enterprise adoption of the Kubernetes AutoScaler tool.
raw_chunk of #1: Operating margins for this segment improved to 28.4%, up 150 basis points year-over-year.
```

- `EnsembleRetriever` 把兩個 retriever 的結果合併、去重後回傳；每個 retriever `k=2`，所以最多 4 筆、這裡去重後 2 筆。合併規則見 [hybrid-search/02](../hybrid-search/02-ensemble-retriever-rrf.md)。
- `metadata["raw_chunk"]` 一路被保留到檢索結果。

---
## 2. 細節與限制

### 2.1 這個玩具範例看不出 BM25 的貢獻

只有 2 個 chunk、而且都來自同一份文件時，`ACME` 出現在每個 chunk 裡，`rank_bm25` 會給它**負的** IDF（實測 `get_scores(["ACME"])` 為 `[-0.106, -0.104]`）。要看 context 對 BM25 的效果，請看 [01-concept.md](01-concept.md) <u>Section 3.2</u> 那個多文件的實驗。

---
### 2.2 正式使用時加上 prompt caching（未實測）

每個 chunk 都要把**同一份全文**送一次。Anthropic 的做法是把 `<document>` 那段放在 prompt 前面並標上 `cache_control`，之後每個 chunk 只付 cache read（約 0.1× input 價格），他們估算一次性成本約每百萬 document tokens $1.02。注意 cache 只在 prefix 達到模型的最低 token 數時才會生效（Claude Haiku 5.5 為 512 tokens），而且預設 TTL 是 5 分鐘。細節見 [prompt-caching/01](../prompt-caching/01-radix-tries-and-caching.md) <u>Section 5</u>。

> [!note] `abatch` 的並行
> `abatch` 會同時送出所有 chunk 的請求。prompt caching 的 cache entry 要等第一個請求開始處理後才可用，所以全部同時送出時，前面幾個請求可能都是 cache miss。這一點是**推論**，未實測；實務上可以先送一個請求暖 cache，再平行送其他的。

---
## 3. 為什麼要把 `raw_chunk` 存進 metadata

### 3.1 兩種生成方式

`raw_chunk` 是一個 pass-through payload，讓你決定最後餵給 LLM 的是什麼：

```mermaid
flowchart LR
    R["檢索結果 #1<br>（用 context + 原文的向量 / BM25 找到）"] --> A["Option A：page_content<br>Context: This chunk is from ACME Corp's FY2025 …<br>Operating margins for this segment improved to 28.4% …"]
    R --> B["Option B：metadata raw_chunk<br>Operating margins for this segment improved to 28.4% …"]
    A --> LA["LLM 看得到 ACME、FY2025、Cloud Infrastructure"]
    B --> LB["LLM 只看到 this segment<br>不知道是哪家公司、哪個部門"]
```

- **Option A（標準）**：直接把 `doc.page_content` 給 LLM，它會看到 `[Context: ACME Corp FY2025...] Operating margins for this segment improved...`。
- **Option B（乾淨）**：檢索仍用合併字串算出的向量，但組 prompt 時只取原文：

```python
results = vectorstore.similarity_search("ACME operating margins")
prompt_context = "\n---\n".join(doc.metadata["raw_chunk"] for doc in results)
```

選 B 的代價是 LLM 看不到 context 裡的公司名、年份；如果 chunk 本身充滿代名詞，生成品質可能下降（**推論**）。

---
## Self-Test

1. 這個 pipeline 裡，哪一步會呼叫 LLM？呼叫幾次？
2. 在 LangChain 1.x，`EnsembleRetriever` 要從哪裡 import？
3. `raw_chunk` 存在 metadata 裡有什麼用？Option B 的風險是什麼？
4. 為什麼在這個 2-chunk 範例裡，BM25 對 `ACME` 的分數是負的？

<details>
<summary>答案</summary>

1. `generate_contextual_documents` 裡的 `chain.abatch`，每個 chunk 一次（這裡 2 次），只在 ingestion 時發生。
2. `from langchain_classic.retrievers import EnsembleRetriever`（`langchain.retrievers` 在 langchain 1.4.6 已不存在）。
3. 檢索用 context + 原文，生成時可以只餵原文，省 token、prompt 乾淨。風險是 LLM 看不到 context 補上的實體資訊，遇到代名詞多的 chunk 可能答錯。
4. 兩個 chunk 都含 `ACME`，出現在「超過一半」的文件中，`rank_bm25` 的 IDF 公式 `ln((N−n+0.5)/(n+0.5))` 變成負值。

</details>
