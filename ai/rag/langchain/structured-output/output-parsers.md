# Structure Output

# OutputParser

![][image73]

- 繼承了 `Runnable` , all of these has **invoke()**, **stream()** etc.  
- 它們可以無縫地放在 LCEL 鏈的最後端   
  ![][image74]

---

## A) StrOutputParser

- 不做任何複雜結構轉化，單純把 `AIMessage` 物件裡面的 **`content`（純文字字串）** 抽離出來。 

| 一般情況 ![][image75] |
| :---- |

![][image76]

\- \- \- \- \- \-

## B）PydanticOutputParser

- 將大模型的 JSON 字串，強行解析並驗證為 Python 的 Pydantic 物件  
- 內建了 `get_format_instructions()` 方法，能自動生成一段非常嚴謹的 JSON 格式語法指令，你可以直接注入到 Prompt 中，告訴大模型「必須按這個 JSON Schema 格式回答」 

## ![][image77]

## C) JsonOutputParser 

- 與 `PydanticOutputParser` 類似，但它不強制綁定特定的 Pydantic 類別，而是直接回傳一個 Python **`dict`**   
- 支援**串流Streaming。**能在線上即時解析出已經完整的 JSON 片段，這在構建有前端 UI 的即時儀表板時非常強大。 

[image73]: ../images/image73.png
[image74]: ../images/image74.png
[image75]: ../images/image75.png
[image76]: ../images/image76.png
[image77]: ../images/image77.png
