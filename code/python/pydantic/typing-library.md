# Typing Library

# Typing library

- from typing import …

## Literal Types

- a field must be one of a few specific values   
- it restricts the input to a specific "Enum-like" set 

```python
from typing import Literal

class Server(BaseModel):
    status: Literal["up", "down", "maintenance"]
```

\- \- \- \- \- \- \- \- \-

## Annotated

- attach "metadata" to a type without breaking the type itself   
- define reusable TYPE

```python
from typing import Annotated
from pydantic import BaseModel, Field

# Define a reusable type: A string that is always 3-10 characters
Username = Annotated[str, Field(min_length=3, max_length=10)]

class User(BaseModel):
    account_name: Username
    nickname: Username  # Both fields now share the same validation logic
```

\- \- \- \- \- \- \- \- \-

## Any

- could be anything  
- Pydantic will perform **no validation** on this field 

```python
from typing import Any
from pydantic import BaseModel

class Webhook(BaseModel):
    event_type: str
    raw_data: Any  # Could be anything
```
\- \- \- \- \- \- \- \- \-

Optional

- can be null

\- \- \- \- \- \- \- \- \-

Final 

- constant

```python
_ATX_HEADING_RE: Final[re.Pattern[str]] = re.compile(r"^ {0,3}#{1,6}\s+\S")
```
