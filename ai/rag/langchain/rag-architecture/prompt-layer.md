# Prompt Layer

## Prompt Layer

**RAG Extracts**  
**![][image81]**

## Explanation

### condense\_questoin\_prompt

- acts as an input re-writer  
- clean up human conversational speech before hitting the vector db

**Example Input:**

- chat\_history: "User: I am working on the HRMIS2 project."  
- question: "How do I deploy it?"  
* Prompt Output (Standalone Question):   
  "What are the deployment steps for the HRMIS2 system?"

**![][image82]**

---

### qa\_prompt

- standard Knowledge-Grounded Generation promp  
- defines the core persona, tone, and strict boundaries for standard conversation  
- provide searched query src  
- prevent llm use their training src instead (make things up)

**![][image83]**

### ---

citation\_prompt

- can't just trust a summary blindly—you need to know exactly which document and which section a claim came from so a human can verify it.

**![][image84]**

[image81]: ../images/image81.png
[image82]: ../images/image82.png
[image83]: ../images/image83.png
[image84]: ../images/image84.png
