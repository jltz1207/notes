# Decorators (The @ Syntax)

## Decorators @

- a decorator is a function that "wraps" another function to change its behavior without modifying its code

![][image63]

# @abstractmethod

# abstract interface

- use python abc module (python standard library)

- @abstractmethod is a decorator method  
* marks a method as one that subclasses must override

- In python, it doesn’t have a separate **interface** keyword like C\#

| class VectorStore(ABC):     """Common interface for all vector database backends."""     @abstractmethod     def upsert(self, vectors: list\[VectorRecord\]) \-\> None:         """Insert or update vectors in the store."""         ...     @abstractmethod     def query(         self,         embedding: list\[float\],         top\_k: int \= 5,         filters: Optional\[dict\] \= None,     ) \-\> list\[QueryResult\]:         """Return the top\_k most similar vectors, optionally filtered by metadata."""         ... |
| :---- |

![][image64]

---

## use pass to do nothing

![][image65]

| Why use pass? Python does not allow empty code blocks after statements like if, for, while, def, or class. Leaving these blocks blank throws an IndentationError. Placing pass inside them keeps the code syntactically valid.  |
| :---- |

# @classmethod

## @classmethod 

- define a method that is bound to the **class itself**, rather than to individual **instances** (objects) of that class 

- calling with the class  
  ![][image66]  
    
  


---

Usecase 1） Creating Alternative Constructors 

- create a new object instead of using method of old object

![][image67]

Usecase 2\) Accessing or Modifying Class-Level State

- like what static class do

![][image68]

# @staticmethod

@staticmethod

- a utility function that performs a task related to the class   
- similar to what @classmethod did, but not passing anything (self or cls)

| Replace `@staticmethod` with `@classmethod` but simply ignore or don't use the `cls` argument inside the method, your code will run completely fine without throwing any errors.  |
| :---- |

![][image69]

# @property

@property

- turn a class method into a **read-only attribute**  
- call a method *without using ( )*

*![][image70]*

---

@property.setter 

- When you use `@property`, that attribute becomes read-only by default (`chunk.token_count = 10` would crash)   
    
- *let* users to be able to modify it, you couple it with a matching `.setter` decorator 

![][image71]

# @lru\_cache & singleton

## @lru\_cache 

- The default size is 128  
- Python’s built-in `functools` module   
- `LRU` stands for **Least Recently Used**.   
- built-in **caching mechanism** that tracks the inputs and outputs of a function   
    
- \[CACHE\] If you call a function with the **exact same arguments** more than once, `@lru_cache` skips executing the function code entirely and instantly returns the result from memory 

- Once the cache fills up to its maximum size, it automatically discards the data that hasn't been requested in the longest time (the "least recently used" data).   
* suppose singleton’s argument won’t change

---

## Example (maxsize=20)

![][image72]

---

## Example (maxsize=1)

- singleton when using the same argument (cached one only)

![][image73]

### 

| Race Condition Problem ![][image74]  ![][image75] Two Main Scenario 1\. The State IS Supposed to Be Updated  The Goal:  Multiple threads legitimately need to change a shared value (like updating a bank balance or a counter).  Solution: Block when thread A is accessing read-write lock (database server) queue \- \- \- \- \- \- \- \-  2\. The State is NOT Supposed to Be Updated  The Goal:  The cache is just serving read-only data (like a configuration file or a theme setting). Threads need to look at it, but they shouldn't be changing the global copy.  Solution: return immutable object instead (so user can mutate the cached object) deep copy of the returned object, before mutation  |
| :---- |

## 

## ---

## For Higher Performance

In caching, the ultimate goal is a high **Hit Rate** (the percentage of times the system finds what it needs in the cache instead of recalculating or querying the database). 

### ![][image76]

![][image77]

| Example for a function with no parameters, `maxsize=1` and `maxsize=128` behave exactly the same in terms of your application's output and speed. Because there are no arguments, the cache only ever has one unique key to store: an empty tuple `()`. |
| :---- |

### 

### 

[image63]: ../images/image63.png
[image64]: ../images/image64.png
[image65]: ../images/image65.png
[image66]: ../images/image66.png
[image67]: ../images/image67.png
[image68]: ../images/image68.png
[image69]: ../images/image69.png
[image70]: ../images/image70.png
[image71]: ../images/image71.png
[image72]: ../images/image72.png
[image73]: ../images/image73.png
[image74]: ../images/image74.png
[image75]: ../images/image75.png
[image76]: ../images/image76.png
[image77]: ../images/image77.png
