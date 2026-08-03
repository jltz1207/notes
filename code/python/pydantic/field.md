# Field

## Summary of `Field` Capabilities 

| Category | Arguments | Use Case |
| :---- | :---- | :---- |
| **Numbers** | gt, lt, ge, le, multiple\_of | Prices, ages, counts |
| **Strings** | min\_length, max\_length, pattern | Usernames, codes, IDs |
| **Metadata** | title, description, examples | Documentation, UI generation |
| **Mapping** | alias, validation\_alias | Consuming non-Pythonic APIs |
| **Secrets** | exclude | Hiding passwords/tokens |

---

## Numeric Constraints

![][image18]  
---

## String Constraints 

![][image19]

---

## Metadata and Documentation 

- adding extra context to your data  
- other tools (like FastAPI or documentation generators) use it to explain to humans (and other developers) what that data actually represents

![][image20]

### Code Example

![][image21]

![][image22]

**Extra Custom Metadata (json\_schema\_extra)**

- If the standard fields (title, description, examples) aren't enough, you can add anything you want via json\_schema\_extra

![][image23]

---

## Default Values, default\_factory

- **default**: The value is calculated **once** when your code first starts.  
- **default\_factory**: calculated when object is created

![][image24]

### Code

![][image25]

---

## Controlling Serialization

- use **Field** to tell Pydantic how to behave when you turn the model back into a dictionary or JSON

- **exclude**: If set to True, this field will be omitted when you call ***model\_dump()***. Perfect for sensitive data like passwords.

![][image26]

---

[image18]: images/image18.png
[image19]: images/image19.png
[image20]: images/image20.png
[image21]: images/image21.png
[image22]: images/image22.png
[image23]: images/image23.png
[image24]: images/image24.png
[image25]: images/image25.png
[image26]: images/image26.png
