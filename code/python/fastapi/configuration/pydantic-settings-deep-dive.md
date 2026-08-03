# config (.env)

## core/config.py

- split up env to .env.prod & .env.dev  
- centralizes all app configuration, making it easy to switch databases or environments.

![][image39]

\_env\_file (argument)

- comes from **BaseSettings**  
- passing a configuration argument to **BaseSettings.\_\_int\_\_**

can’t comment out keys \-\> keys have to match with .env’s

| Run的時候  ![][image40]  | Docker yml  ![][image41] |
| :---- | :---- |

---

## Priority

| priority | description | code/cmd |
| :---- | :---- | :---- |
| 1 | 手動直接傳入  | Settings(\_env\_file=”.env”) , Settings(DATABASE\_URL="postgresql://tester:Pass111@localhost:5432/TestDB") |
| 2 | 由 Linux、Windows 或 Docker environment: 灌進去的變數 | ![][image42] |
| 3  (沒有1&2，就無敵） | .env file  |  |
| 4 | python variable | ![][image43]  |

---

## Why BaseSettings from pydantic?

- Inherantance to BaseSettubgs  
- BaseSettings has a custom \_\_init\_\_ method that performs a "Scanning Phase":  
  ![][image44]

### Pydantic’s Pros

![][image45]

(A) Automatic .env Loading

- It automatically looks for a file named `.env`  
- It reads the keys (like `DATABASE_URL`).  
- If it finds them in `.env`, it uses those values.  
- If it **doesn't** find them, it falls back to your defaults (like `"sqlite:///./test.db"`)

(B) Type Validation 

- allows type like int instead of just string in .env  
- .env always strings

[image39]: ../images/image39.png
[image40]: ../images/image40.png
[image41]: ../images/image41.png
[image42]: ../images/image42.png
[image43]: ../images/image43.png
[image44]: ../images/image44.png
[image45]: ../images/image45.png
