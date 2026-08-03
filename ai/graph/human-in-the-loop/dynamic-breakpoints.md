# Dynamic breakpoints

## Dynamic Breakpoint

**previous example**

- hard-coded the interruption during compilation  
- static, reach in every single time

**Dynamic Breakpoints** are different. 

- allow the graph to decide during execution whether it needs to pause based on specific conditions

---

## Interrupt (Key Concept)

## Basic Operation

from langgraph.types import interrupt

![][image206]

- Graph waits indefinitely until you resume execution with a response  
- Response is passed back into the node when you resume, becoming the return value of the interrupt() call

---

### With custom defined dictionary (show state)

![][image207]

![][image208]

- question, preview are **custom** fields

---

### Handle Breaks in Local

**Break in Studio**

- Easier no additional code needed  
- studio handles UI

![][image206]

**Break in local**

- handle the **input part** after interrupt  
- invoke/stream again to resume the code

![][image209]

![][image210]

---

## Command (resume)

### Resume moment

- the code before “interrupt” won’t be implemented again  
- start after interrupt

![][image211]

### Passed object

- user\_feedback object will be passed to the feedback

![][image212]  
![][image213]

---

## NodeInterrupt (Older way)

- the NodeInterrupt exception has been deprecated (starting from version 0.2) in favor of a more flexible and intuitive interrupt() function.

[image206]: ../images/image206.png
[image207]: ../images/image207.png
[image208]: ../images/image208.png
[image209]: ../images/image209.png
[image210]: ../images/image210.png
[image211]: ../images/image211.png
[image212]: ../images/image212.png
[image213]: ../images/image213.png
