---
title: Harness Engineering 到底是什麼？概念、實戰與爭議
aliases: [harness engineering]
tags: [AI, agent, harness-engineering, context-engineering, prompt-engineering, OpenAI, Anthropic, Codex, Claude]
created: 2026-10-19
related: []
source_audio: Harness Engineering 到底是什么？概念、实战与争议，一次全部讲清楚.mp3
duration: "37:24"
status: draft
---

# Harness Engineering 到底是什麼？概念、實戰與爭議

> 講者：馬克（「用最通俗的語言，講最硬核的技術」）。影片本身有圖表與文章截圖，錄音中只有口述，凡是講者「指着螢幕」的地方，以下都按口述重建。

---
## 引言：為何突然人人都在講 Harness Engineering (00:00)

繼 Prompt Engineering、Context Engineering 之後，AI 圈從今年 2 月開始頻繁出現新名詞 **Harness Engineering**：

| 誰 | 做了甚麼 |
|---|---|
| OpenAI | 發文講如何用 Harness Engineering 在 **5 個月內寫了近 100 萬行代碼** |
| Anthropic | 發文分享如何用精心設計的 Harness 架構驅動 Agent 開發 |
| MartinFowler.com | 開始公開討論 Harness Engineering |
| 反對者 | 認為只是噱頭、換湯不換藥 |

本片要回答三個問題：

1. Harness Engineering 是什麼？
2. 它跟 Prompt Engineering、Context Engineering 是什麼關係？
3. 它是真正的技術突破，還是 AI 圈又一次炒概念？

---
## 前任一：Prompt Engineering (01:05)

- **Prompt**：用戶發給大模型的話。
- **Prompt Engineering**：研究怎麼把這句話說清楚的技術。

| | Prompt | 結果 |
|---|---|---|
| 模糊 | 「幫我的貓起個名字」 | 花花、小白 —— 但你的貓是橘色的，名字與顏色衝突 |
| 精準 | 「幫我的**橘色**小貓起名，**兩個字**，要體現它**活潑愛玩**的性格」 | 橘寶（橘色的大寶貝）、橙豆（橙色的小豆子，蹦蹦跳跳體現活潑） |

模型答錯的原因：Prompt 裏沒有給足資訊。問題出在 Prompt，解法也在 Prompt —— 學會更精準地表達需求。

**現況**：Prompt Engineering 已很少被單獨提起，因為：

1. 門檻太低；
2. 模型本身變強，很多時候不必在 Prompt 上反覆調整也能答得不錯。

---
## 前任二：Context Engineering (02:56)

延續小貓例子：拿到名字後追問「那**它**平時吃什麼好？」—— 此時發給模型的不只這句 Prompt，還有**之前的對話歷史**，模型才知道「它」指甚麼。

- **Context**：大模型接收到的**所有**資訊，包括 Prompt、對話歷史、工具列表、Skill 列表等。
- **關鍵限制**：Context 有**容量上限**，不能無止境往裏塞 → 需要精心設計放甚麼。
- **Context Engineering**：設計 Context 內容的技術。

常見手法：

| 手法 | 說明 |
|---|---|
| 上下文壓縮（context compression） | 對話歷史超過某個預設閾值時，把舊對話總結，避免 Context 過多影響回答效果 |
| 動態檢索外部資料 | 需要時才把外部資料拉進 Context |
| 漸進式披露（progressive disclosure） | 逐步、按需地揭示資訊 |

但大家發現 Context Engineering 的效果有上限，為了進一步榨取模型潛力，於是引出 Harness Engineering。

---
## Harness 是什麼 (04:46)

### 字面意思：馬具

**Harness** 本意是**馬具** —— 套在馬身上用來控制馬的裝備，例如韁繩、頭套。馬很強大，但必須借馬具限制牠的活動，才能為人所用。

| 類比 | AI 領域 |
|---|---|
| 馬 | 大模型（例如 GPT、Opus 等頂級模型，能力極強） |
| 脫韁野馬 | 不加干預、任由模型自由發揮 → 思維發散、嚴重幻覺、無法穩定給出想要的結果 |
| 馬具 | **Harness**：Agent 裏用來控制和駕馭大模型的系統 |

