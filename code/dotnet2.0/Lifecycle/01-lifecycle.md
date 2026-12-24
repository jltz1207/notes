---
title: ASP.NET Web Forms — Page Lifecycle 與 ViewState 全流程
aliases: [page lifecycle, ViewState flow]
tags: [dotnet, web-forms, lifecycle, viewstate]
created: 2026-09-10
related: ["[[02-button-click-flow]]"]
---

# ASP.NET Web Forms — Page Lifecycle 與 ViewState 全流程

## 1. 完整 Lifecycle 流程圖

```mermaid
flowchart TD
    START(["HTTP Request 進入"]) --> NEWPAGE["new Page 物件<br/>所有控制項為預設值"]

    NEWPAGE --> PREINIT["PreInit<br/>換 MasterPage / Theme"]
    PREINIT --> INIT["Init<br/>建立控制項樹<br/>動態控制項必須在此建立"]
    INIT --> INITC["InitComplete"]

    INITC --> TRACK{{"TrackViewState 開啟<br/>此後屬性變更才記入 ViewState"}}

    TRACK --> ISPB{"IsPostBack ?"}

    ISPB -->|"false 首次 GET"| PRELOAD
    ISPB -->|"true POST"| LVS

    LVS["LoadViewState<br/>解開 __VIEWSTATE<br/>還原 Label / Items / 手動存的值"]
    LVS --> LPD["LoadPostData<br/>讀 Request.Form<br/>還原 TextBox / DropDown 選中值"]
    LPD --> PRELOAD

    PRELOAD["PreLoad"] --> LOAD["Page_Load<br/>控制項狀態已完整還原"]

    LOAD --> IFPB{"if !IsPostBack ?"}
    IFPB -->|true| IV["initializeVariables<br/>讀 Session / QueryString<br/>載入資料"]
    IV --> IC["initializeControls<br/>DataBind / 權限 / 預設值"]
    IC --> AFTERLOAD
    IFPB -->|false| AFTERLOAD

    AFTERLOAD{"有事件要觸發 ?"}
    AFTERLOAD -->|"postback"| CHANGED["RaisePostDataChangedEvent<br/>SelectedIndexChanged 等"]
    CHANGED --> CLICK["RaisePostBackEvent<br/>btnSubmit_Click"]
    CLICK --> LOADC
    AFTERLOAD -->|"首次載入"| LOADC

    LOADC["LoadComplete"] --> PRERENDER["PreRender<br/>最後修改 UI 的機會"]
    PRERENDER --> PRC["PreRenderComplete"]
    PRC --> SVS["SaveViewState<br/>序列化 dirty 屬性<br/>→ Base64 → __VIEWSTATE"]
    SVS --> RENDER["Render<br/>產生 HTML"]
    RENDER --> UNLOAD["Unload<br/>Page 物件銷毀"]
    UNLOAD --> END(["回應送出<br/>Server 記憶體清空"])

    style TRACK fill:#fff3cd,stroke:#856404
    style LOAD fill:#d4edda,stroke:#155724
    style LVS fill:#cce5ff,stroke:#004085
    style LPD fill:#f8d7da,stroke:#721c24
    style SVS fill:#cce5ff,stroke:#004085
```

- 首次 GET 和 postback 只在兩個地方分岔：`LoadViewState` / `LoadPostData` 只有 postback 會跑，`initializeVariables` / `initializeControls` 只有首次會跑。
- 狀態在 `Page_Load` 之前就還原，button 事件在 `Page_Load` 之後才觸發。
- 最後一定會 Unload，Page 物件每次都銷毀。

---
## 2. 兩條通道：狀態怎麼回到 Server

```mermaid
flowchart LR
    subgraph BROWSER["瀏覽器端 HTML"]
        SPAN["span id=lblBalance<br/>12.5<br/>❌ 沒有 name"]
        HID["input hidden<br/>name=__VIEWSTATE<br/>✅ 有 name"]
        TXT["input text<br/>name=txtReason<br/>✅ 有 name"]
        BTN["input submit<br/>name=btnSubmit<br/>✅ 有 name"]
    end

    SPAN -.->|"值被抄進去"| HID

    HID ==>|"通道 A"| POST
    TXT ==>|"通道 B"| POST
    BTN ==>|"通道 B"| POST
    SPAN -.->|"本體永不提交"| X((✖))

    POST["POST body<br/>__VIEWSTATE=...<br/>txtReason=發燒<br/>btnSubmit=送出"]

    POST --> A["LoadViewState<br/>解開 __VIEWSTATE"]
    POST --> B["LoadPostData<br/>讀 Request.Form"]

    A --> R1["lblBalance.Text = 12.5"]
    B --> R2["txtReason.Text = 發燒"]

    style HID fill:#cce5ff,stroke:#004085
    style TXT fill:#f8d7da,stroke:#721c24
    style BTN fill:#f8d7da,stroke:#721c24
    style SPAN fill:#e2e3e5,stroke:#383d41
    style X fill:#fff,stroke:#dc3545
```

