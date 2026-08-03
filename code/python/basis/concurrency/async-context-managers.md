# async (syntax)

# async with

## with (Synchronous Context Manager )

**![][image81]**

- open and close automatically

When Python enters the block, it calls `__enter__()`. When it leaves the block (or crashes), it calls `__exit__()`. However, both of these operations are blocking. If `__enter__()` takes 2 seconds to open a network socket, your entire server thread freezes. 

---

## async with (Asynchronous Context Manager)

![][image82]

The `async with` syntax replaces those synchronous hooks with two asynchronous magic methods: **`__aenter__()`** and **`__aexit__()`**. Because these methods are asynchronous, they can use the `await` keyword internally. 

|  using async with, the class must have; ![][image83] build your own asynchronous context manager from scratch  ![][image84]  |
| :---- |

---

![][image85]

- if using “return” in this block, the return line will end the lifecycle of checkpointer.  
- the graph will become a zombie (without checkpointer)

# @asynccontextmanager

# @asynccontextmanager 

- **Convertion**

**From: Asynchronous Generator**  (`yield`)   
**To: Asynchronous Context Manager** (an object that implements `__aenter__` and `__aexit__`) 

- wraps your generator inside an internal utility class called `_AsyncGeneratorContextManager` 

**Main Purpose**  
![][image86]  
---

## Logic

| 進入階段 (`__aenter__`)： when running `async with template()` , Decorator intercepts, and 啟動Generator execute codes in the blocks，until `yield` 那一行 交出控制權 (`yield`)： Generator 會在 `yield` 這一行立刻凍結它的狀態機 `yield` 右邊的物件會被 `__aenter__` 捕獲，並直接賦值給 `as` 後面的變數。 沙盒執行中： 此時，run `async with` code block此時 Generator 在記憶體中處於暫停（凍結）狀態，它完整地保留了當下的區域變數、資料庫連線或 Socket 控制權。 結束階段 (`__aexit__`)： finished running  `async with` code block（或者中間突然崩潰噴出 Error） 控制權會一秒跳回 Generator。它會從剛才 `yield` 凍結的地方解凍（喚醒），並繼續執行 `yield` 以下的所有清理程式碼。  |
| :---- |

![][image87]

---

## Demo Code 

### Pattern A \- 純粹清理模式 (`try...finally`) 

- 當你**不想隱瞞或處理錯誤**，但**鐵定要保證**資源（如資料庫 socket）不論如何都必須關閉時使用

![][image88]

### Pattern B \- 事務攔截模式 (`try...except...finally`) 

- 如果你的上下文管理器需要主動**監聽錯誤**，並在崩潰時執行資料庫**回滾 (Rollback)** 事務時使用

![][image89]

# complicated flow demo

![][image90]  
---

![][image91]

[image81]: ../images/image81.png
[image82]: ../images/image82.png
[image83]: ../images/image83.png
[image84]: ../images/image84.png
[image85]: ../images/image85.png
[image86]: ../images/image86.png
[image87]: ../images/image87.png
[image88]: ../images/image88.png
[image89]: ../images/image89.png
[image90]: ../images/image90.png
[image91]: ../images/image91.png
