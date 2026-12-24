---
title: yield 與 generator
aliases: [yield, generator]
tags: [python, syntax, generator]
created: 2026-08-03
related: ["[[with-statement]]"]
---

# yield

`yield` 是用在 function 裡的 keyword：把一個值回傳給呼叫端，並暫停 function 的執行，同時保存它的整個 state。

---
## 特點

1) 把一般 function 變成 generator function

   ```python
   def gen_values():
       yield 1  # Not immediately run
       yield 2
       yield 3

   gen_values()
   ```

   ```text
   <generator object gen_values at 0x790bb5e90ca0>
   ```

- Generator 知道怎麼產生值，但有人要求時才真的產生

2) 一次給一個值，並且「繼續活著」，等一下再給下一個

	```python
	def gen_values():
	  yield 1
	  yield 2
	  yield 3

	gen_values_obj = gen_values()
	print(next(gen_values_obj))
	print(next(gen_values_obj))
	print(next(gen_values_obj))
	print(next(gen_values_obj))
	```

	```text
	1
	2
	3
	---------------------------------------------------------------------------
	StopIteration                            Traceback (most recent call last)
	/tmp/ipython-input-1162248621.py in <cell line: 0>()
	      8 print(next(gen_values_obj))
	      9 print(next(gen_values_obj))
	---> 10 print(next(gen_values_obj))

	StopIteration:
	```

---
## 比較（return vs yield）

| 項目 | `return` | `yield` |
| :---- | :---- | :---- |
| **State** | function 立刻**結束** | function **暫停**，記得停在哪裡 |
| **資料** | 一次回傳**整個 list** | 一次回傳**一個項目** |
| **記憶體** | 大的 list 會用**很多 RAM** | **幾乎不用 RAM**（很有效率） |

---
## 其他用法

- 搭配 for loop

  ```python
  def gen_values():
    yield 1
    yield 2
    yield 3

  gen_values_obj = gen_values()
  for value in gen_values_obj:  # Calls next() automatically, exits loop automatically
    print(value)
  ```

- 節省 RAM

  ```python
  def get_primes_list(start, end):  # takes ram
    primes = []
    for num in range(start, end + 1):
      if num < 2:
        continue
      is_prime = True
      for i in range(2, num):
        if num % i == 0:
          is_prime = False
          break
      if is_prime:
        primes.append(num)
    return primes

  get_primes_list(50, 100)
  # [53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
  ```

  ```python
  def gen_primes(start, end):
    for num in range(start, end + 1):
      if num < 2:
        continue
      is_prime = True
      for i in range(2, num):
        if num % i == 0:
          is_prime = False
          break
      if is_prime:
        yield num

  gen_primes_obj = gen_primes(50, 100)
  print(next(gen_primes_obj))
  # <generator object gen_primes at 0x7bc479823c40>
  # 53
  ```

---
## 什麼時候用

**大檔案**：讀 10GB 的文字檔時，不要 `return` 所有行（RAM 會爆掉），改用 `yield` 一行一行給。

**無限序列**：可以寫 `while True: yield i`，永遠跑下去也不會 crash。

**資源管理**：像上面 database 的例子，需要「之前先做某件事」、「之後再做某件事」。

```python
def fetch_lines(filename):
    with open(filename, 'r') as file:
        for line in file:
            yield line

zen = fetch_lines('zenofpython.txt')
print(next(zen))
print(next(zen))
print(next(zen))
print(next(zen))
print(next(zen))
```

- zen 是一個 generator（如上面賦值之後）

  ```text
  <generator object fetch_lines at 0x0000027551D1CF90>
  ```

---
### 重要的例子（return vs yield）

- SQLAlchemy：取得 db session

```python
def get_db():
    db = SessionLocal()
    try:
        return db      # <--- The function DIES here
    finally:
        db.close()     # <--- This runs IMMEDIATELY before the route even
```

#### return

- 立刻結束
- HTTP request 拿不到可用的連線

```python
db_session = get_db()

# ❌ CRASHES HERE!
# sqlalchemy.exc.InvalidRequestError: This Session's transaction has been rolled back due to a previous exception during flush, or the connection is closed.
db_session.execute(select(User))
```

#### yield

- Function 打開 session，用 `yield` 交給你的 code，然後**停在記憶體裡**，還沒執行 `finally` block。
- Endpoint 回傳 HTTP response 之後，FastAPI 結束這個 request。這時 generator 被喚醒，進入 `finally:` block，安全地執行 `db.close()`，**function 到這時才真正結束**。

---
### 例子 2（串流大量資料）

```python
def process_huge_file(file_path):
    with open(file_path, "r") as f:
        for line in f:
            # Logic: Clean the data, format it, etc.
            clean_line = line.strip().upper()

            yield clean_line  # "Pushes" one line out and pauses
```

使用方式：

```python
# This loop will NEVER crash your RAM,
# even if the file is 100GB.
for row in process_huge_file("massive_data.csv"):
    if "ERROR" in row:
        print(f"Found an issue: {row}")
```

- Server 不會把之前的行留在 RAM。Loop 每次到新的一行，前一行就被丟棄，釋放記憶體給下一行。

---
### 例子 3（無限序列）

```python
def infinite_counter():
    n = 1
    while True:
        yield n
        n += 1

counter = infinite_counter()

print(next(counter)) # 1
print(next(counter)) # 2
# ... you can keep doing this forever.
```

- yield 是暫停 function，不是結束它，所以可以寫出永遠不會結束的 function
