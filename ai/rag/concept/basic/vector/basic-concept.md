# Vector

- Vectors in AI is as a bridge between "human meaning" and "machine math."  
- is a mathematical representation of what that data actually means.



## What is it?

a vector is simply a list of floating-point numbers   
\[1.0, 2.5, 3.22\]



## The Semantic Space

- a giant 3D map of every concept in the human language  
- Vector is the **"GPS Coordinate"** for where a piece of information lives on that map  
- Two data with similar vector **\=\>** have similar meanings

![][image1]



## How does the vector being created

### 1\) Tokenization

- a word is split into tokens (chunks of characters)  
- multi-processing \=\> \['multi', 'process', 'ing'\]

1.1) **Sub-word split**

- **Jason** → `["Jason"]` (Common name, usually 1 token)
- **is** → `["is"]` (Very common, 1 token)
- **Cupidizing** → `["Cupid", "izing"]` (Split into root + suffix)
- **the** → `["the"]` (1 token)
- **payroll** → `["pay", "roll"]` (Split into two distinct concepts)

1.2) **The Final Token List**

-  Every chunk of text is mapped to a specific integer in the model's brain

**The Token String List:**
```
["Jason", " is", " Cupid", "izing", " the", " pay", "roll"]
```

**The Numerical ID List (What the AI actually processes):**
```
[34211, 318, 15420, 4212, 262, 1201, 8932]
```


### 2\) The Initial Embedding (Lookup) 

- similar to look up a dictionary


Imagine a spreadsheet with 50,000 rows (one for every possible token) and 1,536 columns (the "dimensions" of the vector).

At this stage, these are Static Vectors. They represent the general meaning of the word but don't know anything about the rest of your sentence yet.

Data structure: List of list\[float\] (2d array)

#### The "Internal Dictionary" (The Matrix)

| Term | Mathematical Shape | What it represents |
| :---- | :---- | :---- |
| Token ID | **Scalar** (Integer) | The "Key" (e.g., 6721 for "Python"). |
| Embedding | **Vector** (1D List) | The "Value" (the 1,536 numbers for that specific token). |
| Embedding Matrix | **Matrix** (2D Table) (Dictionary\<int, float\[\]\>) | The "Database" (the collection of all vectors for all tokens). Matrix\[token ID\] \= float\[\] |

Example

Token ID (6721) → Matrix Row (Vector) → [0.12, -0.45, ..., 0.88]

Why 1536 numbers for a token? Each column (dimension) represents a "Semantic Feature." While we can't always name them 1536 dimensional coordinate:

| Dimension | Feature (Conceptual) | Value for "Python" | Value for "Snake" |
| :---- | :---- | :---- | :---- |
| **Dim 1** | Is it a animal? | -0.95 (No) | +0.92 (Yes) |
| **Dim 2** | Is it related to tech? | +0.88 (Yes) | -0.85 (No) |
| **Dim 3** | Is it "poisonous"? | 0.01 (Neutral) | +0.75 (Yes) |



## 3\) The Transformer Layers (The Contextualizer)

the Transformer takes those "Static" vectors (which are just general definitions) and puts them through a high-speed "Social Network" analysis. This is where the model stops looking at words in isolation and starts looking at how they influence each other.

- main 3 layers, **Self-Attention**, **Multi-Head Attention**, and the **Feed-Forward Network**  
- Static Vectors **\=\>** Contextual Embeddings  
- returning data structure similar to (step 2\)

### Compare to \<Step 2\>

**1. The "Ambiguity" Problem**

In Step 2 (Static), the model is "blind" to the rest of the sentence. It simply grabs the pre-stored vector for a token.

- **Step 2 Result:** The word **Java** always has the same vector. It is roughly 50% "Coffee" and 50% "Programming."
- **Step 3 Result:** If the sentence is *"I'm drinking a hot Java,"* the Transformer shifts the vector toward the **"Beverage"** neighborhood. If the sentence is *"I'm debugging Java,"* it shifts toward **"Software."**

**2. Key Differences at a Glance**

| Feature | Step 2: Static Embedding | Step 3: Contextual Embedding |
| :---- | :---- | :---- |
| **Dependency** | Independent (Only looks at the token ID). | Dependent (Looks at every other token in the list). |
| **Uniqueness** | The token `split` always has the same numbers. | `split` in "split a string" ≠ `split` in "split the bill." |
| **Knowledge** | General semantic "flavor." | Precise intent and grammatical role. |
| **Mathematical Position** | A fixed "Anchor Point." | A "Dynamic Coordinate" that has been pushed/pulled. |

**3. Relationship Mapping**

Step 2 knows what words *are*, but Step 3 knows how words *interact*.

- **Step 2:** Sees "Jason," "is," "coding." It knows they are a person, a verb, and an action.
- **Step 3 (Self-Attention):** Realizes that "Jason" is the **subject** performing the "coding." It "attaches" the identity of Jason to the action.


## 4\. Pooling (The Final Compression)

- Now you have a high-quality vector for every single token in your sentence. But a Vector DB usually wants one single vector for the entire sentence.  
- The model performs Pooling (usually "Mean Pooling"), where it calculates the average of all the token vectors in that sentence.

### Why the average? 

By averaging, you ensure that every word contributes to the final "flavor" of the vector. If "Python" is 90% of the meaning, its high values in the "Technical" dimensions will pull the average of the whole sentence toward the "Tech" area of the vector space.

### Alternative: The CLS Token (The "Summary" Specialist)

Some models (like the original BERT) don't use averaging. Instead, they insert a special "dummy" token at the very beginning of every sentence called the **[CLS] token** (short for Classification).

