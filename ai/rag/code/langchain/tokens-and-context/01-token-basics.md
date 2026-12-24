---
title: Token 基礎
aliases: [token, token basics]
tags: [llm, token, langchain]
created: 2026-08-03
related: ["[[01-cjk-basics]]", "[[02-usage-metadata]]"]
---

# Token

模型讀的不是單字，也不是一個個字母，而是 **token**：代表常見文字序列的一小段字元。

---
## Token 是什麼

Token 是 LLM 處理文字的最小單位。

* 英文的經驗法則：**1 token 約 4 個字元，或約 0.75 個單字**。
* 所以 **100 tokens** 大約是 **75 個單字**。

文字送進 LLM 之前，會先經過一個叫 **tokenizer** 的前處理程式（例如 OpenAI 的 *tiktoken*，或 Hugging Face 的 *Byte-Pair Encoding* 演算法）。Tokenizer 把字串切開，換成對應到固定 vocabulary 的整數 ID。

---
### 圖解 tokenization

以 `"Learning FastAPI is fantastic!"` 為例，tokenizer 把句子切成小段，再對應到一串整數（實測 2026-12-24，tiktoken 0.14.0，`o200k_base`；換一個 tokenizer，ID 就不同）：

| 文字片段 | Token ID | 類型 |
| :---- | :---- | :---- |
| `Learning` | 54609 | 完整單字 |
| `" Fast"` | 21597 | 單字的一部分（含空格） |
| `API` | 8180 | 單字的一部分 |
| `" is"` | 382 | 常見短字（含空格） |
| `" fantastic"` | 14667 | 完整單字（含空格） |
| `!` | 0 | 標點符號 |

---
## 2. 語言和字元的偏差

Tokenization 的規則取決於各種片段出現的頻率。LLM 的 vocabulary 主要針對英文最佳化，所以其他語言和特殊格式的文字，切出來的結果不同：

* **空格和標點**：空格通常併入下一個單字的開頭。例如 `" cat"` 和沒有空格的 `"cat"` 都是 1 token，但 ID 不同（實測，兩個 tokenizer 都是）。
* **非英文語言**：中文、日文、阿拉伯文、西班牙文在訓練語料裡較少出現，可能被切得比較碎。切多碎要看 tokenizer：
    - 實測平均：一個中文字在 `cl100k_base` 約 **1.13 tokens**，在 `o200k_base` 約 **0.72 tokens**，見 [01-cjk-basics.md](../../../concept/advanced/rag_techniques/chunking/01-cjk-basics.md) <u>Section 3</u>。
    - 「一個中文字要 2–3 tokens」只適用於個別的字：例如罕見字 `龘`，在這兩個 tokenizer 都是 2 tokens（實測）；常用字 `我`、`你` 都是 1 token（實測）。
    - 常見的英文單字通常是 **1 token**。
* **Code 和空白**：縮排（例如 Python 的 4 個空格）或重複的括號（`{{{}}}`），在 tokenizer 沒有對應的合併 token 時，token 數會變多。實測：4 個空格在兩個 tokenizer 都只要 1 token；`{{{}}}` 在 `cl100k_base` 是 2 tokens，在 `o200k_base` 是 4 tokens。
