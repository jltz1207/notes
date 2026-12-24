# Project-based Environments

## The "Every Project" Rule

Even if you have package (e.g. `python-dotenv`) installed on your computer globally, you should still include it in every new project you build.

---
## Why?

If you share your code with a friend or deploy it to a server (like Heroku or AWS), that other computer won't have it.

---
## Solution

List packages in your project's **requirements.txt** or **pyproject.toml**.   
\=\> This tells the next person (or the server): "To run this code, you need this specific tool."

---
## Danger of “Only Once”

- **Version Conflicts**: Project A might need python-dotenv version 1.0, but Project B might need version 2.0. If you only have one global version, one of your projects will eventually break.  
- **Deployment Chaos**: When you try to move your code to a server, you'll have no record of which libraries your project actually needs to survive
