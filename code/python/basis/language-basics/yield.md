# yield

# yield

It is is a keyword used inside a function to return a value to the caller and pause the function's execution while saving its entire state

---

## Features

1) it turns regular function to a generator function  
   ```python
   def gen_values():
       yield 1  # Not immediately run
       yield 2
       yield 3

   gen_values()
   ```
   ```
   <generator object gen_values at 0x790bb5e90ca0>
   ```
   

| Generator it knows how to produce values doesn’t produce values until asked |
| :---- |

   

\- \- \- \- \- \- \- \- \- \- 

2) giving one item at a time and "stays alive" to give you the next one later.

	```python
	def gen_values():
	  yield 1
	  yield 2
	  yield 3

	gen_values_obj = gen_values()
	print(next(gen_values_obj))
	print(next(gen_values_obj))
	print(next(gen_values_obj))
	print(next(gen_values_obj))
	```
	```
	1
	2
	3
	---------------------------------------------------------------------------
	StopIteration                            Traceback (most recent call last)
	/tmp/ipython-input-1162248621.py in <cell line: 0>()
	      8 print(next(gen_values_obj))
	      9 print(next(gen_values_obj))
	---> 10 print(next(gen_values_obj))

	StopIteration:
	```

## ---

## Comparison (return vs yield)

| Feature | `return` | `yield` |
| :---- | :---- | :---- |
| **State** | The function "**dies**" immediately. | The function "**pauses**" and remembers where it was. |
| **Data** | Sends back the **whole list** at once. | Sends back **one item at a time**. |
| **Memory** | Uses **a lot of RAM** for big lists. | Uses **almost no RAM** (very efficient). |

---

## Other usecase

- with a for loop  
  ```python
  def gen_values():
    yield 1
    yield 2
    yield 3

  gen_values_obj = gen_values()
  for value in gen_values_obj:  # Calls next() automatically, exits loop automatically
    print(value)
  ```

- to save ram  
  ```python
  def get_primes_list(start, end):  # takes ram
    primes = []
    for num in range(start, end + 1):
      if num < 2:
        continue
      is_prime = True
      for i in range(2, num):
        if num % i == 0:
          is_prime = False
          break
      if is_prime:
        primes.append(num)
    return primes

  get_primes_list(50, 100)
  # [53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
  ```
  ```python
  def gen_primes(start, end):
    for num in range(start, end + 1):
      if num < 2:
        continue
      is_prime = True
      for i in range(2, num):
        if num % i == 0:
          is_prime = False
          break
      if is_prime:
        yield num

  gen_primes_obj = gen_primes(50, 100)
  print(next(gen_primes_obj))
  # <generator object gen_primes at 0x7bc479823c40>
  # 53
  ```

---

## When to use

**Large Files:** If you are reading a 10GB text file, don't `return` the lines (your RAM will explode). `yield` the lines one by one.

**Infinite Sequences:** You can have a `while True: yield i` that goes on forever without crashing.

**Resource Management:** Like the database example above, where you need to "do something before" and "do something after".

\- \- \- \- \- \- \-

```python
def fetch_lines(filename):
    with open(filename, 'r') as file:
        for line in file:
            yield line

zen = fetch_lines('zenofpython.txt')
print(next(zen))
print(next(zen))
print(next(zen))
print(next(zen))
print(next(zen))
```

- zen is a generator (after assignation as above)  
  ```
  <generator object fetch_lines at 0x0000027551D1CF90>
  ```

---

### Important Example (return vs yield)

- SQLAlchemy: get db session

```python
def get_db():
    db = SessionLocal()
    try:
        return db      # <--- The function DIES here
    finally:
        db.close()     # <--- This runs IMMEDIATELY before the route even
```

#### return

- immediate dies  
- http request can’t access the connection

```python
db_session = get_db()

# ❌ CRASHES HERE!
# sqlalchemy.exc.InvalidRequestError: This Session's transaction has been rolled back due to a previous exception during flush, or the connection is closed.
db_session.execute(select(User))
```

\- \- \- \- \- \- \- \-

#### yield

- The function opens the session, passes it to your code via `yield`, and **freezes in memory** without running the `finally` block.   
- Once your endpoint returns the HTTP response, FastAPI closes the request frame. This wakes your generator back up, steps into the `finally:` block, executes `db.close()` safely, and **only then does the function officially die.** 

---

### Example 2 (The "Big Data" Streamer)

```python
def process_huge_file(file_path):
    with open(file_path, "r") as f:
        for line in f:
            # Logic: Clean the data, format it, etc.
            clean_line = line.strip().upper()

            yield clean_line  # "Pushes" one line out and pauses
```

How you use it:

```python
# This loop will NEVER crash your RAM,
# even if the file is 100GB.
for row in process_huge_file("massive_data.csv"):
    if "ERROR" in row:
        print(f"Found an issue: {row}")
```

- the server does not store the previous lines in RAM. Each time the loop hits a new line, the previous line is "discarded" and its memory is freed up for the next one.

---

### Example 3 (Infinite sequences)

```python
def infinite_counter():
    n = 1
    while True:
        yield n
        n += 1

counter = infinite_counter()

print(next(counter)) # 1
print(next(counter)) # 2
# ... you can keep doing this forever.
```

- yield pauses the function instead of stopping it, you can create a function that never ends
