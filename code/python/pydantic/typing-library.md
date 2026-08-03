# Typing Library

# Typing library

- from typing import …

## Literal Types

- a field must be one of a few specific values   
- it restricts the input to a specific "Enum-like" set 

![][image43]

\- \- \- \- \- \- \- \- \-

## Annotated

- attach "metadata" to a type without breaking the type itself   
- define reusable TYPE

![][image44]

\- \- \- \- \- \- \- \- \-

## Any

- could be anything  
- Pydantic will perform **no validation** on this field 

![][image45]  
\- \- \- \- \- \- \- \- \-

Optional

- can be null

\- \- \- \- \- \- \- \- \-

Final 

- constant

![][image46]

[image43]: images/image43.png
[image44]: images/image44.png
[image45]: images/image45.png
[image46]: images/image46.png
