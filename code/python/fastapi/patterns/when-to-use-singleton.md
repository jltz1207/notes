# when to use singleton

**Use a singleton when:**

* The thing you're wrapping is an expensive, external resource — a database connection pool, an HTTP client session, a Chroma client, a Redis connection.  
* It costs real time or memory to set up, so creating a fresh one per request would exhaust connection limits or waste cycles reconnecting.  
* It's documented as safe to share concurrently (thread-safe), which is the precondition that makes sharing it safe rather than a source of race conditions.

**Avoid a singleton when:**

* The class holds business logic rather than a scarce resource — like `CollectionManager`, which is just naming/lookup/deletion logic on top of the shared client, not a connection itself.  
* It makes testing harder, since you can't swap in a mock without fighting global state that persists across test runs (the fact that `client.py` needed a `reset_client_cache()` function just to work around this is itself a sign the singleton is adding friction).  
* It hides a dependency that should be explicit. A constructor parameter like `CollectionManager(client=...)` tells you what it needs just from the signature; a hidden global lookup doesn't.  
* You might plausibly want more than one differently-configured instance at once — multiple backends for different environments, per-test overrides, multi-region setups. A singleton forecloses that early, and unwinding it later is a bigger refactor than injecting the dependency would've been from the start.
