# BaseRetriever

自定義retriever允許你根據需求實現自定義的檢索邏輯，通常需要繼承BaseRetriever類並實現必要的方法

![][image27]

- (`_get_relevant_documents`), it acts as an internal method. When you call `.invoke("your query")` on the retriever from your pipeline, LangChain handles background tracking (using the `run_manager`) and automatically calls this function under the hood. 

# CallbackManagerForRetrieverRun

## `CallbackManagerForRetrieverRun` 

- it is LangChain's internal hook for **observability, logging, tracing, and telemetry**   
- view it in LangSmith  
- Log the information

![][image28]

---

## Visualization in LCEL

![][image29]

[image27]: ../images/image27.png
[image28]: ../images/image28.png
[image29]: ../images/image29.png
