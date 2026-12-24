---
title: Python String
aliases: [str, string slicing]
tags: [python, syntax, types, string]
created: 2026-08-03
related: ["[[numbers]]"]
---

# Type: Strings

- 'hello' is the same as "hello"

---
## Use quote inside a string

```python
print("He is called 'Johnny'")
print('He is called "Johnny"')
```

---
## Multiline Strings

```python
a = """Lorem ipsum dolor sit amet,
consectetur adipiscing elit,
sed do eiusmod tempor incididunt
ut labore et dolore magna aliqua."""

a = '''Lorem ipsum dolor sit amet,
consectetur adipiscing elit,
sed do eiusmod tempor incididunt
ut labore et dolore magna aliqua.'''
```

---
## Strings are Arrays

```python
a = "Hello, World!"
print(a[1]) # e
```

---
## String Length

```python
a = "Hello, World!"
print(len(a))
```

---
## Check String

```python
txt = "The best things in life are free!"
print("free" in txt) # true
txt = "The best things in life are free!"
print("expensive" not in txt)
```

---
## Slicing

```python
b = "Hello, World!"
print(b[2:5]) # llo # get 2-4

b = "Hello, World!"
print(b[:5]) # hello # get 0-4

b = "Hello, World!"
print(b[2:]) # get 2-end

b = "Hello, World!"
print(b[-5:-2]) # orl (not include pos -2)
```

---
## Upper, Lower

```python
a = "Hello, World!"
print(a.upper())

a = "Hello, World!"
print(a.lower())
```

---
## Remove Whitespace

```python
a = " Hello, World! "
print(a.strip()) # returns "Hello, World!"
```

---
## Replace String

```python
a = "Hello, World!"
print(a.replace("H", "J"))
```

---
## Split String

```python
a = "Hello, World!"
print(a.split(",")) # returns ['Hello', ' World!']
```

---
## F-String

- Okay for string and integer

```python
age = 36
txt = f"My name is John, I am {age}"
print(txt)

price = 59
txt = f"The price is {price:.2f} dollars"
print(txt)
```

---
## Escape character `\"`

```python
txt = "We are the so-called \"Vikings\" from the north."
```
