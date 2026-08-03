# Database Basis

## The Isolation Rule

- database creates a new session for every connection to ensure concurrency

- **Privacy:** If User A is halfway through writing a 10-page report, they don't want User B to walk in and delete page 5 before User A has even finished.
- **Safety:** Sessions allow the database to "undo" (Rollback) one person's work without accidentally undoing everyone else's work on the entire server.

- while users through backend build connections to Database

---

## “Snapshort” (MVCC)

- Multi-Version Concurrency Control  
- This is the magic that explains why two sessions see different things

**2. The "Snapshot" (MVCC)**

Most modern databases use a system called **MVCC** (Multi-Version Concurrency Control). This is the "Magic" that explains why two sessions see different things.

When you start a session, the database essentially gives you a **Polaroid photo** of the data at that exact microsecond.

1. **Session A** looks at the photo: "I see 1 item in stock."
2. **Session B** looks at its own photo, decides to buy the item, and tells the database: "Update the master record to 0."
3. **The Database** updates the master record, but **Session A is still holding its original Polaroid.** Until Session A "refreshes" (ends its transaction and starts a new one), it is looking at a version of reality that no longer exists.

---

## Process Manager

1. **The Connection:** When your app connects, the Process Manager assigns a unique `Process ID` (PID). This is your "Session."
2. **The Memory:** The database allocates a small slice of RAM just for your session's variables and "Undo logs."
3. **The Locking:** If your session starts changing a row, the database puts a "Post-it note" on that row saying: *"Session #123 is editing this; everyone else, please wait."*

---

## Locking

### Block Timing

- **Read (SELECT) is NOT locked**   
- Delete and update will lock

| If User 1 is... | And User 2 wants to... | Does User 2 wait? |
| :---- | :---- | :---- |
| Reading (`SELECT`) | Read (`SELECT`) | No. (Unlimited readers). |
| Reading (`SELECT`) | Update (`UPDATE`) | No. (The writer doesn't care if you're just looking). |
| Updating (`UPDATE`) | Read (`SELECT`) | No. (Reader sees the "Old" version). |
| Updating (`UPDATE`) | Update (`UPDATE`) | YES. (Two people cannot hold the pen at once). |
| Updating (`FOR UPDATE`) | Read (`FOR UPDATE`) | YES. (Both asked for the "Key"). |

---

Row-Level Locking (The Standard)

When you run a command like `SELECT * FROM users WHERE id = 5 FOR UPDATE`, the database is smart. It only puts a "Do Not Disturb" sign on **Row #5**.

- **User B** can still edit Row #6.
- **User C** can still edit Row #7.
- **The Benefit:** Thousands of people can use the same table at the exact same time as long as they are touching different rows.

---

