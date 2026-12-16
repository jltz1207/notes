## ---

## When To Use DI

You should use `Depends` instead of a simple import in these three scenarios:

1. **Request Lifecycle:** If the object needs to be **created at the start** of a request and **closed at the end** (like a Database connection).
2. **Logic Execution:** If you need to run code before the route (like checking if a JWT token is valid).
3. **Testing/Mocking:** If you want to easily swap a "Real Email Service" for a "Mock Email Service" during unit testing (FastAPI allows you to override dependencies easily).

## ---

## Dependency Injection (DI)

In C\#, you are used to the Constructor Injection pattern and the IServiceCollection (e.g., services.AddScoped\<IMyService, MyService\>()).

FastAPI takes a different, more functional approach. Instead of a central container that "pushes" dependencies into classes, FastAPI uses a Depends() system that "pulls" dependencies directly into your API route functions.

In FastAPI, there is no central container that holds object instances globally. Instead, the "Storage" of dependencies happens in two distinct phases: Startup Discovery and Per-Request Execution.

**1. Startup: The "Blueprint" Phase**

When your app starts up, FastAPI doesn't just wait for requests. It uses Python's `inspect` library to look at every route.

- **Discovery:** It scans the `Depends()` markers in your function signatures.
- **Graph Building:** It builds a **Directed Acyclic Graph** (DAG). If Route A depends on Service B, and Service B depends on DB Connection C, FastAPI maps this hierarchy once and stores it in the memory of the `APIRoute` object.
- **Validation:** It pre-compiles the validation logic. If your dependency expects an `int`, FastAPI "bakes" that requirement into the route's execution plan.

**2. Runtime: The "Per-Request Cache"**

This is the most important part for a backend engineer. By default, FastAPI uses a **Request-Scoped Cache**.

- **How it works:** When a request hits `/ask-ai`, FastAPI looks at its "Blueprint." If three different sub-dependencies all require `get_settings()`, FastAPI calls `get_settings()` **exactly once**.
- **Storage Location:** It stores the resulting object in a temporary internal dictionary that exists **only for the duration of that specific HTTP request**.
- **Cleanup:** Once the response is sent, the dictionary is cleared, and any dependencies using `yield` (like a DB session) are closed.

  **C# Comparison:** This is exactly like a **Scoped Service** in ASP.NET Core. The "cache" ensures that `get_settings()` behaves like a singleton *within a single request* but stays isolated from other users.

(DAG)  
![DAG 範例：a 指向 b、c、d、e；b 指向 d；c 指向 d、e；d 指向 e，沒有循環](../images/image16.png)

---

| Concept | ASP.NET Core | FastAPI |
| :---- | :---- | :---- |
| **Storage Strategy** | Central IoC Container | Per-Route Graph \+ Request Cache |
| **Lifetime: Scoped** | AddScoped\<T\> | Depends(get\_t, use\_cache=True) |
| **Lifetime: Transient** | AddTransient\<T\> | Depends(get\_t, use\_cache=False) |
| **Lifetime: Singleton** | AddSingleton\<T\> | app.state or Global module variables |

---
