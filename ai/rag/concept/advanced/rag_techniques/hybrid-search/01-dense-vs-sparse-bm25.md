---
title: Hybrid Search — dense vs sparse retrieval 與 BM25
aliases: [hybrid search, dense retrieval, sparse retrieval, BM25, inverted index, WAND, SPLADE]
tags: [rag, retrieval, hybrid-search, bm25, good-practice]
created: 2026-08-17
related:
  - "[[02-ensemble-retriever-rrf]]"
  - "[[03-hybrid-code-example]]"
  - "[[01-concept]]"
  - "[[01-cjk-basics]]"
---
# Hybrid Search `[Good Practice]`

> [!summary] TL;DR
> - Hybrid search = **dense vector search（語意）** + **sparse search（keyword / lexical）**，再把兩份排名合併（RRF，見 [02-ensemble-retriever-rrf.md](02-ensemble-retriever-rrf.md)）。
> - Dense 懂同義詞和意圖，但對罕見詞、料號、錯誤代碼、精確字串很弱；sparse（BM25）剛好相反。
> - BM25 = IDF（罕見詞權重高）× 詞頻飽和（`k1`）× 文件長度正規化（`b`）。查詢時用 inverted index + WAND 跳過不可能進 top-k 的文件。
> - **實測陷阱（LangChain `BM25Retriever`）**：預設 tokenizer 就是 `text.split()`，**不轉小寫、不去標點、不做 stemming**：`python` 對不到 `Python`、`reptile` 對不到 `reptiles`；中文整句變成一個 token，搜「图书馆」分數全是 0。
> - **實測陷阱 2**：底層 `rank_bm25.BM25Okapi` 的 IDF 公式和 Lucene 不同（沒有 `+1`），出現在一半文件的詞 IDF = 0，超過一半是負值；而且分數全為 0 時仍會回傳 `k` 筆文件。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-community 0.4.2、rank-bm25 0.2.2。
> - <u>Section 1</u>–<u>Section 3</u> 的原理（BM25 公式、WAND、SPLADE）是教科書內容，未逐一對照論文；<u>Section 4</u> 是實測，並對照了 `langchain_community/retrievers/bm25.py` 和 `rank_bm25.py` 原始碼。

---
## 1. Dense vs Sparse

### 1.1 為什麼需要兩種

標準 vector search 擅長理解概念，但常常在**精確 token 比對**、專有名詞、英數混合字串（序號、API endpoint 名稱）上失手。Hybrid search 用 sparse search 補這個洞，同時保有語意深度和精確度。

---
### 1.2 圖解：兩個 query，兩種 retriever 各自看到什麼

用 <u>Section 1.3</u> 實測的分數：

```mermaid
flowchart LR
    Q1["Query：auto repair"] -->|"BM25：5 份全是 0<br>沒有任何共同的字"| X1["❌ 什麼都沒找到"]
    Q1 -->|"dense cosine 0.758（第一名）"| D1["✅ Regular car maintenance<br>keeps your vehicle running smoothly."]
    Q2["Query：ERR_4012"] -->|"BM25 0.886<br>其他 3 份都是 0"| D2["✅ Error ERR_4012 means<br>the authentication token expired."]
    Q2 -->|"dense cosine 0.82（第一名）"| D2
    Q2 -.->|"dense cosine 0.79（只差 0.03）"| D3["Error ERR_4102 means<br>the request payload is invalid."]
```

- **auto repair**：沒有共同的字，BM25 完全失效；dense 懂 repair ≈ maintenance。
- **ERR_4012**：dense 也排對，但和長得很像的 `ERR_4102` 只差 0.03；BM25 只有正確的那份非零，**分得很乾淨**。Hybrid 把兩邊的名次合併（RRF，見 [02-ensemble-retriever-rrf.md](02-ensemble-retriever-rrf.md)）。

| | Dense retrieval（semantic） | Sparse retrieval（lexical / keyword） |
| :-- | :-- | :-- |
| 怎麼運作 | 用預訓練 embedding model（OpenAI text-embedding-3、BGE、Cohere v3 等）把文件和 query 轉成高維向量，用 cosine similarity、dot product 或 L2 距離比較 | 把文字 token 化成 sparse vector（維度 = 詞彙表裡的詞），演算法有 BM25、TF-IDF，或 neural sparse（SPLADE） |
| 強項 | 同義詞、隱含意圖、領域 context、跨語言概念 | 精確字串、唯一 ID、名稱、錯誤代碼 |
| 弱項 | 罕見詞、未見過的縮寫、料號、精確程式碼片段、細粒度 metadata 過濾 | 完全看不懂意圖和改寫（搜「auto repair」對不到「car maintenance」） |

