# Session

## Session

- session exists inside a connection  
- It stores your specific settings for that moment, such as your timezone, your current transaction state, temporary tables you've created, and your user permissions.

---

## Session vs Connection

- the Connection is the physical pipe, and the Session is the **conversation** happening inside that pipe.  
- 1 connection only has 1 session at a time

![][image2]

![][image3]

---

## Implementation 

### without ORM (using Psycopg)

- create a session (Using Psycopg)

![][image4]

### with ORM (SQLAlchemy)

- **create\_engine()**: initialise a connection pool

| create\_engine() properties ![][image5] |
| :---- |


![][image6]

![][image7]

- every time get\_db() is called, generate a unique session

---

[image2]: ../images/image2.png
[image3]: ../images/image3.png
[image4]: ../images/image4.png
[image5]: ../images/image5.png
[image6]: ../images/image6.png
[image7]: ../images/image7.png
