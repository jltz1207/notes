# State

# Library (Pydantic,etc)

Three primary way to define schema

- TypedDict (standard)  
- dataclass  
- Pydantic (for robust validation)

# TypedDict (standard)

![][image177]  
---

# dataclass

- alternatives for schema type (TypeDict, Pydantic)  
- a class instead of a dict

## syntax

![][image178]  
![][image179]

- You access data using dot notation: state.messages.  
- You update data by returning a dictionary: return {"messages": \["new message"\]}

## typedict vs dataclass

![][image180]  
---

# Pydantic Approach (The Validation Layer)![][image181]

![][image182]  
![][image183]

## Comparison

![][image184]

---

# Pydantic Details

## default vs default\_factory

![][image185]

![][image186]

- default: The value is calculated **once** when your code first starts.  
- default\_factory: calculated when object is created

## Access

- dot notation

![][image187]

[image177]: ../images/image177.png
[image178]: ../images/image178.png
[image179]: ../images/image179.png
[image180]: ../images/image180.png
[image181]: ../images/image181.png
[image182]: ../images/image182.png
[image183]: ../images/image183.png
[image184]: ../images/image184.png
[image185]: ../images/image185.png
[image186]: ../images/image186.png
[image187]: ../images/image187.png
