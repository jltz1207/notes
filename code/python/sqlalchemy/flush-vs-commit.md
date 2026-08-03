# flush vs commit

**`flush()`** pushes your local Python changes (inserts, updates, deletes) to the database's memory. The database holds them in a **pending transaction**. Other database users cannot see these changes yet, and they aren't permanent.

**`commit()`** tells the database, *"Everything looks good, make it permanent."* It automatically runs a `flush()` first, saves the transaction permanently, and closes the transaction block.

![][image35]

[image35]: images/image35.png
