# RunnablePassthrough

## RunnablePassthrough

- `RunnablePassthrough` 的字面意思是「讓資料直接通過」  
- 它最神奇的地方在於，它有兩種完全不同的經典操作模式

## A) 純粹的資料複製

- 把input傳給output  
- 原封不動的

![][image49]

\- \- \- \- \- \-

## B) 動態附加欄位

- 例如 {"question": "什麼是 AI？"}，你希望保留原本的鍵值，並在旁邊追加新的鍵值，而不是把舊的蓋掉。這時就要用 .assign()  
- 想merge dictionary

![][image50]

# working with both

![][image51]

- pass之外，額外追加 new state

[image49]: ../images/image49.png
[image50]: ../images/image50.png
[image51]: ../images/image51.png
