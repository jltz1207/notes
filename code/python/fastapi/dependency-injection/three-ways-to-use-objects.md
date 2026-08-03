# Dependency Injection (DI)

## Three Ways to Use Objects from Other Files

### Method A: Simple Import

- use a standard Python **`import`**. You don't need `Depends` for this.

![][image12]

### Method B: Dependency Injection

- use **`Depends`** when the object needs to "do something" or "setup something" before the route starts.  
- **Use for:** Database sessions, Auth checks, fetching a "Current User" from a database.  
- **C\# Equivalent:** Constructor Injection in a Controller.

### Method C: Global Singletons

- **Use for:** Shared clients like an OpenAI client or a Redis cache that doesn't change per request

![][image13]

### Method D: Static class

[image12]: ../images/image12.png
[image13]: ../images/image13.png
