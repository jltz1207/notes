---
title: ViewState（一）：為什麼需要它
aliases: [ViewState background, stateless server]
tags: [dotnet, web-forms, viewstate]
created: 2026-09-10
related: ["[[02-example]]"]
---

我換個方式，從最根本的問題講起，用一個只有兩個控制項的例子。

---
# 第一部分：問題本身

## Server 的記憶是會被清空的

這是理解一切的前提。

每一次 request 結束，ASP.NET 會把整個 Page 物件**銷毀**。下一次 request 來的時候，是一個**全新的 Page 物件**，記憶體裡什麼都沒有。

```text
Request 1 (GET)   → new Page() → 執行 → Render → 銷毀 ❌
                                                        （記憶體清空）
Request 2 (POST)  → new Page() → 執行 → Render → 銷毀 ❌
```

所以 server 在 Request 2 開始的那一刻，**完全不記得** Request 1 發生過什麼事。

---
## 但畫面看起來是連續的

使用者的感受卻是：我在同一個頁面上，按了個按鈕，頁面刷新了一下，我剛才填的東西還在。

這中間的落差，就是 ASP.NET 要想辦法補上的。

---
## 唯一的辦法：問瀏覽器

Server 自己記不住，那狀態只能存在 client 端，隨著下一次 request 一起送回來。

```text
Server → （把狀態塞進 HTML）→ 瀏覽器
瀏覽器 → （POST 時把狀態送回）→ Server
```

**所有的機制都是為了實現這一句話。** 剩下的只是「怎麼塞」的技術細節。

---
# 第二部分：瀏覽器願意送什麼？

這是關鍵限制。Server 不能決定瀏覽器送什麼 —— **瀏覽器有它自己的規則，那是 HTML 標準訂的，跟 ASP.NET 無關。**

---
## 瀏覽器的規則

按下 submit 時，瀏覽器掃描 `<form>` 內的元素，只送符合以下條件的：

1. 是 `<input>`、`<select>`、`<textarea>` 之一
2. 有 `name` 屬性
3. 沒有 disabled

送出的格式是 `name=value`。

---
## 舉例

```html
<form method="post">
  <input type="text" name="txtReason" value="發燒" />
  <span id="lblBalance">12.5</span>
  <p>請填寫理由</p>
  <input type="text" value="測試" />          <!-- 沒有 name -->
</form>
```

按下送出，瀏覽器實際送出的只有一筆：

```text
txtReason=發燒
```

`<span>` 不送（不是 form 元素）、`<p>` 不送、第四個 input 也不送（沒有 name）。

**這是死規則，改不了。**

---
# 第三部分：所以 ASP.NET 分成兩種處理

現在把 Web Forms 的控制項拿來對照這個規則。

---
## 情況一：控制項 render 成 form 元素

```csharp
txtReason.Text = "發燒";
```

render 出來：
```html
<input type="text" name="txtReason" value="發燒" />
```

有 name → 瀏覽器會送 → **不需要額外做任何事**。

Server 在下一次 request 從 `Request.Form["txtReason"]` 就拿得到，直接塞回 `txtReason.Text` 即可。

> 我前面說的「通道 B」，就是指這種：**借用瀏覽器原生的表單提交行為。**

---
## 情況二：控制項 render 成非 form 元素

```csharp
lblBalance.Text = "12.5";
```

render 出來：
```html
<span id="lblBalance">12.5</span>
```

沒有 name，不是 input → **瀏覽器永遠不會送它**。

那 server 下次怎麼知道 `lblBalance` 剛才是 "12.5"？

**沒辦法知道 —— 除非 ASP.NET 自己另外準備一個瀏覽器願意送的欄位，把這件事抄進去。**

於是 ASP.NET 這樣做：

```html
<input type="hidden" name="__VIEWSTATE" value="（lblBalance.Text = 12.5）" />
```

它偷偷加一個 hidden input。hidden input 是 `<input>` 且有 name → 符合瀏覽器規則 → 會被送回來。

> 這就是「通道 A」：**ASP.NET 自建的一個夾帶容器。**

---
# 第四部分：為什麼 ViewState 長得像亂碼

因為要抄的東西不只一項。一個頁面可能有幾十個控制項、上百個屬性要記。

不可能開一百個 hidden input，所以 ASP.NET 把所有要記的東西：

```text
lblBalance.Text = "12.5"
ddlLeaveType.Items = [年假, 病假, 事假]
chkUrgent.Checked = false
ViewState["EmployeeId"] = 12345
```

**Serialize** 成一串二進位，再 **Base64 編碼**成純文字（因為 HTML 屬性不能放任意 byte），塞進那一個 hidden input：
```html
<input type="hidden" name="__VIEWSTATE" value="/wEPDwUJODU0Njk1NDU2D2QWAgIDD2QW..." />
```
- 只把「有被動態改過的屬性」序列化
- 存的是一棵樹

```text
Page
├─ [0] (form)
│   ├─ [0] lblBalance  → { Text: "12.5" }
│   ├─ [1] txtReason   → null（沒改過）
│   └─ [2] btnSubmit   → null
└─ ...
```

那串不是加密，只是編碼。**你可以自己解開來看**：

```javascript
atob(document.getElementById('__VIEWSTATE').value)
```

會看到裡面夾雜著可讀的字串。這也是為什麼不能把敏感資料放進去。

---
