# Transaction Block

## Transaction Block 

- unit of work, save (commit) once (Autocommit \= False)  
- defined by the space between a **BEGIN** command and a **COMMIT** (or ROLLBACK) command.  
- bundles one or more SQL statements (like `INSERT`, `UPDATE`, `DELETE`) 

```sql
BEGIN; -- Start the block
  UPDATE accounts SET balance = balance - 100 WHERE id = 1;
  UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT; -- End the block and save everything
```

---

## Autocommit

- every single execute() command is its own mini-transaction. It is saved to the disk (db) immediately.

In Autocommit mode, the database does not wait for a `COMMIT` command. Every individual SQL statement you send is treated as its own independent transaction.

- **Command 1:** `INSERT...` -> Database immediately writes to disk.
- **Command 2:** `UPDATE...` -> Database immediately writes to disk.

There is no "Undo" button in Autocommit. Once the command finishes, the data is changed permanently for all users to see.

---

## Transaction Block vs Autocommit

Transaction Block (Word Doc)

- working in a Word Document where you have to hit "Save" (Commit) or "Undo" (Rollback) to finalize changes.

Autocommit (Google Doc)

- every single keystroke is saved to the server the moment you make it.

---

## What happens if CREATE INDEX CONCURRENTLY inside the pool (Application layer)

PostgresSaver(setup\_conn).setup()

\=\> CREATE INDEX CONCURRENTLY (create a searching map behinds data)

It requires to work in autocommiit mode (X inside Transaction Block)

| Why? a Concurrent Index build is a massive, multi-step operation that needs to see what everyone else is doing in real-time. It doesn't happen in one step; it happens in two distinct phases (scanning the table twice). Deadlock logic (Save state in step 1, then start step 2\) The Concurrent Index says: "I need to see other people's changes and wait for them to finish before I can move to Phase 2." If the index were allowed inside your transaction, it would be waiting for itself to finish  |
| :---- |

