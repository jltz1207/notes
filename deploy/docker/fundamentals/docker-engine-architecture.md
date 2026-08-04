# Docker Engine Architecture

## The Three Core Components 

- The Client, The Daemon, and The Registry

![][image19]

---

## 1\. The Docker Client (The Messenger) 

![][image20]

## 2\. The Docker Daemon (The Brains / dockerd)

- It runs constantly in the background as a persistent service (on Linux, it's typically managed by systemd)  
- The Daemon listens for API requests coming from the Client. When it receives an order, it manages the heavy machinery of the host operating system to **build images, allocate network bridges, provision storage volumes, and spin up containers**   
- 

## 3\. The Registry (Docker Hub / Private Registries) 

- It's a storage system for your Docker images  
- **The Image Repository:** By default, Docker looks at **Docker Hub**, a massive public registry. When you ask for an image that isn't on your local machine, the Daemon reaches out to the Registry to download it. You can also host private registries inside your company for proprietary code. 

---

## UNIX Domain Sockets (or Named Pipes on Windows)

They are communicating using standard **HTTP requests**.

Because they are roommates sharing the same hardware, sending HTTP requests over the public internet would be inefficient and insecure. Instead, they use a shortcut: **UNIX Domain Sockets** 

- like a local, internal pipe inside your computer's memory. The Client writes an HTTP request directly into that pipe, and the Daemon reads it instantly from the other side  
- It is incredibly fast and secure because no data ever leaves your physical machine

---

## Communication Example: Create a container (from an Image)

![][image21]

[image19]: ../images/image19.png
[image20]: ../images/image20.png
[image21]: ../images/image21.png
