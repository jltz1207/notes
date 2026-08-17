# langchain-chroma

## Working with chromadb

It is very common in professional environments. Using them together is essentially the **"Separation of Concerns"** pattern.

In a production-ready **FastAPI** application, you rarely want LangChain to be in charge of the actual database connection. Instead, you want to manage the **Engine** (native Chroma) yourself and just hand the **Keys** (the client) to LangChain when it needs to do some AI work.

![][image46]

## Basic Code Pattern (to learn the flow)

![][image47]

## The Relationship: Vector DB vs. Vector Store

![][image48]

## Single Source

![][image49]

### Code (Single Source)

![][image50]

[image46]: ../images/image46.png
[image47]: ../images/image47.png
[image48]: ../images/image48.png
[image49]: ../images/image49.png
[image50]: ../images/image50.png
