# Docker, Container

## What is Docker?

It is a platform that wraps your application code along with everything it needs to run—the exact version of Python, database drivers, configuration settings, and libraries—into a secure, isolated container. 

executes exactly the same way. 

---

## 虛擬化技術 (Virtualization)

![][image1]

---

### VM vs Docker

![][image2]

---

### Virtual Machine

uses a software layer called a **Hypervisor** (like VMware or VirtualBox) to slice up your physical RAM and CPU to pretend it's a completely blank computer. On top of that fake hardware, you have to install a massive **Guest Operating System** (like a 2GB copy of Ubuntu Linux or Windows). Your app sits on top of all of that. You are paying a huge performance penalty just to run an idle OS kernel. 

![][image3]

---

### Containers (OS Level Isolation)

Containers entirely skip the Hypervisor and Guest OS layers. They sit directly on top of your host machine's existing operating system kernel. If you run 5 Python containers, they all share the exact same core Linux kernel that your computer is already running. They only pack the specific code and dependencies they need to execute. 

- By Design, one container should only run one single project (or component of a project)

![][image4]

| ![][image5] ![][image6] |
| :---- |

---

## One Container \= One Service

![][image7]

### Example. AI Project Architecture

![][image8]

[image1]: ../images/image1.png
[image2]: ../images/image2.png
[image3]: ../images/image3.png
[image4]: ../images/image4.png
[image5]: ../images/image5.png
[image6]: ../images/image6.png
[image7]: ../images/image7.png
[image8]: ../images/image8.png
