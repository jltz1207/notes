# Nodes Layer

![][image107]

- base.py can be omitted

![][image108]  
---

## rewriter.py 

- used condense\_pipeline.invoke  
- return state with “standalone\_question”

![][image109]

## ---

generator.py

- reused create\_citation\_chain  
- return results from create\_citation\_chain  
- query, use standalone question first, if no, then question

![][image110]

## ---

## retrieval.py

- don't even need to call `retrieval_chain.py` inside the node because a LangGraph node *is* a structural step 


\_

## ---

## grader.py

- document-relevance checking (for Corrective RAG)   
- validation (for Self-RAG).   
- use standard structured formatting targets via Pydantic to make grading bulletproof. 

![][image111]

---

## fallback.py

- serves as a safety mitigation gate.   
- self-healing loops hit structural iteration depth thresholds  
- this node fires a clean response back rather than continuing to burn operational API costs or crashing.

![][image112]

[image107]: ../images/image107.png
[image108]: ../images/image108.png
[image109]: ../images/image109.png
[image110]: ../images/image110.png
[image111]: ../images/image111.png
[image112]: ../images/image112.png
