# other functions

## model\_dump\_json()

- converts your model into a **serialized JSON string** 

```python
json_string = user.model_dump_json()
# Result: '{"id":1,"name":"Alice"}'
```

---

## model\_validate()

- converts dictionary into Pydantic object  
- checking base on Pydantic Validation Logic

```python
raw_data = {"id": 1, "name": "Alice"}
user = User.model_validate(raw_data)
```

---

## model\_validate\_json()

- parse a raw JSON string to Pydantic object

```python
raw_json = '{"id": 1, "name": "Alice"}'
user = User.model_validate_json(raw_json)
```

---

## model\_copy() (Cloning)

- create a complete copy of the model instance  
- Usecase: You want to change one or two values without modifying the original object

```python
new_user = user.model_copy(update={"name": "Bob"})
# Original 'user' is still Alice, 'new_user' is Bob.
```

---

## model\_json\_schema() 

- returns a dictionary representing the JSON Schema of the model  
- Generating documentation or telling a frontend what the data structure looks like 