---
### 1.3 實測

```python
import numpy as np
from langchain_community.retrievers import BM25Retriever
from langchain_community.embeddings import FastEmbedEmbeddings

emb = FastEmbedEmbeddings(model_name="BAAI/bge-small-en-v1.5")
def compare(texts, q):
    r = BM25Retriever.from_texts(texts)
    D, v = np.array(emb.embed_documents(texts)), np.array(emb.embed_query(q))
    cos = D @ v / (np.linalg.norm(D, axis=1) * np.linalg.norm(v))
    print(q, "\n  bm25 ", [round(float(x), 3) for x in r.vectorizer.get_scores(r.preprocess_func(q))],
             "\n  dense", [round(float(x), 3) for x in cos])

compare(["The Python programming language is great for data science and AI.",
         "Java is an object-oriented programming language popular in enterprise environments.",
         "The HTTP 500 status code means Internal Server Error.",
         "Snakes are limbless, elongated reptiles of the suborder Serpentes.",
         "Regular car maintenance keeps your vehicle running smoothly."], "auto repair")
compare(["Error ERR_4021 means the project quota was exceeded.",
         "Error ERR_4012 means the authentication token expired.",
         "Error ERR_4102 means the request payload is invalid.",
         "Authentication failures are usually caused by expired credentials."], "ERR_4012")
```

```text
auto repair
  bm25  [0.0, 0.0, 0.0, 0.0, 0.0]
  dense [0.42, 0.467, 0.495, 0.342, 0.758]
ERR_4012
  bm25  [0.0, 0.886, 0.0, 0.0]
  dense [0.72, 0.82, 0.79, 0.573]
```

- 負面結果：原本預期 dense 會把 `ERR_4012` 排錯，實測沒有，只是差距很小。換成更大的語料、或更多長得像的代碼時會不會排錯，**未實測**。

---
## 2. Sparse retrieval 的五個步驟

### 2.1 圖解：query「Fast vector!」走過五個步驟

語料用 <u>Section 2.3</u> 的三份文件：

```mermaid
flowchart TD
    S1["Step 1 Tokenize + 正規化<br>Fast vector! → fast, vector"] --> S2["Step 2 查 inverted index<br>fast → Doc 1, Doc 2<br>vector → Doc 1, Doc 3"]
    S2 --> S3["Step 3 BM25 計分（Lucene 公式，k1=1.2、b=0.75）<br>Doc 1 = 0.47 + 0.47 = 0.94<br>Doc 2 = 0.47 · Doc 3 = 0.47"]
    S3 --> S4["Step 4 WAND（示意）<br>只要 top-1 時：Doc 2、Doc 3 各只含 1 個 query 詞，<br>分數上限 0.47 低於已知的 0.94 → 不必算完整分數"]
    S4 --> S5["Step 5（可選）Learned sparse（示意）<br>SPLADE 幫 Doc 1 加上 quick、embedding 等原文沒有的詞"]
```

- Step 1–3 的數字是**實測**（用 <u>Section 2.4</u> 的 Lucene 公式手寫計算）：`fast`、`vector` 各出現在 3 份裡的 2 份，IDF 都是 `ln(1 + 1.5/2.5) = 0.47`。
- Step 4、5 是示意，用來說明機制，沒有實際跑 WAND / SPLADE。

```python
import math
docs = {"Doc 1": ["fast", "vector", "search"], "Doc 2": ["fast", "search", "algorithm"],
        "Doc 3": ["vector", "database", "index"]}
N, k1, b = len(docs), 1.2, 0.75
avgdl = sum(map(len, docs.values())) / N
idf = lambda t: math.log(1 + (N - (n := sum(t in d for d in docs.values())) + 0.5) / (n + 0.5))
for name, d in docs.items():
    s = sum(idf(t) * d.count(t) * (k1 + 1) / (d.count(t) + k1 * (1 - b + b * len(d) / avgdl))
            for t in ["fast", "vector"] if t in d)
    print(name, round(s, 2))
```

