# Middleware

# Middleware

- is a function that runs for every single request beforereaching path operation

## Lifecycle

![][image56]

## Structure

![][image57]

## Middleware vs. Dependencies

![][image58]

## CORS Middleware

- predefined by fastapi

from fastapi.middleware.cors import CORSMiddleware

app \= FastAPI()

origins \= \[  
    "http://localhost:3000",  \# Your React/Frontend URL  
    "https://yourdomain.com",  
\]

app.add\_middleware(  
    CORSMiddleware,  
    allow\_origins=origins,  
    allow\_credentials=True,  
    allow\_methods=\["\*"\],  
    allow\_headers=\["\*"\],  
)

[image56]: ../images/image56.png
[image57]: ../images/image57.png
[image58]: ../images/image58.png
