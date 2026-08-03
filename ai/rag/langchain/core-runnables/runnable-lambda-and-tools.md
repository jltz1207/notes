# RunnableLambda

## RunnableLambda

- 把一個 Python Function / Lambda Function 包裝成符合 LangChain 規範的 `Runnable` 物件   
- 可以輕鬆打包進 LCEL pipe 當中

| 爲什麽需要 RunnableLambda 一般Function 不能裝進 LCEL pipe 不是 runnable, 不能invoke, stream 等操作 |
| :---- |

---

## \[特性\] 隱式觸發

把 Python Function / Lambda Function 裝進LCEL時，LangChain 會在背後自動幫你加上 `RunnableLambda`  

![][image52]  
---

## 不同例子

### A) Function

**1）Dictionary 裏面**  
![][image53]

**2）單獨在外面**  
![][image54]

\- \- \- \- \- \- \-

### B) lambda

**1） Dictionary 裏面**  
**![][image55]**

**2）單獨在外面**  
![][image56]  
   
---

## 困難例子

![][image57]

# bind\_tools()

## Complete Code

![][image58]  
![][image59]  
![][image60]

---

## Working in LCEL

![][image61]

[image52]: ../images/image52.png
[image53]: ../images/image53.png
[image54]: ../images/image54.png
[image55]: ../images/image55.png
[image56]: ../images/image56.png
[image57]: ../images/image57.png
[image58]: ../images/image58.png
[image59]: ../images/image59.png
[image60]: ../images/image60.png
[image61]: ../images/image61.png
