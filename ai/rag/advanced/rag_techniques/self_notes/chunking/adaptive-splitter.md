# adaptive splitter \[Good Practice\]

## Problems (One splitter can’t do it)

The standard tool, `RecursiveCharacterTextSplitter`, tries separators in order: paragraph → line → space → character. It quietly encodes English assumptions. Watch what happens elsewhere:

* **Chinese** has no spaces between words. 我今天去北京大学图书馆 — the space separator never fires, so the splitter falls through to raw character cutting and slices through the middle of 北京大学. Sentence boundaries are 。not `.`, so an English sentence rule finds nothing. And character count badly under-estimates tokens for CJK, so your "1000-character" chunk may silently be 2000 tokens.  
* **Markdown** carries meaning in its structure. Cut by character count and you separate a heading from its section — now you have a chunk saying "the parameters are X, Y, Z" with no record of what it's describing. You've also probably cut a code fence in half.  
* **Python** has its unit of meaning at the function, not the paragraph. Split a function down the middle and the body loses its signature. Someone searching "how do I authenticate" can't match it, because the word `authenticate` lives in the other chunk.

---

## Solution

an adaptive splitter is essentially a **router**: inspect the content, pick the strategy that respects that content's actual boundaries. 

![][image100]

| Recursive The routing is also recursive, which is the part people miss. A Markdown file with Chinese prose and Python code blocks doesn't get one label — the Markdown strategy splits it structurally first, then each leaf section is re-detected and handed to the Chinese or Python strategy. Format wins at the document level, language wins at the segment level.  |
| :---- |

---

## Keys Takeaway

1\. **Diminishing returns.**   
Retrieving 30 mediocre chunks and reranking them often performs comparably to retrieving 5 perfectly-cut ones, at far less engineering cost. Clever chunking helps most when your retrieval budget is tight or your documents are genuinely hostile to naive splitting — which Chinese and code both are, so your case is a reasonable one. 

\- \- \- \- \- \- \- \- \-  
**2\. Semantic chunking is oversold.**   
Using embeddings to detect topic shifts sounds smarter than structural splitting, but published comparisons have generally found the gains modest relative to the cost. That's why the spec treats it as an optional layer *on top of* structural splitting rather than a replacement. Build the syntactic strategies first, measure, then decide whether semantic mode earns its keep.   
\- \- \- \- \- \- \- \- \-  
**3\. When Comparing with chatgpt**

Partly, but the comparison sits at the wrong layer.

When you paste text into ChatGPT or Claude, nothing is being chunked — it goes straight into the context window. Chunking only appears when a product does *retrieval*: you upload files, they get indexed into a vector store, and pieces get pulled back per query.

At that layer, yes, ChatGPT's file search chunks documents. But it does so generically — roughly fixed token windows with a fixed overlap, one strategy for everything. That's a deliberate choice, not laziness. A general-purpose product receives resumes, legal PDFs, CSVs, novels, and code from millions of users with no idea which is which. It optimizes for *never catastrophically bad*, not *optimal for you*.

Adaptivity is what you build when you know your corpus. If you're indexing Chinese regulatory filings, or a monorepo, or technical documentation, you have information the generic product doesn't and can spend it on precision. This isn't exotic — code-focused tools like Cursor and Copilot use AST-aware chunking precisely because they know their inputs are always code. You're doing the same thing across more content types.

[image100]: ../images/image100.png