**判斷法**：render 出來的 tag 有沒有 `name` 屬性。
有 → 瀏覽器原生會送（通道 B）。沒有 → 只能靠 ViewState 夾帶（通道 A）。

---
## 3. "12.5" 這個值的完整旅程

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

**核心**：`"12.5"` 從未留在 Server。它被寄放在使用者瀏覽器，由使用者每次帶回來。

---
## 4. Dirty Tracking — 為什麼 markup 寫死的不進 ViewState

```mermaid
flowchart TD
    P1["解析 .aspx markup<br/>Text='請假申請'"] --> SB1["寫入 StateBag"]
    SB1 --> D1["isDirty = false<br/>❌ 不會被序列化"]

    D1 --> LINE{{"═══ Init 結束 ═══<br/>TrackViewState 開啟"}}

    LINE --> P2["Page_Load<br/>lblBalance.Text = '12.5'"]
    P2 --> SB2["寫入 StateBag"]
    SB2 --> D2["isDirty = true<br/>✅ 會被序列化"]

    D2 --> SAVE["SaveViewState<br/>只撈 isDirty = true 的項目"]
    SAVE --> OUT["__VIEWSTATE 只包含<br/>lblBalance.Text"]

    style LINE fill:#fff3cd,stroke:#856404,stroke-width:3px
    style D1 fill:#e2e3e5
    style D2 fill:#d4edda
```

不是有規則「排除 markup 屬性」，而是**它寫入的時機太早**，那時 tracking 開關還沒打開。

---
## 5. 序列化到傳輸的分層

```mermaid
flowchart TD
    O["記憶體物件<br/>lblBalance.Text = '12.5'<br/>ddl.Items = [年假, 病假]"]
    O -->|"ObjectStateFormatter<br/>二進位序列化，非 JSON"| BY["byte 陣列<br/>含 type marker"]
    BY -->|"HMAC 簽章"| MAC["byte 陣列 + MAC<br/>防竄改，不防偷看"]
    MAC -->|"Base64 編碼<br/>體積 +33%"| B64["/wEPDwUJODU0Njk1..."]
    B64 -->|"塞進 HTML 屬性"| HTML["input type=hidden<br/>name=__VIEWSTATE"]
    HTML -->|"HTTP POST"| SRV["Server 反向執行<br/>解碼 → 驗簽 → 反序列化"]

    style O fill:#d4edda
    style B64 fill:#cce5ff
    style SRV fill:#f8d7da
```

**序列化** 解決「物件 → byte」；**Base64** 解決「byte → 可放進文字環境的字元」。兩個不同層次。

---
## 6. 速查表

### 程式碼該放哪個階段

| 需求 | 階段 |
|---|---|
| 換 MasterPage / Theme | `PreInit` |
| 建立動態控制項 | `Init` |
| 一般初始化、DataBind | `Load` + `if (!IsPostBack)` |
| 處理按鈕動作 | 該按鈕的 event handler |
| 依事件結果統一更新 UI | `PreRender` |

---
### 各階段讀得到什麼

| 階段 | ViewState | 控制項值 |
|---|---|---|
| `PreInit` / `Init` | ❌ null | ❌ 空 |
| `Load` | ✅ | ✅ |
| Event handler | ✅ | ✅ |
| `PreRender` | ✅ | ✅ |

---
### 控制項走哪條通道

| 控制項 | render 成 | 通道 | 關掉 ViewState 的後果 |
|---|---|---|---|
| `Label` / `Literal` | `<span>` | A | 值消失 |
| `GridView` | `<table>` | A | 排序/換頁/SelectedIndex 全失效 |
| `TextBox` | `<input text>` | B | 不受影響 |
| `HiddenField` | `<input hidden>` | B | 不受影響 |
| `DropDownList` | `<select>` | A + B | Items 消失 → SelectedValue 對不上 |
| `CheckBox` | `<input checkbox>` | A + B | 無法區分「沒勾」與「控制項不存在」 |

---
## 7. 三個最常見的 bug

```mermaid
flowchart TD
    B1["Page_Load 忘了 if !IsPostBack"] --> E1["DataBind 洗掉使用者輸入<br/>SelectedIndex 重設為 -1<br/>刪除按鈕永遠刪不到東西"]

    B2["動態控制項建在 Page_Load"] --> E2["Failed to load viewstate<br/>控制項樹對不上位置索引"]

    B3["Event handler 直接用 class field"] --> E3["拿到 0 或 null<br/>每次 request 都是新 instance<br/>應改讀 ViewState"]

    style E1 fill:#f8d7da
    style E2 fill:#f8d7da
    style E3 fill:#f8d7da
```

- 三個 bug 的共同原因：忘了每次 request 都是全新的 Page 物件。