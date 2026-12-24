---
title: __init__ 與 __call__
aliases: [__init__, __call__, instance method]
tags: [python, oop]
created: 2026-08-03
related: ["[[02-inherit]]"]
---

# `__init__`（Method）

## 定義

- `__init__` 是 Python class 的特殊 method
- 用來初始化 object 的 attribute
- 建立 class 的新 instance 時自動呼叫

---
## 例子

```python
class Dog:
  def __init__(self, name, age):
    self.name = name
    self.age = age

# Creating an instance of the Dog class
my_dog = Dog('Buddy', 3)
```

---
## Instance method

```python
class ChromaService:
    def __init__(self):
        load_dotenv()
        self.client = chromadb.PersistentClient(path="./chroma_db")

        self.connection = self.client.get_or_create_collection(
            name = "aws_knowledge_base",
            embedding_function = self.get_embedding_function()
        )

    def get_embedding_function(self):
        gemini_key = os.getenv("GEMINI_KEY")
        gemini_model = os.getenv("GEMINI_MODEL")
        if gemini_key and gemini_model:
            gemini_ef = GoogleGeminiEmbeddingFunction(
                api_key = gemini_key,
                model_name = gemini_model
            )
            return gemini_ef
        return None
```

- self 會自動傳入

---
## `__call__`

- 如果 class 實作了 **`__call__`** method，它的 instance 就能像 function 一樣使用，可以用括號 () 來「呼叫」。

```python
class Multiplier:
    def __init__(self, factor):
        self.factor = factor

    def __call__(self, x):
        return x * self.factor

double = Multiplier(2)
print(double(5))   # 10  → 等同於 double.__call__(5)

```