```text
Doc 1 0.94
Doc 2 0.47
Doc 3 0.47
```

---
### 2.2 Step 1：Tokenization 與正規化

文件和 query 都要經過同樣的前處理：

1. **Tokenization**：切成詞、term 或 n-gram。
2. **轉小寫、正規化**：去掉標點和特殊字元。
3. **移除 stop words**（可選）：過濾高頻低資訊的詞（the、is、at）。
4. **Stemming / lemmatization**：還原詞根（running、runs、ran → run）。

例：`"How to index documents?"` → `["index", "document"]`（how、to 被當成 stop words 移除，documents 被還原成 document）。

> [!warning] 這是「理想的」前處理，不是每個工具的預設
> LangChain `BM25Retriever` 預設**四步都沒做**，只用空白切（<u>Section 4.1</u>）。

---
### 2.3 Step 2：Inverted index

Sparse retrieval 快，是因為用 inverted index，而不是逐行掃整個語料。Inverted index 把每個詞對應到一個 **postings list**：出現這個詞的文件 ID 和詞頻。

三份文件：Doc 1 *Fast vector search*、Doc 2 *Fast search algorithms*、Doc 3 *Vector database indexing*。經過 stemming（algorithms → algorithm、indexing → index）後：

| Term | Postings list（Doc ID, tf） |
| :-- | :-- |
| algorithm | (Doc 2, 1) |
| database | (Doc 3, 1) |
| fast | (Doc 1, 1), (Doc 2, 1) |
| index | (Doc 3, 1) |
| search | (Doc 1, 1), (Doc 2, 1) |
| vector | (Doc 1, 1), (Doc 3, 1) |

> [!note] 和原筆記的差異
> 原筆記表格裡 `algorithm` 做了 stemming，`indexing` 卻沒有，前後不一致；這裡統一成都做 stemming。

---
### 2.4 Step 3：BM25 公式

只數重疊詞不夠，常見詞出現很多次卻沒有資訊量。BM25（Best Matching 25）是 TF-IDF 的演進版。文件 *D* 對 query *Q*（詞 *q₁…qₙ*）的分數：

```text
Score(D, Q) = Σᵢ IDF(qᵢ) · f(qᵢ, D) · (k₁ + 1) / ( f(qᵢ, D) + k₁ · (1 − b + b · |D| / avgdl) )
```

1. **IDF（Inverse Document Frequency）**：出現在越多文件的詞，權重越低。罕見詞（`PostgreSQL`）權重高於常見詞（`system`）。Lucene / Elasticsearch 的版本：
   ```text
   IDF(qᵢ) = ln( 1 + (N − n(qᵢ) + 0.5) / (n(qᵢ) + 0.5) )
   ```
   *N* 是文件總數、*n(qᵢ)* 是含有該詞的文件數。`+1` 讓 IDF 永遠為正。
2. **詞頻飽和（f(qᵢ, D) 與 k₁）**：詞出現 10 次比 1 次分數高，但 100 次不會線性放大，避免 keyword stuffing。*k₁* 常見值 1.2–2.0（`rank_bm25` 預設 1.5）。
3. **文件長度正規化（|D|、avgdl、b）**：長文件自然含有較多詞，要往下調。*b* 常見值 0.75，越大越懲罰長文件。

---
### 2.5 Step 4：查詢執行與 WAND

1. **抽出 query 詞**：用同樣的前處理 token 化。
2. **取 postings lists**：在 inverted index 查每個 query 詞。
3. **WAND（Weak AND）/ Block-Max WAND 剪枝**：不對「含任一 query 詞的所有文件」都算完整 BM25，而是先算每份文件的**分數上限**，上限打不過目前 top-k 門檻的文件就跳過，大幅提升吞吐量。
4. **加總分數**：對留下來的候選文件，把每個詞的 BM25 貢獻加起來。

---
### 2.6 Step 5：Learned sparse（SPLADE、uniCOIL）

傳統 BM25 只能精確比對 token。Learned sparse 用語言模型（如 BERT）預測 sparse vector 的權重：

