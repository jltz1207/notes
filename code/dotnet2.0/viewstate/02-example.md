---
title: ViewState（二）：完整走一次 GET 和 postback
aliases: [ViewState example]
tags: [dotnet, web-forms, viewstate]
created: 2026-09-10
related: ["[[01-background]]"]
---

# 第五部分：完整走一次

用最小的例子：一個 Label + 一個 TextBox + 一個 Button。

```html
<form runat="server">
    <asp:Label   ID="lblBalance" runat="server" /> <!-- A -->
    <asp:TextBox ID="txtReason"  runat="server" /> <!-- B -->
    <asp:Button  ID="btnSubmit"  runat="server" Text="送出" OnClick="btnSubmit_Click" />
</form>
```

```csharp
protected void Page_Load(object sender, EventArgs e)
{
    if (!IsPostBack)
        lblBalance.Text = "12.5";
}

protected void btnSubmit_Click(object sender, EventArgs e)
{
    // 這裡讀 lblBalance.Text 和 txtReason.Text
}
```

---
## 底層：同時偷偷記帳

`Label.Text` 這個 property 的實作並不是普通的 field，而是**直接讀寫 ViewState bag**：

```csharp
// System.Web.UI.WebControls.Label 的實際實作（簡化）
public virtual string Text
{
    get 
    { 
        string s = (string)ViewState["Text"];
        return s == null ? string.Empty : s;
    }
    set 
    { 
        ViewState["Text"] = value;   // ← 寫進 ViewState bag
    }
}
```

所以 `lblBalance.Text = "12.5"` 實際等同於：

```csharp
lblBalance.ViewState["Text"] = "12.5";
```

---
## Request 1：使用者第一次開啟頁面（GET）

**Server 端：**

```text
new Page()
  ↓
IsPostBack = false（request 裡沒有 __VIEWSTATE）
  ↓
Page_Load → lblBalance.Text = "12.5"
  ↓
SaveViewState
  → 掃描：哪些屬性被動態改過？
  → 找到：lblBalance.Text = "12.5"
  → 序列化 + Base64
  ↓
Render
```

**送到瀏覽器的 HTML：**

```html
<form method="post" action="Leave.aspx">
  <input type="hidden" name="__VIEWSTATE" value="/wEPDwUJODU0..." />
  <span id="lblBalance">12.5</span>
  <input type="text" name="txtReason" id="txtReason" />
  <input type="submit" name="btnSubmit" value="送出" />
</form>
```

**Server 銷毀 Page 物件。記憶體清空。**

---
## 使用者操作

在 TextBox 打了「發燒」，按下「送出」。

瀏覽器掃描 form，找到三個合格元素：

![span lblBalance 不合格，改走通道 A：和其他 field 一起打包進 __VIEWSTATE；合格送出的有 hidden input __VIEWSTATE、text input txtReason=發燒、submit btnSubmit=送出，POST 到 Leave.aspx](images/viewstate-form-fields.png)

---
## Request 2：Server 收到 POST

**此刻 server 手上只有這三筆資料**，
```text
__VIEWSTATE=/wEPDwUJODU0...     ← hidden input，合格
txtReason=發燒                   ← text input，合格（value 是使用者打的新值）
btnSubmit=送出                   ← 被按下的 submit，合格
```

和一個全新的、空白的 Page 物件。

```text
new Page()
  → lblBalance.Text 現在是 ""（空的，預設值）
  → txtReason.Text 現在是 ""
```

接著 lifecycle 開始跑：

---
### 步驟 1：判斷 IsPostBack

```text
request 裡有 __VIEWSTATE → IsPostBack = true
```

---
### 步驟 2：LoadViewState

```text
取出 __VIEWSTATE 的值
  → Base64 解碼
  → 反序列化
  → 得到：lblBalance.Text = "12.5"
  → 套用：lblBalance.Text = "12.5"   ✅ 恢復了
```

---
### 步驟 3：LoadPostData

```text
掃描 Request.Form 的每一筆
  → "txtReason" = "發燒"
  → 找到 ID 為 txtReason 的控制項
  → 套用：txtReason.Text = "發燒"     ✅ 恢復了
```

---
### 步驟 4：Page_Load

```text
IsPostBack = true → 跳過 if 區塊，不重設 lblBalance
```

（如果這裡忘了寫 `if (!IsPostBack)`，`lblBalance.Text` 會被重設回 "12.5"，剛才 ViewState 的功夫就白費了 —— 這個例子剛好一樣看不出來，但如果是 GridView 就會把使用者的操作洗掉。）

---
### 步驟 5：btnSubmit_Click

```text
lblBalance.Text → "12.5"   （來自通道 A）
txtReason.Text  → "發燒"   （來自通道 B）
```

**兩個值都在，但它們是走不同路徑回來的。**

---
# 第六部分：一句話的判斷法

以後看到任何控制項，問自己：

> **「它 render 出來，是 `<input>` 嗎？」**

| 是 | 否 |
|---|---|
| TextBox、DropDownList、CheckBox、HiddenField | Label、Literal、GridView、Panel |
| 瀏覽器會送 → 通道 B | 瀏覽器不送 → 只能靠 ViewState（通道 A） |

**驗證方法**：在瀏覽器按 F12，或右鍵 → 檢視原始碼，直接看那個控制項變成什麼 tag。有 `name` 屬性就是通道 B。
