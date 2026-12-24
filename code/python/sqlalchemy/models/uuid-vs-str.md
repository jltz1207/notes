# syntax basis

---
# uuid vs str

- use true UUID types instead of String for database column representation

A string representation of a UUID takes up 36 bytes of storage space, whereas a native PostgreSQL UUID type is optimized down to just 16 bytes. Because primary keys are heavily indexed, using a native UUID drastically reduces your index memory footprint and speeds up your database lookups

---

## UUID(as\_uuid=True)

controls how data is converted as it travels back and forth between your Python application code and your PostgreSQL database.

Specifically, it forces SQLAlchemy to handle UUIDs as Python uuid.UUID objects inside your code, while letting PostgreSQL store them as its optimized, binary 16-byte UUID data type.