---
### 公式

```text
Harness = Agent − Model
```

即：一個完整的 Agent 減去其中的大模型，剩下的**全部**都是 Harness —— 只要不是模型，就是 Harness。

> ⚠️ Harness Engineering 是非常新的概念，業界尚無嚴格定義；這條公式只是目前多數人認可的說法，不是學術定義。

---
### 例子：Claude Code

在 Claude Code 中，所有不屬於 Claude 模型的部分都是 Harness，例如：

- 寫在 `CLAUDE.md` 裏、模型要遵循的規則
- Claude Code 可以使用的工具
- 定時調度機制

（講者強調只是舉三例，Harness 涵蓋範圍很廣。）

---
### Harness Engineering 的定義

**Harness Engineering**：專門研究如何構建與設計 Harness 的技術 —— 「除了大模型本身不研究，別的什麼都研究」。它不再只盯着輸入模型的提示詞或上下文，而是站在系統層面，研究怎麼給大模型設計一套可以穩定運行的系統。

---
## 三者關係：層層遞進、範圍向外擴展 (07:41)

```mermaid
flowchart LR
    subgraph H["Harness Engineering<br>怎麼搭系統"]
        subgraph C["Context Engineering<br>怎麼給資訊"]
            P["Prompt Engineering<br>怎麼問問題"]
        end
    end
```

- 三者是包含關係，不是取代：prompt 在 context 裡面，context 又在 harness 裡面。

| | 研究甚麼 | 具體內容 |
|---|---|---|
| Prompt Engineering | **怎麼問問題** | 組織 Prompt，把話說得更清楚準確，讓模型理解真實意圖 |
| Context Engineering | **怎麼給資訊** | 在最合適的時機把最合適的內容放進 Context（Prompt、工具列表、對話歷史等） |
| Harness Engineering | **怎麼搭系統** | 圍繞大模型搭建完整可靠的 Agent；覆蓋模型以外的一切，例如權限管控、工具管理 |

---
## OpenAI 的實戰 (09:04)

因概念太新、業界未有公認體系，講者選擇直接看大廠怎麼做。

---
### 實驗背景

2025 年 8 月，OpenAI 內部啟動實驗：**用 AI 從零寫一個真實軟件產品，工程師不准手寫一行代碼**。

| 項目 | 數據 |
|---|---|
| AI 生成的內容 | 業務邏輯、測試、CI 配置、文檔、內部工具 —— 全部 |
| 代碼規模 | 近 **100 萬行** |
| 性質 | 不是玩具，是線上運行、有真實用戶的**生產系統** |
| 耗時 | 約 **5 個月** |
| 團隊 | 起初 **3 人**，後來擴至 **7 人** |
| 效率 | 約為純人工的 **10 倍** |

實驗初期並不順利：Agent 經常走錯方向，甚至重複犯同一個錯。原因**不是模型不夠聰明，而是 Harness 沒搭好**。OpenAI 因此做了大量優化並寫成文章。

講者把原文的優化點自行分成三類（強調是個人分類，方便理解）：

```mermaid
flowchart LR
    A["上下文管理<br>讓 Agent 拿到足夠資訊"] --> B["驗證與反饋<br>讓 Agent 自己驗證成果"] --> C["技術債清理<br>防止代碼庫腐化"]
```

- 順序由左到右：先讓 agent 拿到資訊，再讓它自己驗證，最後處理累積下來的壞模式。

---
### 一、上下文管理 (10:48)

目標：讓 Agent 獲取足夠資訊。類比新入職工程師 —— 不知道模組劃分、代碼規範、過往技術決策，就無法開工。

**初版做法**：把所有項目規範塞進一個超大的 `AGENTS.md`，隨用戶問題一併發給模型。結果失敗，兩大原因：

| 問題 | 說明 |
|---|---|
| 內容太多，效果變差 | 像入職第一天 HR 砸給你一本巨厚員工手冊；模型只抓到碎片，關鍵內容淹沒在廢話裏 |
| 文件逐步腐化 | 項目不斷演進但文件沒人更新，變成過時資訊垃圾堆；亂到人都懶得整理，Agent 更無法判斷哪些仍有效 |

