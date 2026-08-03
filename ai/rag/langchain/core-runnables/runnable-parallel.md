# RunnnableParallel

## RunnableParallel

- LangChain 幫你準備的「分流與並行處理處理器」  
- **能把原本單一的資料流拆分成多個分支，讓它們**同時（平行）執行   
- 並在最後將所有分支的結果自動打包成一個 **Python 字典（Dict）** 傳給下一個元件 

* Run two runnables (chain is a big runnable) at the same time

| Why use? save time (Running in parallel) from left to right (good structure) output dict, easy to work with other runnable |
| :---- |

![][image42]

---

## **\[特性\]** Convert from dict：隱式 `RunnableParallel`

{ "context": ..., "question": ... } 本來只是一個普通的字典（Dict）。普通的字典是不能使用 | 運算子的，如果你在原生 Python 裡寫 {} | prompt，程式一定會崩潰報錯 

![][image43]

| Convert to RunnableParalle automaticallyl ![][image44]  |
| :---- |

\- \- \- \- \- \-  
Trigger Condition

1\. 靠「右邊」觸發 

- 當字典放在 | 的左邊，且右邊是一個合法的 Runnable（如 Prompt, LLM, Parser）時  
  ![][image45]


2\. 靠「左邊」觸發 

- 當字典放在 `|` 的**右邊**，且左邊是一個合法的 `Runnable` 時，一樣能觸發！因為左邊的 Runnable 會主動去包裹右邊的字典。   
* lambda用了RunnableLambda \=\> 也是Runnable  
  ![][image46]

\- \- \- \- \- \-

### Entire flow

![][image47]

1\) pass str to both runnables (retriever, question)

2a) retriever use the passed str, do the simiilar search, returning the **list of documents**

2b) question passed same str in output

3\) use the passed dict, to generate the prompt

4\) returned the final prompt in `ChatPromptValue` 

| Format/Type Problem Vector Store Retriever 預設回傳的是 List\[Document\]  在 RAG 的管線中, Prompt Template 只能接受String 方式 1：最安全、推薦的標準寫法（手動格式化） ![][image48] \- \- \- \- \- \- 方式 2：LangChain 的隱式轉換 LangChain 的 ChatPromptTemplate 內部做了一層安全防護（Fallback）： 當資料流傳進 Prompt 模板時，如果 Prompt 發現 {context} 變數收到的不是字串，而是一個 List\[Document\]，它在強制填入文字之前，會自動在幕後幫你呼叫一種類似 str(doc) 的機制，強制把 Document 列表壓扁成字串。 雖然直接放 `retriever` 可能會動，但它隱式轉換出來的字串通常長得很醜（可能會包含 `Document(page_content='...', metadata={'source': ...})` 這些雜訊）。 這會導致兩個壞處： 浪費 Token： 把沒必要的 metadata（如欄位名稱、資料庫 ID）也一起送給 LLM。 干擾模型回答： LLM 看到一堆 JSON 結構或程式碼雜訊，可能會影響它理解文本的準確度。  |
| :---- |

[image42]: ../images/image42.png
[image43]: ../images/image43.png
[image44]: ../images/image44.png
[image45]: ../images/image45.png
[image46]: ../images/image46.png
[image47]: ../images/image47.png
[image48]: ../images/image48.png
