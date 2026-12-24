---
title: Token-based 與 character-based splitting
aliases: [token splitting, character splitting, length_function]
tags: [rag, chunking, token]
created: 2026-08-03
related: ["[[01-chunking-classification]]"]
---

# Token-based vs Character-based (Splitting)

---
# Character-based（預設）

## Code

```python
class RecursiveChunks(BaseChunker):
    def chunk(self, documents: list[Document]) -> list[Document]:  # return: list of document
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=200, separators=["\n\n", "\n", " ", ""])
        return splitter.split_documents(documents)
```

- chunk_size、chunk_overlap 的單位都是字元數

---
## 怎麼算字元

以下每一個都算 1 個字元：

| 輸入 / 字元 | 寫法 | `len()` 結果 |
| :---- | :---- | :---- |
| 空格 | `" "` | 1 |
| 換行 | `"\n"` | 1 |
| Tab | `"\t"` | 1 |
| 句號 | `"."` | 1 |
| 逗號 | `","` | 1 |
| 驚嘆號 | `"!"` | 1 |
| 單一字母 | `"A"` | 1 |

---
# Token-Based

## Code

```python
import tiktoken
from langchain_text_splitters import RecursiveCharacterTextSplitter

tokenizer = tiktoken.get_encoding("cl100k_base")

def tiktoken_len(text):
    return len(tokenizer.encode(text))

splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,          # Now 500 tokens (~2000 characters)
    chunk_overlap=50,        # ~10% overlap is a good baseline
    length_function=tiktoken_len,
    separators=["\n\n", "\n", " ", ""]
)
```

---
## 優點（可以保證的事）

**A. 和 context window 完全對齊**

Chunk size 直接用模型的單位（token）計算，不用猜。設定 512 tokens，每個 chunk 送進模型時就保證 ≤ 512 tokens，不管內容是英文、Python code 還是多語言文字。

**B. Token 預算可以事先算準**

組合複雜的 LLM prompt（例如 RAG pipeline 或 multi-agent workflow）時，要把 context window 分給幾個區塊：

Context window 總量 = System Prompt + 檢索到的 Chunks + User Input

用 token 切的話，預算可以算得很精確：

N_chunks × Chunk Size（tokens）= 實際的 context 用量

例如模型的 context 是 8,192 tokens：

- System prompt：500 tokens
- User query：100 tokens
- 保留給生成：2,000 tokens
- 剩下給檢索：8,192 − 500 − 100 − 2,000 = 5,592 tokens

Chunk 嚴格切成 500 tokens 時，可以確定最多放 11 個 chunk（11 × 500 = 5,500 tokens），不會超出 context window，也不會被靜默截斷。

---
## Character-Based vs Token-Based Splitting

| 項目 | Character-based | Token-based |
| :---- | :---- | :---- |
| **計算單位** | 個別字元（字母、數字、空格、標點） | 目標 LLM 的 tokenizer 算出的 token（例如 OpenAI 用 Tiktoken、Hugging Face Tokenizers） |
| **運作方式** | 達到字元數上限就切（例如每 500 個字元），或切在最近的邊界（例如 `\n` 或空格） | 先把文字轉成 token，再依 token 數切（例如每 256 tokens） |
| **優點** | 快、輕量、不分語言，不需要外部模型或 tokenizer | 和 LLM 的 context 上限對齊，**避免 context window 溢出**；token 預算精確 |
| **缺點** | 不管模型的上限。500 字元的 chunk 在英文可能是 100 tokens，其他情況可能超過 400 tokens | 稍慢；要載入 tokenizer library |

**Character-based 的弱點**

假設設定固定的字元上限（每個 chunk 2,000 字元），取回 5 個 chunk 放進 prompt：

- 一般英文文字：10,000 字元 ≈ 2,500 tokens。
- 同樣長度但包含 code、詳細的 JSON payload 或非英文文字：10,000 字元很容易超過 7,000 tokens。

如果 prompt 只分配 4,000 tokens 給 context，character-based 就會意外超出 context window，造成 API 錯誤（例如 `context_length_exceeded`）或 prompt 被截斷。
