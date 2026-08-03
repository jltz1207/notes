# Configuration and Environments

## Overview

| Feature | ASP.NET Core (.NET) | FastAPI (Python) |
| :---- | :---- | :---- |
| **Storage** | appsettings.json | .env files |
| **Mapping Class** | public class AzureOptions { ... } | class Settings(BaseSettings): ... |
| **Access Pattern** | IOptions\<AzureOptions\> | get\_settings() Dependency |
| **Validation** | AddOptions\<T\>().Validate(...) | Native Pydantic Validation |

## pydantic-settings

Step 1: Create the .env

![][image2]

Step 2: Create the Settings Model (The "Options" Class)

![][image3]

- Pydantic looks for a match between the environment variable name (`OPENAI_API_KEY`) and your class attribute name (`openai_api_key`). It ignores case by default.

## Implementing Environments (Dev vs. Prod)

![][image4]

[image2]: ../images/image2.png
[image3]: ../images/image3.png
[image4]: ../images/image4.png