1. **Term expansion**：即使原文沒有，也幫文件加上相關詞的權重（原文寫「car」，可能在「automobile」維度給非零權重）。
2. **Contextual weighting**：權重由模型依上下文產生，不只靠固定的 BM25 公式。
3. **仍存成 inverted index**：保留 lexical search 的查詢速度，同時獲得一些語意能力。

---
## 3. 實務流程

### 3.1 圖解：一個 query 跑完 hybrid search

用 [03-hybrid-code-example.md](03-hybrid-code-example.md) 的 query `HTTP 500 status code`、兩邊各取 `k=2`：

```mermaid
flowchart TD
    Q["query：HTTP 500 status code"] --> B["BM25Retriever k=2<br>1. The HTTP 500 status code …（3.511）<br>2. Snakes are limbless …（0 分，仍被回傳）"]
    Q --> D["dense k=2<br>1. The HTTP 500 status code …（0.887）<br>2. Java is an object-oriented …（0.484）"]
    B --> F["RRF 融合 + 去重<br>HTTP 500 兩邊都第一 → 分數加總"]
    D --> F
    F --> O["回傳 3 筆<br>HTTP 500 · Snakes · Java<br>2 + 2 − 重疊 1 = 3"]
```

- 兩邊各取 `k` 筆時，回傳 `k` 到 `2k` 筆，看重疊多少。原因和固定筆數的做法見 [02-ensemble-retriever-rrf.md](02-ensemble-retriever-rrf.md) <u>Section 3</u>。
- 3 筆裡有 2 筆是雜訊：RRF 不會過濾低分，見 [03-hybrid-code-example.md](03-hybrid-code-example.md) <u>Section 2.2</u>。

---
## 4. 實測：LangChain `BM25Retriever` 的實際行為

### 4.1 預設 tokenizer 不做任何正規化

`langchain_community/retrievers/bm25.py`：

```python
def default_preprocessing_func(text: str) -> List[str]:
    return text.split()
```

```python
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever

docs = [Document(page_content=t) for t in [
    "The Python programming language is great for data science and AI.",
    "Java is an object-oriented programming language popular in enterprise environments.",
    "The HTTP 500 status code means Internal Server Error.",
    "Snakes are limbless, elongated reptiles of the suborder Serpentes.",
]]
r = BM25Retriever.from_documents(docs, k=4)
v = r.vectorizer
print("k1,b,eps:", v.k1, v.b, v.epsilon)
for q in ["HTTP 500 status code", "http 500 status code", "python", "Python", "reptiles", "reptile"]:
    print(f"{q!r:24} scores={[round(float(x), 3) for x in v.get_scores(r.preprocess_func(q))]}")
```

```text
k1,b,eps: 1.5 0.75 0.25
'HTTP 500 status code'   scores=[0.0, 0.0, 3.511, 0.0]
'http 500 status code'   scores=[0.0, 0.0, 2.633, 0.0]
'python'                 scores=[0.0, 0.0, 0.0, 0.0]
'Python'                 scores=[0.801, 0.0, 0.0, 0.0]
'reptiles'               scores=[0.0, 0.0, 0.0, 0.878]
'reptile'                scores=[0.0, 0.0, 0.0, 0.0]
```

- 大小寫敏感：`http` 少了一個詞的分數，`python` 完全對不到。
- 沒有 stemming：`reptile` ≠ `reptiles`。
- 標點黏在詞上：原文 `AI.`、`Error.` 的 token 帶句點，搜 `AI` 也對不到（由 `split()` 行為**推論**）。

---
### 4.2 中文：整句變成一個 token

```python
zh = [Document(page_content=t) for t in ["北京大学图书馆今天开放", "上海的图书馆明天关闭", "我喜欢学习人工智能"]]
rz = BM25Retriever.from_documents(zh, k=3)
print(rz.preprocess_func("北京大学图书馆今天开放"))
print([round(float(x), 3) for x in rz.vectorizer.get_scores(rz.preprocess_func("图书馆"))])
rc = BM25Retriever.from_documents(zh, k=3, preprocess_func=list)  # 退而求其次：一字一 token
print([round(float(x), 3) for x in rc.vectorizer.get_scores(list("图书馆"))])
```

```text
['北京大学图书馆今天开放']
[0.0, 0.0, 0.0]
[0.22, 0.23, 0.0]
```

