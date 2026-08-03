# Packages & \_\_init\_\_.py

# Packages

## Import

from (path) import (class/func/obj)

![][image4]  
\=\> Execute al the code inside the file

### Flow

1. [main.py](http://main.py)  
2. run all code inside import packages  
3. run remaining code inside main.py

---

## Pycache

![][image5]

- anytime you import a module from script, it will automatically be cached inside Pycache  
- no need to keep re-compiling  
- similar to /bin

![][image6]  
![][image7]

---

## \_\_init\_\_.py

![][image8]

\~\~\~

### (A) Package Recognition

- "Treat this folder as a library."

### Old vs New

**Older Version**

- \_\_init\_\_.py \=\> this directory is a package

**Newer Version (Python 3.3)**

- No longer necessary  
- Any directory that contains Python scripts is able to be considered as a package

### (B) Package-Level Initialization

- when any package is imported, code inside (\_\_init\_\_.py) will be executed in very first time  
- can set up global variables / logging that the whole package needs.

### (C) Simplifying Imports 

#### Example

utils/\_\_init\_\_.py  
**![][image9]**

main.py  
**![][image10]**

#### Relative Imports

#### . notation

- “.” Relative Imports, looking into the current package/directory “utils”  
- if no “.”, it is finding from the entry point “[main.py](http://main.py)”

#### .. notation

- look into the parent parent directory (2 levels up)

#### ![][image11]

![][image12]

\~\~\~

#### Import Errors

- Depending on where you run the code the import is gonna work differently.

GIVEN:  \_\_init\_\_.py is the entry points  
![][image13]  
![][image14]

**Explanation**

- doesn't look "up" at the folder containing it, so it has no idea that a parent package even exists.  
- In the aspect of \_\_init\_\_.py, doesn’t see any directory/package

![][image15]

---

## \_\_all\_\_

![][image16]

- telling Python: **"Only allow these specific things to be exported."**

### Without  \_\_all\_\_

from package import \*  
\=\> import everything 

Example

\_\_init\_\_.py  
![][image17]

Developer users your package:

main.py  
![][image18]

#### Bad:

- **Shadowing:** If the developer already had a variable named `os` (maybe for "Operating System" strings), your `import *` just **overwrote** their variable with the actual Python `os` module.  
- **Confusion:** If they type `os.` and hit autocomplete, they see a massive list of functions. They might think, *"Wait, did I import os? Where did this come from?"*  
- **loat:** Your script's memory now holds references to modules you never intended to use in that specific file.

---

[image4]: ../images/image4.png
[image5]: ../images/image5.png
[image6]: ../images/image6.png
[image7]: ../images/image7.png
[image8]: ../images/image8.png
[image9]: ../images/image9.png
[image10]: ../images/image10.png
[image11]: ../images/image11.png
[image12]: ../images/image12.png
[image13]: ../images/image13.png
[image14]: ../images/image14.png
[image15]: ../images/image15.png
[image16]: ../images/image16.png
[image17]: ../images/image17.png
[image18]: ../images/image18.png
