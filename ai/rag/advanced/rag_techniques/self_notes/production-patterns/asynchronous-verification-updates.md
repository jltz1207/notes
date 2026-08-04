# Asynchronous Verification Updates

## Asynchronous Verification Updates 

- is a user-interface (UI) design strategy used in RAG systems to eliminate user wait time while ensuring factual accuracy.  
- Instead of making the user wait for the *entire* pipeline (Search \-\> Rerank \-\>  Generate \-\> Fact-Check) before showing anything, the system splits the process into two phases: Fast Stream and Background Check.

```
[ User Request ]
      |
      v
[ Pipeline Processing ] ──(SSE / WebSocket)──> UI shows intermediate status messages
      |
      v
[ Fast Stream Phase ] ────> Streams LLM response & citations immediately to user
      |
      ├──────────────────────────────┐
      v                              v
[ Display Unverified Content ]  [ Background Task ]
(User reads generated answer)   (Fact-check Engine runs in parallel)
      ^                              |
      |                              v
[ Visual Updates ] <──────────────[ Real-Time Badging ]
(Citations update to Checked/Verified)
```

1. **Immediate Delivery (Fast Stream):** The LLM generates text and streams it straight to the screen. Inline citations appear immediately, but in an "unverified" or neutral state (e.g., standard text or grey icons).  
     
2. **Parallel Check (Background Task):** As soon as the generation completes (or per-sentence), a secondary background worker evaluates the generated claims against source documents.  
     
3. **Live UI Patching:** As the background task finishes verifying each citation, it fires a lightweight event via your stream (SSE/WebSockets). The UI updates dynamically without refreshing—adding a visual indicator (e.g., green checkmark icon, highlighted badge, or confidence score).

---

## Pros

- **Reduces Perceived Latency:** Fact-verification checks (e.g., using small NLI models or second LLM passes) can add 1–3+ seconds. Streaming text immediately makes the system feel instant.

- **Maintains High UI Responsiveness:** The UI remains interactive and readable while heavy background validation logic processes in the backend.

- **Builds Trust via Transparency:** Users see *how* and *when* claims are validated, rather than staring at a generic loading spinner.
