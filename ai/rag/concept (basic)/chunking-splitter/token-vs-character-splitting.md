# Token-based vs Character-based (Splitting)

# Character-based (default)

## Code

```python
class RecursiveChunks(BaseChunker):
    def chunk(self, documents: list[Document]) -> list[Document]:  # return: list of document
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=200, separators=["\n\n", "\n", " ", ""])
        return splitter.split_documents(documents)
```

- chunk\_size, chunk\_overlap  
- number of character is the base unit to count

\- \- \- \- \- \- \- \- \- \- \-

## Counting Character

The following Character is counted as 1 character 

| Input / Character | Visual Representation | `len()` Count |
| :---- | :---- | :---- |
| Space | `" "` | 1 |
| Line break | `"\n"` | 1 |
| Tab | `"\t"` | 1 |
| Period | `"."` | 1 |
| Comma | `","` | 1 |
| Exclamation | `"!"` | 1 |
| Single Letter | `"A"` | 1 |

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

## Pros (Guarantees)

**A. Perfect Alignment with Context Windows**

Because the chunk sizes are measured in the model's native currency (tokens), there is zero guesswork. If you configure a chunk size of 512 tokens, every single chunk is guaranteed to be ≤ 512 tokens when fed to the model—regardless of whether the text is English prose, Python code, or multilingual text.

**B. Deterministic Token Budgeting**

When building complex LLM prompts (such as RAG pipelines or multi-agent workflows), you must allocate your total context window across several distinct "buckets":

Total Window = System Prompt + Retrieved Chunks + User Input

With token-based splitting, you can construct exact mathematical budgets:

N_chunks × Chunk Size (Tokens) = Exact Context Usage

For instance, if your model context is 8,192 tokens:

- System Prompt: 500 tokens
- User Query: 100 tokens
- Generation Reserve: 2,000 tokens
- Remaining for Retrieval: 5,592 tokens

If your chunks are strictly split at 500 tokens, you know with 100% certainty that you can inject up to 11 chunks (11 × 500 = 5,500 tokens) without ever overflowing the context window or risking silent truncation.

---

## Character-Based vs Token-Based Splitting

| Feature | Character-Based Splitting | Token-Based Splitting |
| :---- | :---- | :---- |
| **Measurement Unit** | Counts raw individual characters (letters, numbers, spaces, punctuation). | Counts tokens using the specific tokenizer of your target LLM (e.g., Tiktoken for OpenAI, Hugging Face Tokenizers). |
| **How it Works** | Splits strictly when a character count limit is reached (e.g., every 500 characters), or at nearest character boundaries like `\n` or spaces. | Converts text into tokens first, then splits at a specific token count threshold (e.g., every 256 tokens). |
| **Pros** | Fast, lightweight, language-agnostic, and requires no external model or tokenizer dependencies. | **Prevents context window overflow** by aligning perfectly with LLM context limits. Preserves exact token budgeting. |
| **Cons** | Ignores model limits. A 500-character chunk might be 100 tokens in English, but 400+ tokens in other cases. | Slightly slower; requires loading a tokenizer library. |

**The Character-Based Vulnerability**

If you set a hard character chunk limit (say, 2,000 characters per chunk) and retrieve 5 chunks to pass into your prompt:

- If the chunks are standard English text, 10,000 characters ≈ 2,500 tokens.
- If those same chunks contain code snippets, detailed JSON payloads, or non-English text, 10,000 characters can easily skyrocket to 7,000+ tokens.

If your target prompt buffer only allocated 4,000 tokens for context, the character-based approach unexpectedly overflows the context window, resulting in API errors (like `context_length_exceeded`) or truncated prompts.








