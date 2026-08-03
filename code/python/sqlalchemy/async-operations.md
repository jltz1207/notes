# await operations

## Select (and Joins) 

![][image29]

\- \- \- \- \- \- \- \- \-

## Insert

You can insert data either by executing an explicit `insert()` statement or by adding an object to the session.

* *Note:* If you use `session.add()`, it is a synchronous operation. You don't `await` it until you force it to write to the database using `await session.flush()`.

![][image30]

\- \- \- \- \- \- \- \- \-

## Update

Like inserts, bulk updates use `execute()`, while individual object updates are tracked by the session and sent during a flush.

### Method A)

![][image31]

### Method B)

![][image32]

\- \- \- \- \- \- \- \- \-

## Delete

| synchronous ![][image33] asynchronous ![][image34]  |
| :---- |

\- \- \- \- \- \- \- \- \-

## Commit

Committing finalizes the transaction, writes all pending changes to the database, and closes the transaction block. This involves network round-trips and must be awaited.

[image29]: images/image29.png
[image30]: images/image30.png
[image31]: images/image31.png
[image32]: images/image32.png
[image33]: images/image33.png
[image34]: images/image34.png
