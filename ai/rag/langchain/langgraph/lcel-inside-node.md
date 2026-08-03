# LangGraph \+ LangChain

# LCEL inside Node

### LCEL在Node內執行

在Node的funtion內部，我們將 State 中的某個variable（例如用戶輸入）傳給 LangChain 的 LCEL 鏈。

Decoupling： 觀察上面的程式碼可以發現，LCEL Chain（prompt | llm）並不知道自己被放在一個圖裡面。這種設計模式讓你的 Chain 可以單獨進行單元測試（Unit Test），非常易於維護。  
![][image80]

[image80]: ../images/image80.png
