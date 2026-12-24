---
title: 環境變數（.env）
aliases: [environment variables, .env, dotenv]
tags: [python, config]
created: 2026-08-03
related: ["[[01-os-module]]"]
---

# Environment Variables (.env)

- a simple text file used to store **Environment Variables**.  
- Security (Secrets Management)  
- Environment Switching: Local to Production

---
## Structure of  .env

```ini
# This is a comment
DATABASE_URL=postgres://user:password@localhost:5432/mydb
STRIPE_API_KEY=sk_test_4eC39HqLyjWDarjtT1zdp7dc
DEBUG=True
PORT=8000
```

---
## Use

### (a) Install the library

pip install python-dotenv

---
### (b) Load and Access

```python
import os
from dotenv import load_dotenv

# This searches for a .env file and loads the variables into os.environ
load_dotenv()

# Now you can access them like normal environment variables
api_key = os.getenv("STRIPE_API_KEY")
debug_mode = os.getenv("DEBUG")

print(f"Connecting with key: {api_key}")
```
