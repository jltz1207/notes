# Bytes vs Stream

## Bytes vs Stream

### Bytes

- In-Memory  
* The entire payload is transferred and loaded into the server's RAM before your code can even start interacting with it.


- Use **Bytes** when the data is small, and you need to inspect, modify, or pass the *whole* thing around instantly (like a small JSON string or a user avatar) 

\[ Client \] \====( Entire 100MB File )====\> \[ Server RAM \] \====\> \[ Your Code Processes It \] 

| ![][image69] |
| :---- |

---

### Stream

- chunked/Flowing  
* The data is broken into tiny, manageable pieces (chunks). Your code starts processing the first chunk while the second chunk is still traveling over the network.


- Use a **Stream** whenever you are dealing with files of unknown sizes, large assets (videos, audio, heavy PDFs), or real-time data data feeds.   
  


\[ Client \] \===(chunk 3)=== (chunk 2)=== (chunk 1)===\> \[ Your Code Processes Chunk 1 \]  
                                                    				  \[ Server RAM stays empty/low \]

| ![][image70] |
| :---- |

---

## Comparison

![][image71]

## ---

## Handling 

- two ways to access blob

## (A) Bytes

- raw binary data  
- used up ram

![][image72]

—

## (B) File-like object

- handle/pointer to the data

![][image73]  
---

[image69]: ../images/image69.png
[image70]: ../images/image70.png
[image71]: ../images/image71.png
[image72]: ../images/image72.png
[image73]: ../images/image73.png
