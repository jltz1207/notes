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

Take the phrase: `"Learning FastAPI is fantastic!"` A tokenizer doesn't see a string. It fragments the sentence into chunks and maps them to an array of integers:

| Text Fragment | Token ID | Type |
| :---- | :---- | :---- |
| Learning | 46302 | Whole Word |
| Fast | 6112 | Word Fragment (with space) |
| API | 8241 | Word Fragment |
| is | 318 | Common Short Word |
| fantastic | 14120 | Whole Word |
| \! | 0 | Punctuation Character |

---

## 2\. The Language and Character Bias

Tokenization rules are highly dependent on pattern frequency. Because LLM vocabularies are heavily optimized for English text, non-English languages and specialized text structures process tokens differently:

* **Spaces and Punctuation:** Spaces are usually absorbed into the beginning of the next word (e.g., `" cat"` is 1 token, but `"cat"` without a space might map differently depending on context).

* **Non-English Languages:** Because languages like Chinese, Japanese, Arabic, or Spanish appear less frequently in the initial training corpuses, they are broken into smaller fragments. A single Chinese character often costs **2 to 3 tokens**, whereas a single English word costs **1 token**.  
    
* **Code and Whitespace:** Indentations (like 4 spaces in Python) or repetitive brackets (`{{{}}}`) can quickly inflate token counts if the tokenizer has to evaluate each space individually.

---