**改進做法**：

1. **`AGENTS.md` 壓到約 100 行**，只是一個**目錄**，沒有太多實質內容；
2. 相關文檔和目錄放在 `AGENTS.md` 旁邊，**用到哪塊再給 Agent 看哪塊**（影片中有示意的文件結構，錄音無法呈現）。

**另一個問題**：很多重要資訊不在代碼倉庫裏 —— 散落在 Slack 聊天記錄、Google Doc，甚至只存在於老員工腦中。對 Agent 而言，**倉庫外的一切等同不存在**。

**解法**：強制把所有重要決策和約定**搬進代碼倉庫**，讓倉庫成為**唯一事實來源**（single source of truth）。

---
### 二、驗證與反饋 (13:22)

目標：Agent 寫完代碼後能自行驗證成果是否正確，否則無法保證準確率。做法是給 Codex 配齊**工具和 Skill**，讓它在任務中隨時驗證輸出。

| 驗證對象 | 做法 |
|---|---|
| UI | 把 **Chrome DevTools** 接入 Codex 運行環境 → Codex 可自行截圖、查看 DOM 結構、模擬用戶操作，驗證 UI 是否符合要求；有問題原地修復，無需人介入 |
| 運行狀態 | 接入完整的**可觀測性（observability）工具棧** → 讀日誌、讀指標，必要時追蹤運行鏈路排查問題 |
| 隔離性 | 每個任務跑在**完全隔離的環境**，有獨立日誌和指標，任務結束後自動銷毀，確保日誌與輸出準確 |
| 性能 | 因此可讓 Codex 做**可量化的性能調優**，例如「服務啟動時間不得超過 **800 毫秒**」 |

**架構規範**：除了實現產品需求，代碼本身還要符合架構規範。OpenAI 把系統分層並規定嚴格依賴方向：

```mermaid
flowchart TB
    UI --> Runtime --> Service --> Repo --> Config --> Types
```

- 每一層**只能依賴它下面的層**，不能反向（例如 Repo 依賴 UI 絕不允許）。
- 最底層 Types [VERIFY] —— 錄音聽作「Pypes」，按上下文推斷為 Types，未能在網上確認原文。
- 用 **Linter 和測試**守住規範，形成無人介入的自動閉環：

```mermaid
flowchart LR
    A["Agent 生成代碼"] --> B["Linter / 測試檢查"]
    B -->|"不合規"| C["報錯資訊發回 Agent"]
    C --> D["Agent 按報錯修改"]
    D --> B
    B -->|"全部規則與測試通過"| E["得到符合架構要求的代碼"]
```

- 不合規時會自己繞回去修改，整個 loop 不需要人介入。
- 能不能閉環，取決於 Linter 和測試能不能給出清楚的報錯。

---
### 三、技術債清理 (15:44)

Agent 大規模生成代碼時，不可避免引入糟糕模式：重複代碼、偏離架構規範的寫法、不一致的命名。累積下去會令代碼庫一團糟。

OpenAI 的解法是對技術債做「**垃圾回收**」（garbage collection）：

| 對象 | 做法 |
|---|---|
| 代碼 | 後台 Codex 任務**定期掃描整個代碼庫**，找出偏離規範之處，自動修改並提交 |
| 文檔 | 後台任務**定期掃描整個文檔庫**，找出過時、與實際代碼對不上的文檔，自動提交修復 |

---
### OpenAI 文章的兩個核心觀點 (16:38)

這根本不像在寫代碼，而是在**給 AI 構建幹活的環境**：人負責定方向、搭框架，具體幹活全交給 AI。

1. **Humans Steer, Agents Execute** —— 人類掌舵，Agent 幹活。

   | 以前 | 現在 |
   |---|---|
   | 工程師親自一行行寫代碼、自己查報錯、自己跑測試 | 人定方向、給上下文、制定規則、在關鍵處做判斷；重複瑣碎的開發交給 Agent 在 Harness 裏跑 |

