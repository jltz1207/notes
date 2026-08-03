# flush vs commit

**`flush()`** pushes your local Python changes (inserts, updates, deletes) to the database's memory. The database holds them in a **pending transaction**. Other database users cannot see these changes yet, and they aren't permanent.

**`commit()`** tells the database, *"Everything looks good, make it permanent."* It automatically runs a `flush()` first, saves the transaction permanently, and closes the transaction block.

```text
[ Python Objects ]  --( session.add / modify )-->  Items are sitting in your shopping cart.
       |
  await session.flush()
       |
       v
[ DB Transaction ]  --------------------------->  You entered your address and credit card.
       |                                          The store holds the items for you (IDs are generated),
       |                                          but you haven't been charged yet. You can still cancel.
       v
  await session.commit()
       |
       v
[ Permanent Disk ]  --------------------------->  You hit "Place Order". Money is exchanged,
                                                    and the transaction is permanently closed.
```
