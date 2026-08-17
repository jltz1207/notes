# chromadb vs. langchain-chroma

## Which Should I Use?

If your project revolves around LangChain's ecosystem, use `langchain_chroma`. If you are building your own LLM orchestration logic or want total control over the database, stick to native `chromadb`.

---

## Should I Use Both?

For 90% of use cases (especially local development), you just pass the database settings directly into LangChain, and it manages the connection perfectly.
![][image61]

### The Under-10% Use Case (chromadb for the Connection Separately)

- Use native `chromadb` to create a client first.
- Then pass that client into LangChain.
- This gives you advanced connection management that LangChain's wrapper doesn't expose.

---

## Difference

- ChromaDB is the actual database, while `langchain.chroma` (now officially `langchain_chroma`) is just a bridge or "wrapper" that allows LangChain to talk to that database.

![][image62]

### chromadb

- Database structure (**Tenant → Database → Collection**).

![][image63]

### langchain-chroma (The LangChain Wrapper)

![][image64]
![][image65]

---

## When to Use Each

### Use chromadb

![][image66]

### Use langchain_chroma

![][image67]

[image61]: images/image61.png
[image62]: images/image62.png
[image63]: images/image63.png
[image64]: images/image64.png
[image65]: images/image65.png
[image66]: images/image66.png
[image67]: images/image67.png
