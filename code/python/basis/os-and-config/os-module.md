# os & .env

# os

- interface between python code and the physical server

## what os can do?

1. Navigation (the current working directory)  
2. Path Manipulation  
3. File system Action (mkdir)  
4. Environment Management

## Environment Management

### os.environ

- A dictionary of system setting  
- A mapping of all environment variables  
- stored in RAM

**set and get**  
**![][image23]**

### os.getenv

- a shortcut for looking up a secret or setting without risking a crash.  
- similar to what **os.environ** did

![][image24]

### Difference (os.getenv() vs os.environ\[\])

![][image25]

## ---

## 

[image23]: ../images/image23.png
[image24]: ../images/image24.png
[image25]: ../images/image25.png