Because of the **Self-Attention** we discussed in Step 3, this [CLS] token "listens" to every other word in the sentence. By the time it reaches the final layer, the [CLS] vector has effectively sucked up the summary of the entire sentence.

- **The Pro:** It's faster because you just grab the first vector and ignore the rest.
- **The Con:** For very long sentences, Mean Pooling usually captures the "nuance" better than a single CLS token.



## 5\. Result

- **In the Database:** You have a table where one column is the text and the other is the **1,536-D Vector**. float\[ \]

**1. The "List of Vectors" Structure**

In your **Personal Knowledge Assistant**, a single PDF or note becomes a collection of entries.

- **Sentence 1:** `[0.12, -0.44, ...]` → Vector ID 1
- **Sentence 2:** `[0.55, 0.01, ...]` → Vector ID 2
- **Sentence 3:** `[0.89, -0.22, ...]` → Vector ID 3

### Database structure

| Column | Name | Analogy | Data Type | What it stores |
| :---- | :---- | :---- | :---- | :---- |
| **A** | **ID / Metadata** | The **ISBN Number** of a book. | string or int | Unique identifier (e.g., vec\_101). This might also include the original file name, page number, or creation date. |
| **B** | **Document / Chunk** | The **Text on the Page**. | string (Text) | A human-readable paragraph or sentence. **Note:** This is usually a "chunk" of text, not a single word. |
| **C** | **Embedding / Vector**   | The **GPS Coordinate** for that text. | float32\[1536\] (Single Vector) | The **1,536 numbers** that capture the exact contextual meaning. (Only the first few numbers are shown for clarity). |

### Sample data

| ID | Text Chunk (The "Knowledge") | Metadata (Source) | Embedding Vector (1,536-D) |
| :---- | :---- | :---- | :---- |
| doc_001 | "To split a string in Python, use the `.split()` method. It defaults to whitespace." | `{file: "py_notes.md", category: "coding"}` | `[0.122, -0.045, 0.882, ...]` |
| doc_002 | "Pandas DataFrames can be merged using the `pd.merge()` function, similar to SQL joins." | `{file: "data_sci.txt", category: "coding"}` | `[0.098, 0.312, -0.115, ...]` |
| doc_003 | "The capital of France is Paris, known for the Eiffel Tower and its rich history." | `{file: "travel.pdf", category: "general"}` | `[-0.551, 0.112, 0.043, ...]` |
| doc_004 | "Multiprocessing in Python allows you to run tasks in parallel using multiple CPU cores." | `{file: "py_notes.md", category: "ops"}` | `[0.115, -0.092, 0.774, ...]` |



### Sentence Level vs Chunk Level 

**1. The Sentence Level (One Sentence = One Row)**

- **How it looks:** If your PDF has 100 sentences, you have **100 rows** in your Vector DB.
- **The Benefit:** Extremely precise. If you ask a very specific question, the AI finds the *exact* sentence.
- **The Downside:** Sometimes a single sentence doesn't have enough context. (e.g., If a sentence says *"It is located in the folder,"* the AI won't know what "It" refers to because the previous sentence is in a different row).

**2. The "Chunk" Level (The Industry Standard)**

Most AI Engineers don't store single sentences. Instead, they store **"Chunks"** of about 3–5 sentences (or ~200–500 tokens).

- **How it looks:** One row might contain a full paragraph.
- **The Benefit:** Better context. The vector captures a "complete thought."
- **The Strategy:** We often use **"Overlapping Chunks."**
  - Row 1: Sentences 1, 2, 3.
  - Row 2: Sentences 2, 3, 4.
  - Row 3: Sentences 3, 4, 5.
- **Why?** This ensures that if a key piece of information is split between two sentences, it's always captured together in at least one row.



## Tech stack involved in STEPS

**1. The Data Ingestion Stack (Steps 1 & 2)**

This is where you handle the "shredding" and "translating" of your raw data.

- **Language:** Python 3.12+ (The industry standard for AI in 2026).
- **PDF Loader**: `pypdf` or `PyMuPDF`. These libraries extract raw strings from your documents.
- **The Orchestrator:** `LangChain` or `LlamaIndex`. This is the "glue" that manages the flow of data from the file to the database.
- **The Shredder (Splitter):** `RecursiveCharacterTextSplitter` (part of LangChain). It ensures your chunks have enough context.

**2. The Embedding & Transformer Stack (Step 3)**

This is the "Brain" that performs the QKV math and generates the 1,536-D vectors.

- **The Model API: Google Gemini API** (`text-embedding-004`).
- **Local Inference (Optional):** `onnxruntime`. If you want to run embeddings locally on your laptop without calling an API, this is the engine that executes the Transformer math.
- **Hardware Acceleration:** **CUDA** (for NVIDIA GPUs) or **Metal** (for Mac). This makes Step 3 run in milliseconds instead of seconds.

**3. The Database Stack (Step 4 & 5)**

This is where the "Contextual Coordinates" live at rest.

- **Vector Database:** ChromaDB. It's open-source, runs locally, and stores your `float32[1536]` vectors in a high-performance index.
- **Search Engine:** HNSW (Hierarchical Navigable Small Worlds). This isn't a separate tool, but an algorithm *inside* ChromaDB that allows it to find the "closest" vector without checking every single row.

**4. The Application Stack (The End Result)**

This is how you actually interact with your data.

- **The Brain (LLM):** Gemini 3 Flash. Once you find the right facts in the Vector DB, you send them here to be turned into a human response.
- **The API Framework:** FastAPI. Since you are working in `LoginFastapi`, this is what connects your Python logic to a web interface or mobile app.
- **Environment Management:** `uv`. As you've seen, `uv` is the best tool in 2026 for managing these complex AI dependencies.



[image1]: <data:image/png;base64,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>















