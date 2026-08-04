# Compiled Language vs Interpreted Language

- The main difference is when **and** how **the code is translated into a form the computer can understand**. 

### Compiled languages

- need build (compile) when test/depoly  
- C\# (.NET), Java, C++, Go, Rust 

你寫了一支 ASP.NET 的網頁後端程式。你不能直接把 `.cs` 原始碼檔案丟上伺服器跑。你必須在 VS Code 或 Visual Studio 裡執行 `dotnet build`。系統會把幾百支程式碼檔案編譯、連結，最後打包成一個乾淨的 `.dll` 或 `.exe` 檔，伺服器才能執行它。 

### Interpreted languages 

- translate and execute the code line-by-line or statement-by-statement during runtime   
- executed by interpreter (python.exe)  
- Python, JavaScript, Ruby, PHP

| fastapi也沒有build ![][image139] |
| :---- |

---

## Comparison

![][image140]

---

## Python deploy要build的原因

- python file build后, 變成 **.pyc** 的file

### **1\. Python 套件裡面「混了 C 語言原始碼」** 

這就是我們前一題聊到 **GCC** 的場景。 當你在 Docker 裡 `pip install` 某些高效能的套件（如資料庫驅動、機器學習工具、加密套件 `bcrypt`）時，這些套件的底層是用 C 寫的。Docker 為了能在容器內執行它們，就會在背景**自動觸發 Compile（編譯）**，呼叫 GCC 把這些 C 原始碼編譯成 Python 認得的二進位檔案。 

### **2\. 需要節省空間**

### **3\. 保護智慧財產權（IP Protection）**

## Common Practice 

- 不會build到pyc的

![][image141]

---

## Docker build

### **使用Docker部處 (docker build 不是一般的build， 不會變成pyc)**

當使用Docker Deploy時，  
把「Python 環境 \+ 你的程式碼 \+ 點餐單（`.env`） \+ 所有的第三方套件」全部壓縮包裝成一個標準的貨櫃（Docker Image）。**這個把零散檔案組裝成標準貨櫃的過程，就叫做 `docker build`**。 

---

[image139]: ../images/image139.png
[image140]: ../images/image140.png
[image141]: ../images/image141.png
