# yield

# yield

It is is a keyword used inside a function to return a value to the caller and pause the function's execution while saving its entire state

---

## Features

1) it turns regular function to a generator function  
   ![][image39]  
   

| Generator it knows how to produce values doesn’t produce values until asked |
| :---- |

   

\- \- \- \- \- \- \- \- \- \- 

2) giving one item at a time and "stays alive" to give you the next one later.

	![][image40]

## ---

## Comparison (return vs yield)

![][image41]

---

## Other usecase

- with a for loop  
  ![][image42]

- to save ram  
  ![][image43]

---

## When to use

![][image44]  
\- \- \- \- \- \- \-

![][image45]

- zen is a generator (after assignation as above)  
  ![][image46]

---

### Important Example (return vs yield)

- SQLAlchemy: get db session

![][image47]

#### return

- immediate dies  
- http request can’t access the connection

![][image48]

\- \- \- \- \- \- \- \-

#### yield

- The function opens the session, passes it to your code via `yield`, and **freezes in memory** without running the `finally` block.   
- Once your endpoint returns the HTTP response, FastAPI closes the request frame. This wakes your generator back up, steps into the `finally:` block, executes `db.close()` safely, and **only then does the function officially die.** 

---

### Example 2 (The "Big Data" Streamer)

![][image49]

- the server does not store the previous lines in RAM. Each time the loop hits a new line, the previous line is "discarded" and its memory is freed up for the next one.

---

### Example 3 (Infinite sequences)

![][image50]

- yield pauses the function instead of stopping it, you can create a function that never ends

[image39]: ../images/image39.png
[image40]: ../images/image40.png
[image41]: ../images/image41.png
[image42]: ../images/image42.png
[image43]: ../images/image43.png
[image44]: ../images/image44.png
[image45]: ../images/image45.png
[image46]: ../images/image46.png
[image47]: ../images/image47.png
[image48]: ../images/image48.png
[image49]: ../images/image49.png
[image50]: ../images/image50.png