2. **軟件工程師的新職責** —— 人不再手寫代碼，但軟件工程沒有消失，而是變成完全不同的形態：核心職責變成**為 Agent 搭建穩定可靠的系統與支撐框架**，盡可能提高代碼產出效率。

結論：Harness Engineering 不只是寫好 Prompt 或管理上下文，而是在**重塑整個軟件工程的開發流程**。

> 講者說明自己對原文做了提煉和簡化，強烈建議有興趣的人讀原文。

---
## Anthropic 的實戰 (18:45)

兩篇相關文章：

| 發表時間 | 標題 | 內容 |
|---|---|---|
| 去年 11 月 | *Effective Harnesses for Long-Running Agents* | 如何配置環境，讓 Agent 長時間自主運行 |
| 今年 3 月 | *Harness Design for Long-Running Application Development* | 第一篇的續集；進一步優化 Harness 架構，處理更多類型任務、效果更好 |

兩篇最核心的就兩點：**任務規劃**與**質量評估**。

---
### 一、任務規劃 (19:28)

**實驗**：直接讓 Agent 執行「克隆 Claude.ai」（Claude 的聊天界面，與 ChatGPT 同類）。看似只是聊天界面，背後功能很多，一口氣做完幾乎不可能。

**失敗模式**（工作量太大 → Agent 急於求成）：

```mermaid
flowchart TB
    A["Agent 想一口氣做完所有功能"] --> B["做到一半上下文滿了<br>留下爛攤子"]
    B --> C["下一個 Agent 接手<br>不知道前面發生了什麼，只能猜"]
    C --> D["部分功能只做了一半，但它不知道<br>粗略一看以為已完成"]
    D --> E["直接宣布完工，草草收工"]
```

**第一篇的解法：Initializer Agent** —— 初始化執行環境：

- 拆解用戶需求（**最核心**：拆成一份詳細的功能列表）
- 編寫啟動腳本
- 添加進度文件

之後幹活的 Agent 拿着功能列表**一個功能點一個功能點地做，做完一個標記一個**，穩紮穩打，可靠性大幅提高。

**第二篇的演進：Planner Agent** —— 把 Initializer 最核心的「拆解需求」單獨抽出，成為新 Agent **Planner**：把用戶一句模糊的需求擴展成完整清晰的功能列表，後續 Agent 寫代碼時不必對着需求猜。

---
### 二、質量評估 (21:38)

合理流程：生成代碼 → 評估質量 → 不行就把問題列表發回 Agent 修改。三種評估方案的演變：

| 方案 | 做法 | 結果 |
|---|---|---|
| 1. 人工評估 | 人來評 | 效率太低；能交給 AI 的就交給 AI |
| 2. Agent 自評 | 自己評估自己，有問題就修、修完再評，直到合格 | **不好用**：「王婆賣瓜，自賣自誇」—— 對自己的產出天然有濾鏡，明顯的 bug 也視而不見，給自己打高分就收工 |
| 3. **獨立評估 Agent** | 專門的 Agent 負責評估 | ✅ 最終方案：獨立第三方沒理由護短，評估更客觀；還可**單獨優化、訓練**這個評估 Agent |

即把**生成代碼**和**質量評估**拆給兩個 Agent：

- **Generator**：負責生成代碼
- **Evaluator**：負責質量評估

---
### 三個 Agent 的協作流程 (23:31)

```mermaid
sequenceDiagram
    participant P as Planner
    participant G as Generator
    participant E as Evaluator
    P->>G: 把用戶需求拆成功能列表
    loop 每個功能點
        Note over G,E: 協商交付標準（做到什麼程度才算完成）
        loop 直到 Evaluator 確認
            G->>E: 提出交付標準
            E-->>G: 修改意見
        end
        Note over G,E: 實現與評估
        loop 直到評估通過
            G->>E: 提交實現結果
            E-->>G: 評估反饋（不通過則 Generator 改代碼）
        end
    end
```

- 有兩個內層 loop：先談好「怎樣才算完成」，再反覆修改到通過。
- Generator 不評估自己的成果，由另一個 agent 負責。

