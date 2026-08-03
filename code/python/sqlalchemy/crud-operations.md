# Operations

## Operation (SQLAlchemy)

- db is a DBSession

### 1\. Insert

![][image13]

---

### 2\. Read (Select)

![][image14]  
\- \- \- \- \- 

#### scalars()

- "unwrapper", it tells SQLAlchemy: "I don't want a list of rows containing objects; I just want the objects themselves."  
    
* Before scalars, (is used for complex query)  
  ![][image15]  
- Each item is a **Row** containing one **User**. This is annoying because to get the username, you'd have to type `result[0][0].username`

* After scalars,  
  ![][image16]  
- a clean list of Python objects. You can immediately do users\[0\].username

**Common Patterns**  
**![][image17]**  
---

### 3\. Update

![][image18]

### 4\. Delete

![][image19]

### Common Modifier

![][image20]

---

[image13]: images/image13.png
[image14]: images/image14.png
[image15]: images/image15.png
[image16]: images/image16.png
[image17]: images/image17.png
[image18]: images/image18.png
[image19]: images/image19.png
[image20]: images/image20.png
