# parallel

# parallel\_tool\_calls \= True 

- It can run the SAME \[Class\] tool multiple times simultaneously ![][image75]  
    
- It can run the SAME \[Function\] tool multiple times simultaneously   
  e.g. get the weather of the entire week  
  ![][image76]

- It will run DIFFERENT tools at the same time 

	![][image77]

## Difference between setting True and False

![][image78]

---

## AIMessage structure changed

With `parallel_tool_calls=False` 

![][image79]

With `parallel_tool_calls=True` (default)

![][image80]

---

## Flow

![][image81]

- When your two parallel nodes finish executing, LangGraph combines their individual return payloads. By the time execution loops back and steps foot inside the task\_mAIstro node for the second time, your state\["messages"\] list will have exactly two distinct ToolMessage entries appended right to the very end.

[image75]: ../images/image75.png
[image76]: ../images/image76.png
[image77]: ../images/image77.png
[image78]: ../images/image78.png
[image79]: ../images/image79.png
[image80]: ../images/image80.png
[image81]: ../images/image81.png
