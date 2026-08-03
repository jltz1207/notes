# Details

## AIMessage

- only AIMessage includes the “tool\_calls” property

![][image59]

## 

## ---

## 

## Three Ways to Pass Tools

- both python class, function can be passed to .bind\_tools()   
- @tool decorator is not a must

| class ![][image60] |
| :---- |

| function ![][image61] |
| :---- |

| @tool Decorator  ![][image62] |
| :---- |

#### When to use @tool?

**![][image63]**

---

## Dive into “Passing Class as Tools” 

- Purpose: Get the Parsed variable, base on prompt provided  
- it works similar to **“with\_structured\_output”**

- The result is inside **messages\[“tool\_calls”\]\[0\]\[“args”\]**  
- don't have to run additional function again and return to the previous llm  
- but still have to return **ToolMessage** to the previous llm

---

## “tool\_calls” structure (inside AIMessage)

- “args” \=\> The param llm passed to the tools function  
- provide with a required type dict

![][image64]

---

[image59]: ../images/image59.png
[image60]: ../images/image60.png
[image61]: ../images/image61.png
[image62]: ../images/image62.png
[image63]: ../images/image63.png
[image64]: ../images/image64.png