---
### Solo 對比 Full Harness (24:51)

- **Full Harness 方案**：Planner + Generator + Evaluator 三 Agent。
- **Solo 方案**：只靠一個 Generator 獨立完成所有需求的傳統單 Agent 模式。

測試任務：做一個**遊戲製作工具**。

| | Solo | Full Harness |
|---|---|---|
| 效果 | 佈局不合理、產品邏輯難以理解、Bug 到處都是，基本無法用 | 佈局與產品邏輯都達到可用水準；仍有問題，但明顯好得多 |
| 耗時 | **20 分鐘** | **6 小時** |
| 花費 | **9 美元** | **200 美元** |

精雕細琢有代價 —— 就像考 60 分可能只需複習三天，想考 90 分可能得複習一個月。

---
### 模型變強後的簡化 (26:20)

- 原流程中「Generator **每次只選一個功能點**，做完再做下一個」是 Anthropic **在提示詞裏強制**的；否則 Generator 會急於求成，留下爛攤子。
- **Opus 4.6** 發佈後不太需要這個約束，Anthropic 把這部分去掉：
  - Generator 一次拿走**所有**功能點，自己決定先做哪個、後做哪個，穩步推進；
  - Evaluator 直接評估**最終產出**，不再分功能點評估。

（下一章會再提到這點。）

---
## 爭議（一）：這個詞是怎麼火起來的 (27:22)

### 「Harness」並非新詞

一般指**為支持某個功能而做的一套框架**：

| 例子 | 領域 | 意思 |
|---|---|---|
| Test Harness | 傳統軟件測試 | 支持測試代碼運行的框架（測試運行器、測試環境等） |
| LM Evaluation Harness | AI（開源項目） | 支持模型效果評估的框架 |
| *Effective Harnesses for Long-Running Agents* | Anthropic 去年 11 月文章 | 支持 Agent 長時間運行的框架 |

這個詞一直有人在用，沒人覺得需要大吹特吹。重點不在 Harness，而在 **Harness + Engineering** 這個組合，這是最近才出現的。

---
### 時間線

```mermaid
timeline
    2月5日 : Mitchell Hashimoto 發表 My AI Adoption Journey，隨口命名 Harness Engineering
    2月11日 : OpenAI 發表 Harness Engineering 文章，真正引爆概念
    2月17日 : MartinFowler.com 發表 Harness Engineering - first thoughts
    3月10日 : LangChain 發表 The Anatomy of an Agent Harness，給出 Agent = Model + Harness
    3月24日 : Anthropic 發表 Planner / Generator / Evaluator 架構文章
```

- 從命名到各家都發文只花了不到兩個月，引爆點是 2 月 11 日 OpenAI 的文章。

| 日期 | 事件 | 要點 |
|---|---|---|
| 2 月 5 日 | **Mitchell Hashimoto**（HashiCorp 聯合創辦人，Terraform、Vagrant 作者；很多大公司的底層工具出自他手）發表博客 *My AI Adoption Journey* | 原話大意：不知道業界有沒有公認叫法，姑且叫 Harness Engineering；核心理念是**只要 Agent 犯了錯，就去改造系統，讓它絕不再犯同樣的錯**；有更好的詞隨時改口。起點非常樸素、甚至隨意。此文討論熱度其實不高 |
| 2 月 11 日 | OpenAI 發表 Harness Engineering 文章 | 資訊量極大，迅速引起巨大反響，多數人認為是它**真正引爆**了概念 |
| 2 月 17 日 | MartinFowler.com 發表 *Harness Engineering – first thoughts*，作者是 Thoughtworks 資深工程師 Birgitta Böckeler | 讀完 OpenAI 文章的第一反應。點出細節：OpenAI 文章**標題**有 Harness Engineering，但**正文只提過一次 Harness**；作者因此推測 OpenAI 可能受 Hashimoto 啟發，事後才把這個詞放進標題（只是猜測） |
| 3 月 10 日 | LangChain 發表 *The Anatomy of an Agent Harness* | 首次明確給出公式 **Agent = Model + Harness**，與前文 Harness = Agent − Model 本質相同。公式一出，概念定調 |
| 3 月 24 日 | Anthropic 發表 Harness 設計文章 | 提出 Planner / Generator / Evaluator 經典架構。Anthropic 自己很克制，通篇只用「Harness」，沒硬套 Harness Engineering；但 AI 圈心照不宣地把它當成 Harness Engineering 的**教科書案例** |

