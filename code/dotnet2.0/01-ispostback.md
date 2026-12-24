---
title: Page.IsPostBack
aliases: [IsPostBack, postback]
tags: [dotnet, web-forms]
created: 2026-09-10
related: ["[[02-page_load]]"]
---

# Page.IsPostBack
- 是 **read-only property，由 ASP.NET runtime 自己判斷並設定**，你不能寫入它。
```csharp
public bool IsPostBack { get; }   // 只有 getter
```

---
## 它怎麼判斷？

關鍵在一個隱藏欄位。當 Web Forms render 頁面時，只要頁面上有會 postback 的控制項，就會自動塞進 HTML：

```html
<form method="post" action="LeaveApplication.aspx" id="form1">
  <input type="hidden" name="__VIEWSTATE" value="/wEPDwUKLTE2Mj..." />
  <input type="hidden" name="__EVENTTARGET" value="" />
  <input type="hidden" name="__EVENTARGUMENT" value="" />
  ...
</form>
```

使用者按下按鈕 → 整個 form 用 POST 送回**同一個 URL** → runtime 在 request 裡看到 `__VIEWSTATE`（以及 `__EVENTTARGET`）→ 判定「這是同一頁送回來的」→ `IsPostBack = true`。

第一次開頁面是 GET，request 裡沒有這些欄位 → `IsPostBack = false`。

**所以本質上：`IsPostBack` 回答的是「這個 request 是不是這一頁自己送回來的？」**

---
## 兩個常被誤解的點

**1. F5 重新整理不一定是 GET**

如果使用者在 postback 之後按 F5，瀏覽器會問「要重新送出表單嗎？」，按確定就是**再送一次同樣的 POST** → `IsPostBack` 仍然是 `true`，而且會重複執行上一次的 event handler。這就是經典的重複下單問題。標準解法是 Post-Redirect-Get：

```csharp
protected void btnSubmit_Click(object sender, EventArgs e)
{
    int id = LeaveDAL.Insert(...);
    Response.Redirect("~/LeaveDetail.aspx?id=" + id);  // 轉成 GET
}
```

**2. `IsPostBack` 不代表「資料有效」**

它只說明 request 的來源形式，不保證 ViewState 沒被竄改、也不保證使用者有權限。權限檢查要另外做，不能靠 `if (!IsPostBack)` 當防線。