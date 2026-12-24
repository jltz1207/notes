---
title: ChromaDB Embedding Pipeline
aliases: [embedding function, dimension lock]
tags: [vector-store, chroma, embedding]
created: 2026-08-17
related: ["[[02-querying-and-filtering]]", "[[04-production-architecture]]"]
---

# Embedding Pipeline Management

## Embedding function

- 把文字變成 vector 的核心元件。
- 沒有指定時，Chroma 用基本的本機 model（`all-MiniLM-L6-v2`）。
- 這樣很方便，但正式的應用通常需要更好的理解能力（OpenAI），或更好的隱私（本機的 HuggingFace model）。

---
### 更換 model

- Chroma 有 utility module，可以輕鬆更換 model。換掉 embedding function，就是改變 database「理解」語言的方式。

#### Model A - OpenAI

理解能力強，要付費。

```python
from chromadb.utils import embedding_functions

# Define the function
openai_ef = embedding_functions.OpenAIEmbeddingFunction(
                api_key="YOUR_OPENAI_API_KEY",
                model_name="text-embedding-3-small"
            )

# Pass it to the collection
collection = client.get_or_create_collection(
    name="pro_docs",
    embedding_function=openai_ef
)
```

#### Model B - 本機 model

保護隱私，免費。

```python
huggingface_ef = embedding_functions.HuggingFaceEmbeddingFunction(
    api_key="YOUR_HF_TOKEN",
    model_name="sentence-transformers/all-mpnet-base-v2"
)
```

---
## 維度會鎖定

- 每個 model 都有固定的「維度」。
- **OpenAI small**：1536 維；**HuggingFace MiniLM**：384 維。

**Pipeline 的規則**：document 用 OpenAI 做 embedding，query 也**必須**用 OpenAI。拿 HuggingFace 的 vector 去查 OpenAI 的 collection，會因為維度不同而算不出來。

---
## Multimodal pipeline（文字 + 圖片）

**Multimodal** 搜尋很強大：用 **CLIP** 之類的 model，可以把圖片和文字都轉到*同一個* vector 空間。

**結果**：可以用文字描述搜尋圖片，也可以用圖片搜尋相似的圖片。

- 不需要標籤：AI 自己能辨認資料（圖片）。

```python
# Conceptualizing a Multimodal Collection
clip_ef = embedding_functions.OpenCLIPEmbeddingFunction()
image_collection = client.get_or_create_collection(
    name="product_photos",
    embedding_function=clip_ef
)
```

---
### 例子 - CLIP（Contrastive Language-Image Pre-training）

- 用數百萬組圖片和說明文字訓練。
- **兩個 encoder**：CLIP 有一個處理圖片，一個處理文字。
- **怎麼連起來**：訓練時，學會讓兩個 encoder 對同一個東西產生相同的輸出。

#### 兩個 encoder

1. **Image encoder**（例如 Vision Transformer）：把 2D 的像素變成 512 個數字的 vector。
2. **Text encoder**（例如 Transformer）：把一串文字變成 512 個數字的 vector。

要找出和文字最符合的圖片：

- 計算文字 vector 和圖片 vector 之間的數學差距。

---
### Pipeline 的樣子

正式的 pipeline 是這樣：

1. **Ingestion**：把一個資料夾的圖片送進 **image encoder**。
2. **儲存**：把這些 vector 存進 ChromaDB。
3. **Query**：使用者輸入 "red sports car"，把文字送進 **text encoder**。
4. **檢索**：Chroma 找出數學上最接近 "red sports car" 文字 vector 的圖片 vector。

---
### 實作

```python
from chromadb.utils.embedding_functions import OpenCLIPEmbeddingFunction
from chromadb.utils.data_loaders import ImageLoader

# 1. Setup the 'Multimodal' brain
embedding_function = OpenCLIPEmbeddingFunction()
data_loader = ImageLoader()  # Helps Chroma read image files

# 2. Create the collection
collection = client.create_collection(
    name="multimodal_gallery",
    embedding_function=embedding_function,
    data_loader=data_loader
)

# 3. Add an image (via its file path)
collection.add(
    ids=["img_001"],
    uris=["./photos/sunrise.jpg"]
)

# 4. Search using TEXT
results = collection.query(
    query_texts=["a bright morning"]
)
```