```mermaid
flowchart LR
    T["文件：北京大学图书馆今天开放"] -->|"預設 split()"| A["1 個 token<br>北京大学图书馆今天开放"]
    T -->|"preprocess_func=list"| B["11 個 token<br>北 京 大 学 图 书 馆 今 天 开 放"]
    A -->|"query 图书馆 也是 1 個 token<br>和整句不相等"| SA["score 0.0 ❌"]
    B -->|"query 拆成 图 书 馆<br>3 個字都對得到"| SB["score 0.22 ✅"]
```

- 同一個 query、同一份文件，只差在 tokenizer：預設 `split()` 得 0.0，改成逐字切得 0.22。
- 預設會失敗，是因為中文沒有空白，整句變成 1 個 token，`图书馆` 對不到。

> [!warning] 中文語料一定要換 `preprocess_func`
> 預設設定下，中文 BM25 等於「整句完全相同才命中」。最簡單的修法是 `preprocess_func=list`（unigram），比較好的做法是用中文分詞器（例如 jieba，**未實測**）或 bigram。背景見 [chunking/01-cjk-basics.md](../chunking/01-cjk-basics.md) <u>Section 2</u>。

---
### 4.3 `rank_bm25` 的 IDF 和 Lucene 不同

`BM25Retriever` 底層是 `rank_bm25.BM25Okapi`，IDF 是：

```text
idf = ln(N − n + 0.5) − ln(n + 0.5)        # 沒有 Lucene 的 +1
負值會被換成 epsilon × 平均 IDF（epsilon 預設 0.25）
```

N = 4 時兩種公式的差別（實測）：

```text
n=1: rank_bm25 raw=0.847  lucene=1.204
n=2: rank_bm25 raw=0.000  lucene=0.693
n=3: rank_bm25 raw=-0.847  lucene=0.357
```

- 出現在**剛好一半**文件的詞，IDF = 0，對分數完全沒貢獻（實測上面 4 份文件裡的 `programming`、`The` 都是 0.0）。
- 出現在**超過一半**的詞 IDF 為負，會被換成 `epsilon × 平均 IDF`；平均 IDF 本身也可能是負的，所以小語料會出現負分（[contextual-retrieval/02](../contextual-retrieval/02-code-example.md) <u>Section 2.1</u> 就遇到）。
- 結論：**小語料的 BM25 實驗結果不可靠**，這是 `rank_bm25` 的實作特性，不是 BM25 本身的問題。Elasticsearch / OpenSearch 用的是 Lucene 版本。

---
### 4.4 分數全為 0 時仍會回傳 `k` 筆

`get_top_n` 對分數做排序後直接取前 `k` 筆，不檢查分數是否 > 0。實測 query `snake`（文件裡只有 `Snakes`，對不到）時，BM25 仍回傳 `Snakes are limbless…` 排第一：所有分數都是 0，`argsort` 對同分取了索引最大的那份，剛好是它。**這是巧合，不是 BM25 找到的。** 詳細輸出見 [03-hybrid-code-example.md](03-hybrid-code-example.md) <u>Section 2</u>。

---
## Self-Test

1. Dense 和 sparse retrieval 各自的弱點是什麼？為什麼合起來互補？
2. BM25 公式裡的 IDF、`k1`、`b` 各自控制什麼？
3. WAND 怎麼加速查詢？
4. LangChain `BM25Retriever` 預設的 tokenizer 是什麼？會造成哪三種漏抓？
5. 為什麼 `rank_bm25` 在只有 4 份文件的語料裡，`programming` 對分數沒有貢獻？

<details>
<summary>答案</summary>

1. Dense 對罕見詞、料號、精確字串弱；sparse 不懂同義詞與意圖。一個補語意、一個補精確比對。
2. IDF：罕見詞權重高；`k1`：詞頻飽和速度（避免 keyword stuffing）；`b`：長文件的懲罰程度。
3. 先算每份文件的分數上限，上限低於目前 top-k 門檻的文件直接跳過，不必算完整分數。
4. `text.split()`。大小寫不同（`python` vs `Python`）、詞形不同（`reptile` vs `reptiles`）、沒有空白的語言（中文整句一個 token）；另外標點會黏在詞上。
5. `programming` 出現在 2/4 份文件，`rank_bm25` 的 IDF `ln(N−n+0.5) − ln(n+0.5)` = `ln(2.5) − ln(2.5)` = 0。

</details>
