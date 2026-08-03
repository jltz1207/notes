# other functions

## model\_dump\_json()

- converts your model into a **serialized JSON string** 

**![][image34]**

---

## model\_validate()

- converts dictionary into Pydantic object  
- checking base on Pydantic Validation Logic

![][image35]

---

## model\_validate\_json()

- parse a raw JSON string to Pydantic object

![][image36]

---

## model\_copy() (Cloning)

- create a complete copy of the model instance  
- Usecase: You want to change one or two values without modifying the original object

![][image37]

---

## model\_json\_schema() 

- returns a dictionary representing the JSON Schema of the model  
- Generating documentation or telling a frontend what the data structure looks like 

[image34]: images/image34.png
[image35]: images/image35.png
[image36]: images/image36.png
[image37]: images/image37.png
