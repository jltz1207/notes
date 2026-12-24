# Token

Models don't read words, and they don't read individual letters. Instead, they read **Tokens**—which are mathematical chunks of characters that represent common sequences of text. 

---
## What is a token

A token is the atomic baseline unit of processing for an LLM.

* As a general rule of thumb for English text: **1 token is approximately 4 characters, or about 0.75 words.**  
* Therefore, **100 tokens** roughly equals **75 words**.


When text is sent to an LLM, it passes through a specialized preprocessing script called a **Tokenizer** (such as OpenAI's *tiktoken* or Hugging Face's *Byte-Pair Encoding* algorithms). The tokenizer breaks strings down into integer ID numbers that match a pre-built vocabulary matrix.

---
### Visual Example of Tokenization:

Take the phrase: `"Learning FastAPI is fantastic!"` A tokenizer doesn't see a string. It fragments the sentence into chunks and maps them to an array of integers（實測 2026-12-24，tiktoken 0.14.0，`o200k_base`；換一個 tokenizer，ID 就不同）:

| Text Fragment | Token ID | Type |
| :---- | :---- | :---- |
| `Learning` | 54609 | Whole Word |
| `" Fast"` | 21597 | Word Fragment (with space) |
| `API` | 8180 | Word Fragment |
| `" is"` | 382 | Common Short Word (with space) |
| `" fantastic"` | 14667 | Whole Word (with space) |
| `!` | 0 | Punctuation Character |

---

## 2\. The Language and Character Bias

Tokenization rules are highly dependent on pattern frequency. Because LLM vocabularies are heavily optimized for English text, non-English languages and specialized text structures process tokens differently:

* **Spaces and Punctuation:** Spaces are usually absorbed into the beginning of the next word (e.g., `" cat"` is 1 token, but `"cat"` without a space might map differently depending on context).

* **Non-English Languages:** Because languages like Chinese, Japanese, Arabic, or Spanish appear less frequently in the initial training corpuses, they can be broken into smaller fragments. How much depends on the tokenizer:
    - 實測平均：一個中文字在 `cl100k_base` 約 **1.13 tokens**，在 `o200k_base` 約 **0.72 tokens**，見 [01-cjk-basics.md](../../../concept/advanced/rag_techniques/chunking/01-cjk-basics.md) <u>Section 3</u>。
    - 「一個中文字要 2–3 tokens」只適用於個別的字：例如罕見字 `龘`，在這兩個 tokenizer 都是 2 tokens（實測）；常用字 `我`、`你` 都是 1 token（實測）。
    - A common English word usually costs **1 token**.  
    
* **Code and Whitespace:** Indentations (like 4 spaces in Python) or repetitive brackets (`{{{}}}`) can inflate token counts when the tokenizer has no merged token for them. 實測：4 個空格在兩個 tokenizer 都只要 1 token；`{{{}}}` 在 `cl100k_base` 是 2 tokens，在 `o200k_base` 是 4 tokens。

---

