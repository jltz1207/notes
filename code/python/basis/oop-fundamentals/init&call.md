# \_\_init\_\_ (Method)

## Definition

- \_\_init\_\_ is a special method in python classes  
- used to initialize object attributes  
- automatically called when creating a new instance of a class

## Example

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

- the self will be passed automatically

## \_\_call\_\_

- if a class implements the **\_\_call\_\_** method, instances of that class behave like functions. You can "call" them using parentheses ().

```python
class Multiplier:
    def __init__(self, factor):
        self.factor = factor

    def __call__(self, x):
        return x * self.factor

double = Multiplier(2)
print(double(5))   # 10  → 等同於 double.__call__(5)

<<<<<<< HEAD
```
=======
# __call__ method will be called
e()
```

>>>>>>> origin/main
