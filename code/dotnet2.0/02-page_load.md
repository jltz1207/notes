---
title: Page_Load
aliases: [Page_Load]
tags: [dotnet, web-forms, lifecycle]
created: 2026-09-10
related: ["[[01-ispostback]]"]
---

# Page_Load
**核心規則：每一次對該 .aspx 的 HTTP request，`Page_Load` 都會跑一次。** 沒有例外 —— 差別只在 `IsPostBack` 是 `true` 還是 `false`。

---
**會 trigger 的情況**

| 觸發來源 | IsPostBack |
|---|---|
| 使用者第一次開頁面（GET） | `false` |
| 按 F5 / 重新整理（重送 GET） | `false` |
| `Response.Redirect()` 導向過來 | `false` |
| 從其他頁面用 hyperlink 點進來 | `false` |
| 按 Button / LinkButton / ImageButton | `true` |
| DropDownList、CheckBox 設了 `AutoPostBack="true"` 後改值 | `true` |
| GridView 換頁、排序、進入編輯列 | `true` |
| JavaScript 呼叫 `__doPostBack()` | `true` |
| UpdatePanel 的 partial postback（AJAX） | `true` |
| `Server.Transfer()` 到這一頁 | `false`（新頁面的 lifecycle 重跑） |

---
**不會 trigger 的情況**

- 純 client-side 的 JS 操作（沒有 postback）
- CSS / 圖片 / .js 這類 static file 的 request
- 呼叫 ASMX、WCF、Web API、`.ashx` handler
- Page 上的 control 設了 `EnableViewState="false"` —— 這跟 postback 無關，不影響 `Page_Load`

---
## **兩個容易踩的坑**

**1. UpdatePanel 不是「不跑 server code」**

很多人以為 AJAX partial postback 比較輕。實際上完整的 page lifecycle 照跑，只是 render 的結果只回傳 UpdatePanel 內的 HTML。所以 `Page_Load` 裡若有慢查詢，AJAX 一樣慢。要判斷是不是 async postback：

```csharp
ScriptManager sm = ScriptManager.GetCurrent(this);
if (sm != null && sm.IsInAsyncPostBack)
{
    // 只在 partial postback 時做的事
}
```

---
**2. `Page_Load` 比 control event 早跑**

順序是 `Page_Load` → `btnSubmit_Click`。這代表你在 `Page_Load` 裡看到的控制項值，是使用者送出的**新值**（ViewState + postback data 已經還原完），但此時 Click handler 還沒動作。

實務上最常見的 bug 是這樣：

```csharp
protected void Page_Load(object sender, EventArgs e)
{
    BindGrid();   // 忘了包 !IsPostBack
}

protected void btnDelete_Click(object sender, EventArgs e)
{
    // gvList.SelectedIndex 已經被上面的 BindGrid() 重設成 -1
}
```