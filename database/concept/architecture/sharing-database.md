# Sharing Database

## Sharing Database

- LangGraph's checkpointer \+ Application Layer

### (A) Shared Database, Separate Pools (Easiest)

- SQLAlchemy handles your User/Product/Order tables.  
- LangGraph handles the checkpoints tables.

![][image13]

### (B) Shared Database, Shared Pools

![][image14]

[image13]: ../images/image13.png
[image14]: ../images/image14.png
