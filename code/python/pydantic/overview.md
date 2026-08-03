# Pydantic

## Pydantic

**Pydantic** is a data validation and settings management library for Python. It is the "gatekeeper" for your application's data, ensuring that the information coming into your code (from a user, an API, or a database) matches the exact structure and type you expect.

- handles **request body parsing** and **automatic documentation** (Swagger).

![][image1]

---

## Compare to .net

### ![][image2]![][image3]

---

## Code Example 1: Basic Usage

![][image4]  
---

## Code Example 2:  Staff CRUD Schemas (Three-Model Pattern)

![][image5]  
![][image6]

### Explanation

#### (A) class StaffBase(BaseModel):

* inherit from BaseModel (core class from Pydantic)  (like `class StaffBase : IEntity`)

  ![][image7]


![][image8]

#### (B)  {"id": 1, \*\*staff\_in.model\_dump()}

- Return data type \=\> **JSON Dictionary**  
- Pydantic translates the JSON Dictionary into the Python Object

**The "Response" Flow**  
![][image9]  
![][image10]  
**\~\~\~**

**model\_dump()**

- convert your validated Pydantic object back into a plain Python Dictionary

\*\*staff\_in.model\_dump()

- \*\* unpack operator  
- unpacked result  
  ![][image11]

![][image12]

![][image13]

---

## Code Example 3: To DB

![][image14]

## Highlighted function

data.model\_dump()

- convert **Pydantic model** to **python dictionary**

data.model\_dump\_json()

- convert Pydantic model to JSON-formatted string

user\_pydantic \= UserResponse..model\_validate(db\_user)

- convert db model to pydantic model

[image1]: images/image1.png
[image2]: images/image2.png
[image3]: images/image3.png
[image4]: images/image4.png
[image5]: images/image5.png
[image6]: images/image6.png
[image7]: images/image7.png
[image8]: images/image8.png
[image9]: images/image9.png
[image10]: images/image10.png
[image11]: images/image11.png
[image12]: images/image12.png
[image13]: images/image13.png
[image14]: images/image14.png
