# Parameter

# Parameter

## \*search\_type

### A) similarity

- Direct Match, most common and fastest  
- looks for the chunks that are mathematically "closest" to the user's question. 

**The Result:** You get the most relevant information, but it can be **redundant**. If three different paragraphs say "DevOps gets a 15% bonus," this search type might give you all three, leaving no room for other important details. 

![][image19]

—-

### B) mmr

- finds chunks that are similar to the question but *different* from each other   
- MMR ensures the results are diverse

![][image20]

—-

### C) similarity\_score\_threshold

- If the user asks something irrelevant, this retriever will return an empty list rather than a bad guess.

![][image21]

---

## Deep explanation of search\_kwargs for each search\_type

### k vs fetch\_k

k

- under **search\_type="similarity"**   
- Specifies the exact number of final Document objects the retriever will return

fetch\_k

- under **search\_type="mmr"**  
- init initial pool of documents fetched before filtering or optimization algorithms are applied  
- requirement: *fetch\_k must always be significantly larger than k*


—-

### score\_threshold

- under **search\_type="similarity\_score\_threshold"**  
- **Filtering Noise:** Instead of blindly returning the top k documents even if they are completely irrelevant to the prompt, the retriever computes the similarity score   
  (often a normalized value between 0 and 1). 


—-

### filter (pre-filtering)

- Simple Key-Value  
  ![][image22]

- Advanced Logical Operators  
  ![][image23]


| Pro-Tip: Using Chroma's Native Object Builder If nesting dictionaries becomes hard to track as your application grows, you can use Chroma's built-in `K` object syntax to compile valid JSON blocks automatically without managing the nested structure yourself: ![][image24] |
| :---- |

| ![][image25] |
| :---- |

---

## 

## Adding Metadata Filters to Any Type 

- add a filter to any of the search types above to restrict the search to a specific document or department.

![][image26]

[image19]: ../images/image19.png
[image20]: ../images/image20.png
[image21]: ../images/image21.png
[image22]: ../images/image22.png
[image23]: ../images/image23.png
[image24]: ../images/image24.png
[image25]: ../images/image25.png
[image26]: ../images/image26.png