就這樣一傳十、十傳百，Harness Engineering 從一個私人說法變成人人都在用的詞。

---
## 爭議（二）：是不是新瓶裝舊酒 (31:48)

復盤這段歷史會發現：**Harness Engineering 用到的技術，沒有一個是新的** —— Linter 代碼檢查、任務拆解規劃、質量評估機制，早就存在，很多觀眾甚至本身就在做。

Harness Engineering 真正做的，是把這些技術**重新組織、統一放到一個新詞下面** —— 提供的是一套**新的系統思維架構**，而不是發明一批顛覆性新技術。

批評者的兩個攻擊點：

1. **沒有新東西**：全是新瓶裝舊酒，特意造新詞到處宣傳就是噱頭。
2. **遲早被淘汰**（更紮心）：隨着模型能力持續提升，今天必不可少的 Harness 設計，未來很可能被模型能力本身逐步吸收，最終不再需要。

---
## 模型越強，Harness 越少 (33:07)

這種擔憂在 Anthropic 自己的文章裏就有據可循。兩個例子：

| 問題 | 原本的 Harness 解法 | 模型變強後 |
|---|---|---|
| **上下文焦慮**（context anxiety）：Sonnet 4.5 的問題 —— 上下文過長時模型急於結束任務，用更少 Token 交付，影響最終質量 | **上下文重置**（context reset） | 升級到 **Opus 4.5** 後現象大幅緩解，沒有明顯上下文焦慮，不太需要這方面的 Harness |
| **長任務執行效果差** | 在提示詞裏強制 Generator 每次只選一個功能點，逐個執行 | **Opus 4.6** 全局統籌能力夠強，一次拿走所有功能點自行安排，不再需要強制分步執行 |

趨勢：**模型越強，所需的 Harness 越少** —— 模型能力的提升正一點點吃掉 Harness Engineering 的生存空間。

但講者補充，為嚴謹起見：

- **Anthropic 官方並沒有這麼悲觀**：他們認為模型變強後 Harness 形態會跟着進化，以解鎖更複雜的任務 —— **Harness 只會變形，不會消失**。
- **講者的大膽推演**：若未來模型強到離譜，並不是說連讀寫文件、聯網搜索這類基礎工具都不需要，而是**只要配上最基礎的 Harness，模型自己就能搞定剩下 99% 的問題**。屆時 Harness Engineering 可能不再是需要專門鑽研的技術，而**退化成單純的環境接口、底層基礎設施**。講者認為這發生的概率恐怕不低。

---
## 講者結論：不是噱頭，但也不是終局 (35:35)

（講者聲明是個人看法，僅供參考。）

| 判斷 | 理由 |
|---|---|
| **不是噱頭** | 已實實在在帶來效果：OpenAI 和 Anthropic 都用它把 Agent 的**穩定性、自動化程度和生產力**往前推了一大步，這些是可驗證的工程成果。即使用的是老技術 —— 工程領域真正的進步往往不在發明新技術，而在於有沒有**統一框架**把零散能力組織起來，變成可系統設計、可持續優化的工程方法；Harness Engineering 的意義恰恰在此 |
| **大概率不是終局** | 模型繼續變強，今天用來**約束、糾正、兜底**模型的系統設計，很可能被模型自身逐步吸收；很多 Harness 會不再需要，這個詞也可能淡出視野 |

**定位：過渡期的關鍵技術** —— 可能不是未來的終局答案，但是**當下最現實的答案**。因為今天模型依然會犯錯、依然有幻覺、依然會在複雜任務中偏離軌道。**誰能把 Harness 搭得更穩，誰就能更早把 AI 能力轉化為真正的生產力。**
