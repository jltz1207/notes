# factory pattern vs singleton pattern

Both the **Factory Pattern** and the **Singleton Pattern** are creational design patterns—meaning they both deal with how objects are created—but they solve completely different problems and have opposite goals. 

\- \- \- \- \- \- \-

## Factory vs Singleton

| Feature | Factory Pattern | Singleton Pattern |
| :---- | :---- | :---- |
| **Primary Purpose** | To create and return objects without exposing instantiation logic to the client. | To guarantee that a class has only one instance and provide a global point of access to it. |
| **Number of Instances** | **Multiple.** Usually creates a brand-new instance every time it is called. | **Strictly One.** Reuses the exact same instance every time it is called. |
| **Flexibility / Polymorphism** | High. Can return different subclass types depending on inputs/config. | Low. Returns the exact same concrete instance every time. |
| **State Management** | Objects created are typically independent and hold their own local state. | Holds shared/global state across the entire application. |
| **Testing Impact** | Very test-friendly. Easy to mock out created classes or swap factories. | Difficult to unit test. Introduces hidden global state and tight coupling. |

## Main Difference

- Factory: can have multiple instances, each returns different subclass types (can change)  
- Singleton: only can have one instance

---

## Code

### Factory

- many/different instances

```python
class LoggerFactory:
    @staticmethod
    def get_logger(target: str):
        if target == "file":
            return FileLogger()    # New FileLogger instance
        elif target == "console":
            return ConsoleLogger() # New ConsoleLogger instance

# Usage: Returns two different, distinct objects
log1 = LoggerFactory.get_logger("file")
log2 = LoggerFactory.get_logger("console")
print(log1 is log2)  # False (Different instances)
```
\- \- \- \- \- \- \- \-

### Singleton Pattern

```python
class DatabaseConnection:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            # Initialize heavy connection pool here...
        return cls._instance

# Usage: Always gets the exact same instance
db1 = DatabaseConnection()
db2 = DatabaseConnection()
print(db1 is db2)  # True (Identical instance in memory)
```
