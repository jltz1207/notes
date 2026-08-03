# \_\_init\_\_ (Method)

## \_\_init\_\_ (Method)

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

# \_\_call\_\_

## \_\_call\_\_

- if a class implements the **\_\_call\_\_** method, instances of that class behave like functions. You can "call" them using parentheses ().

```python
class Gfg:
    def __init__(self):
        print("Instance Created")

    # Defining __call__ method
    def __call__(self):
        print("Instance is called via special method")

# Instance created
e = Gfg()

# __call__ method will be called
e()
```

| Called Timing \[calling \_\_init\_\_\] e \= gfg()  \[calling \_\_call\_\_\] e() |
| :---- |
