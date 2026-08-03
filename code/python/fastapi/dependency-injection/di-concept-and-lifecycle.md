## ---

## When To Use DI

![][image14]

## ---

## Dependency Injection (DI)

In C\#, you are used to the Constructor Injection pattern and the IServiceCollection (e.g., services.AddScoped\<IMyService, MyService\>()).

FastAPI takes a different, more functional approach. Instead of a central container that "pushes" dependencies into classes, FastAPI uses a Depends() system that "pulls" dependencies directly into your API route functions.

In FastAPI, there is no central container that holds object instances globally. Instead, the "Storage" of dependencies happens in two distinct phases: Startup Discovery and Per-Request Execution.

![][image15]

(DAG)  
![][image16]

---

| Concept | ASP.NET Core | FastAPI |
| :---- | :---- | :---- |
| **Storage Strategy** | Central IoC Container | Per-Route Graph \+ Request Cache |
| **Lifetime: Scoped** | AddScoped\<T\> | Depends(get\_t, use\_cache=True) |
| **Lifetime: Transient** | AddTransient\<T\> | Depends(get\_t, use\_cache=False) |
| **Lifetime: Singleton** | AddSingleton\<T\> | app.state or Global module variables |

---

[image14]: ../images/image14.png
[image15]: ../images/image15.png
[image16]: ../images/image16.png
