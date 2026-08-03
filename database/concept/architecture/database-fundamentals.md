# Database Basis

## The Isolation Rule

- database creates a new session for every connection to ensure concurrency  
- ![][image15]

- while users through backend build connections to Database

---

## “Snapshort” (MVCC)

- Multi-Version Concurrency Control  
- This is the magic that explains why two sessions see different things

![][image16]

---

## Process Manager

![][image17]  
---

## Locking

### Block Timing

- **Read (SELECT) is NOT locked**   
- Delete and update will lock

![][image18]

---

Row-Level Locking (The Standard)

### ![][image19]

---

[image15]: ../images/image15.png
[image16]: ../images/image16.png
[image17]: ../images/image17.png
[image18]: ../images/image18.png
[image19]: ../images/image19.png
