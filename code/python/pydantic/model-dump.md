# Model Namespace

In Pydantic V2, all the built-in helper methods are prefixed with model\_ to avoid clashing with your own field names (like id or schema).

# model\_dump()

## model\_dump() (To Dictionary)

- converts your validated model instance back into a standard Python dictionary

![][image27]

### exclude\_unset

- giving the fields only when passing to init

![][image28]

### exclude (The "Privacy" Shield)

- pass a set of field names to exclude

![][image29]

### include (The "Focus" Lens) 

- specify the only fields you care about. (set)

![][image30]

---

## Nested Filtering

### 1\) Basic Nested Filtering

- only for one user

![][image31]

### 2\) Filtering Lists (The `__all__` keyword) 

- special key **{"\_\_all\_\_"}** to apply a filter to every item in that list.  
- for a list of data

![][image32]

### 3\) Deep Nesting

- company 的所有 department 的所有 employee的 salary

![][image33]

[image27]: images/image27.png
[image28]: images/image28.png
[image29]: images/image29.png
[image30]: images/image30.png
[image31]: images/image31.png
[image32]: images/image32.png
[image33]: images/image33.png
