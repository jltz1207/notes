# Type (Data Structure)

## MemoryStore

| value  type: dictionary ![][image133] |
| :---- |

## TrustCall

| result (dict) result \= trustcall\_extractor.invoke({"messages": \[SystemMessage(content\=system\_msg)\]\+conversation})  ![][image134] result\[“responses”\] (Pydantic Model) follow the schema provided result\[“response\_metadata”\] list of dict  ![][image135] |
| :---- |

| “existing”     result \= trustcall\_extractor.invoke({"messages": updated\_messages,                                          "existing": existing\_memories})  ![][image136]  |
| :---- |

[image133]: ../images/image133.png
[image134]: ../images/image134.png
[image135]: ../images/image135.png
[image136]: ../images/image136.png
