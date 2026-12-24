---
title: 按下送出按鈕的完整流程
aliases: [button click flow, postback sequence]
tags: [dotnet, web-forms, lifecycle]
created: 2026-09-10
related: ["[[01-lifecycle]]"]
---

# 按下送出按鈕的完整流程

```mermaid
sequenceDiagram
    autonumber
    participant U as 使用者瀏覽器
    participant S as Server
    participant DB as 資料庫

    rect rgb(230, 245, 255)
    note over U,DB: Request 1 — 首次載入 GET
    U->>S: GET Leave.aspx
    S->>S: new Page 物件
    S->>S: IsPostBack = false
    S->>S: Page_Load → initializeVariables
    S->>DB: 查詢假期餘額
    DB-->>S: 12.5
    S->>S: initializeControls<br/>lblBalance.Text = "12.5"
    note right of S: 寫入 StateBag<br/>isDirty = true
    S->>S: SaveViewState<br/>序列化 → Base64
    S-->>U: HTML + __VIEWSTATE
    S->>S: ❌ Page 銷毀，記憶體清空
    end

    rect rgb(255, 250, 230)
    note over U: 使用者在 TextBox 輸入「發燒」
    note over U: 值只存在瀏覽器<br/>Server 完全不知情
    end

    rect rgb(255, 235, 235)
    note over U,DB: Request 2 — Postback POST
    U->>S: POST<br/>__VIEWSTATE + txtReason + btnSubmit
    S->>S: new Page 物件（全新、空白）
    S->>S: IsPostBack = true
    S->>S: LoadViewState<br/>→ lblBalance.Text = "12.5" ✅
    S->>S: LoadPostData<br/>→ txtReason.Text = "發燒" ✅
    S->>S: Page_Load（跳過 if 區塊）
    S->>S: btnSubmit_Click<br/>兩個值都讀得到
    S->>DB: INSERT 請假紀錄
    S->>S: SaveViewState（打包給下一次）
    S-->>U: 新的 HTML
    end
```

- 兩次 request 用的是**不同的** Page 物件：Request 1 結束就銷毀，Request 2 從空白開始。
- 兩個值走不同的路回來：`lblBalance` 靠 `LoadViewState`，`txtReason` 靠 `LoadPostData`。
- 兩者都在 `Page_Load` 和 `btnSubmit_Click` 之前還原，所以 event handler 裡讀得到。
