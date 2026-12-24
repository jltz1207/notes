---
title: 1000+ 小時使用 Claude 的心得：從新手到高手的六個等級
aliases: [1000+ hours of Learning Claude, Claude 六個等級]
tags: [AI, Claude, Claude-Code, productivity, skills, agents, automation]
created: 2026-10-19
related: ["[[claude2.0]]"]
source_audio: 1000+ hours of Learning Claude in 15 Minutes (Beginner to Pro).mp3
duration: "14:57"
status: draft
---

# 1000+ 小時使用 Claude 的心得：從新手到高手的六個等級

> 講者自稱用了 Claude 超過 1,000 小時，每天用來建工具、跑 workflow，甚至用來創辦百萬美元級的公司。本片把 Claude 用戶分成六個等級，每級給出做法和 pro tip。

---
## 六個等級總覽 (00:00)

```mermaid
flowchart LR
    L1["Level 1<br>Amateur<br>當 Google 用"] --> L2["Level 2<br>Regular<br>用 Projects 做工作區"]
    L2 --> L3["Level 3<br>Integrator<br>接上日常工具"]
    L3 --> L4["Level 4<br>Operator<br>human in the loop"]
    L4 --> L5["Level 5<br>Builder<br>用 Claude Code 寫軟件"]
    L5 --> L6["Level 6<br>Agent Orchestrator<br>human on the loop"]
```

- 分界在 Level 4 到 6：人從每一步都參與（in the loop），變成只在旁邊監督（on the loop）。

| 等級 | 角色 | Claude 的定位 | 關鍵功能 |
|---|---|---|---|
| 1 | Amateur | 高級版 Google 搜尋 | 單次問答 |
| 2 | Regular | 有記憶的工作區 | Projects、master prompt、system prompt |
| 3 | Integrator | 接入工作所在的工具 | Connectors、visualization、artifacts、Claude in Chrome |
| 4 | Operator | 替你做事，你負責審批 | System prompts、Skills、排程 Cowork tasks、skill chaining |
| 5 | Builder | 直接交付軟件 | Claude Code（loops／tools／apps）、plan mode、remote control |
| 6 | Agent Orchestrator | 變成基礎設施 | 主 agent + sub agents + Telegram、critique agent |

---
## Level 1：Amateur（業餘者） (00:23)

**特徵**：把 Claude 當高級 Google 搜尋 —— 問一個問題、拿到回應、關掉分頁。沒有記憶、沒有 Projects，Claude 不知道你在做甚麼。大概只用了 Claude **5%** 的能力，「像用 NASA 超級電腦算 2 + 2」。

**升級的兩個 pro tip**：

| Tip | 怎樣做 | 效果 |
|---|---|---|
| 1. 讓 Claude 先訪問你 | 「Before you answer, ask me any questions that you need to perform this task properly.」 | Claude 會問出它需要的 context，答案更好 |
| 2. 讓 Claude 檢查自己的工作 | 每次說「Check your work.」 | 它會抓到自己的錯誤（雖然它本該一開始就做好），輸出更好 |

---
## Level 2：Regular（常規用戶） (01:17)

要停止每次都從零開始 —— 讓 Claude 有**持久記憶**。

**特徵**：把 Claude 當**工作區**，而不只是聊天。按角色、按項目（initiative）、按客戶、按 workflow 開 **Projects**，Claude 每次都記得你是誰，產出越來越好。

---
### 設定步驟

```mermaid
flowchart TB
    A["1. 左側 Create a new project<br>以你的角色命名，例如 Marketing"] --> B["2. 建立 master prompt<br>輸入：interview me to build a master prompt<br>for my role as a marketer"]
    B --> C["回答 Claude 的問題<br>得到一個 master prompt 檔案"]
    C --> D["3. 把 master prompt 加為 project file<br>再加入公司文件：樣本數據、範例、流程等"]
    D --> E["得到有記憶、有 context、<br>有你專屬 workflow 的工作區"]
```

- **Master prompt**：一份指令檔，告訴 AI 關於你的一切 —— 你喜歡怎樣工作、團隊結構、用甚麼工具、角色的所有資訊；讓 Claude 每次回答都以此為依據。

**講者的例子**：做 YouTube 影片有一個專用 Project，files 裏放了 voice document（說話風格）、branding document、過往喜歡的腳本範例。之後只需給方向、按 enter，Claude 就按他過去的方式產出 outline。

---
### Pro tip：再加一份 system prompt

讓 AI 訪問你，為某個**特定 workflow** 生成 system prompt。

| | 比喻 | 內容 |
|---|---|---|
| Master prompt | **食材**（ingredients） | 關於你的一切、你的 context |
| System prompt | **食譜**（recipe） | 指令、流程 |

你多半已有流程，只是從未寫下來 —— 讓 AI 訪問你把它寫出來，然後貼到 Project 的 **custom instructions**。這樣每次用這個 Project 都有同樣的質量、同樣的格式。

> 講者推廣：他的「AI company OS」playbook（把 AI 整合進公司每個部門），在 Instagram DM「YouTube OS」免費索取。

---
## Level 3：Integrator（整合者） (04:21)

**特徵**：把 Claude 接到**工作真正所在的工具**（Gmail、Calendar、Drive、Slack、Notion），不再在多個工具和分頁間來回跳。「為甚麼要把 email 複製貼上到 Claude？直接叫 Claude 去拿就好。」Integrator **不離開 Claude**，在裏面完成工作，再把結果送到該去的地方。

| # | 做法 | 說明 |
|---|---|---|
| 1 | **Connectors** | 連接 Gmail、Drive、Slack、Notion 等，聊天時 Claude 會去搜尋這些地方 |
| 2 | **Visualizations** | 講者最愛的功能：在對話中直接生成圖表、bar chart、mockup |
| 3 | **Interactive artifacts** | 可點擊、有 slider 和按鈕的輸出，令學習、視覺化和操作數據容易得多 |
| 進階 | **Composer** [VERIFY] | 把文字貼進對話，叫 Claude 放進「Composer」——「像對話裏的 Google Doc」，可以邊改邊調整到滿意。未能確認 Claude 有叫 Composer 的功能，可能是指 Claude Docs |

**講者日常用法**（Claude 已接上 Google Drive、Slack、Calendar、Email），幾乎每天都跑：

- 「看我的 calendar，告訴我漏了甚麼。」
- 「看我的 email，告訴我需要知道甚麼。」
- 「我是公司 CEO，掃描過去一週的 Slack，給我 CEO 級別的公司全貌。」

---
### Pro tip：Claude in Chrome

安裝 **Claude in Chrome**（瀏覽器擴充），講者整天都在用：讓 chat 寫好操作指令 → 複製 → 貼到某網站上的 Claude in Chrome → 按 enter，它就去把工作做完。

但在這個等級，Claude 仍然只是在「幫你」。

---
## Level 4：Operator（操作者） (06:38)

**特徵**：從「做事的人」變成「指揮的人」（doer → director）。這是 **human in the loop**：你設定會自行運行的任務，只負責審閱和批准。從「使用」Claude 變成「部署」Claude 去解決問題。

---
### 三種部署方式

| # | 方式 | 說明 |
|---|---|---|
| 1 | **System prompts** | 讓 Claude 訪問你，為任何類型的產出建立 system prompt。講者認為：未來公司和團隊的**知識產權與價值**，就在於為自己的產出定義好 system prompts |
| 2 | **Skills** | 把重複的 workflow 存成 skill。Claude 官方已有數百個可安裝的 skills（財務、行銷等），但公司獨有的流程要自己做：建一個 slash command，命名、運行，再做成 skill |
| 3 | **排程 Cowork tasks** | **Cowork** 是在你電腦上運行、能接管電腦的 app。例如叫它把資料從一個系統遷移到另一個系統，按 enter、去吃晚飯、回來就做完了 |

- **講者的規則**：一件事**每週做超過 3 次**，就該做成 skill。
- **Skill 例子**：`/company status` —— 分析所有 analytics、metrics、報告和每個人的進度更新，給出一份簡潔的公司現況。

**好的 Operator 會問**：我的 system prompts 和 skills 之中，哪些是可重複的產出，可以用 Cowork 排程每天自動做？

**排程例子**：每晚 **8 點**收到一則訊息，根據 email 和 calendar 列出明天要做的一切，像有個 chief of staff（他確實有一位，但不需要她做這件事）。設定一次，每晚自動運行，有需要時可以及早調整明天的安排。

---
### Pro tip：Skill chaining（串連 skills）

```mermaid
flowchart LR
    A["Copywriting skill<br>用你的語氣寫作"] --> B["Email writing skill<br>調用 copywriting skill"]
    B --> C["Inbox automation skill<br>調用 email skill"]
    C --> D["產出"]
```

每個 skill 就像獨立打包的小型天才 agent，串在一起產出結果；整條 pipeline 都由串連的 skills 組成。

---
## Level 5：Builder（建造者） (09:34)

Schedules 和 skills 只能自動化**現有**工具；如果工具還不存在呢？

**講者的例子**：公司停工兩天辦 **AI hackathon**，教所有人寫代碼，兩天內全團隊都變成 builder。

**特徵**：用 **Claude Code** 寫代碼，建自訂 app、dashboard、內部工具。Claude 不再只是回答問題或設定 skills，而是**交付軟件**。講者稱到達這一級的人只佔人口 **0.04%**。

---
### Claude Code 的三類建造

| 類別 | 性質 | 說明 |
|---|---|---|
| **Loops** | 持續運行 | 重複執行的工作，類似 Cowork，但跑在**伺服器**上，能與其他 agent、系統、API 溝通，進階得多 |
| **Tools** | 一次性、用完即棄 | 為某個項目或某件事而建，不會永久使用 |
| **Apps** | 真正的軟件 | Hackathon 參加者都建出了可運行的 production software |

**例子**：講者的 house manager Betty 不是程序員，卻建了一套系統，管理他和太太個人生活的所有 workflow：車、房地產、投資、預算等。「在 AI 世界，**英語就是新的程式語言**。」

---
### Pro tip：Plan mode

講者 **100%** 在建任何東西前都先用 plan mode：

1. 輸入 `/plan`，按 enter；
2. 把想法全部倒進去；
3. Claude 有需要會先問問題，然後寫出完整計劃；
4. **你先批准計劃，它才開始寫代碼**。

很多人抱怨做 AI app 成本太高，原因是**沒有事先規劃**；先 plan 能省很多錢。

---
### Pro tip plus plus：Claude Code Remote Control

講者每次離開電腦都用：在寫代碼的 terminal 輸入 `/remote-control`，就會連到手機上的 Claude app，可以繼續寫代碼。他試過三四次邊騎山地車邊在手機上寫代碼（結果有一次過彎時前輪打滑摔車受傷）。

---
## Level 6：Agent Orchestrator（Agent 編排者） (12:13)

上一級是學會建工具，這一級是學會**建團隊成員**。

**特徵**：你設計的 agent 實際**運行**某件事 —— 一個持續運行某個部門、流程或 workflow 的 loop。你把前面所有元件接到 Claude agent 上，自己不再參與。你從 **human in the loop** 變成 **human on the loop**；Claude 從工具變成**基礎設施**。

| | Human **in** the loop（Level 4） | Human **on** the loop（Level 6） |
|---|---|---|
| 你的角色 | 審閱、批准每個任務 | 不參與工作本身，只在上層監督 |
| Claude 的定位 | 被部署的工具 | 基礎設施 |

---
### 建 agent 的思考框架

講者不教某一種建法，而是給一個框架：

```mermaid
flowchart TB
    U["你（透過 Telegram 在手機上溝通）"] <--> M["主 agent / Orchestrator<br>例：Kai（CEO agent）<br>自己幾乎不做事，只指揮其他 agents"]
    M <--> S1["Sub agent：Reese<br>房地產 agent，找投資機會"]
    M <--> S2["Sub agent<br>各自擁有一個 workflow"]
    M <--> C["Critique agent<br>審閱 copywriting、research 等"]
```

1. **從一個主 agent 開始**：例如 chief of staff agent、admin agent、CEO agent。這就是 orchestrator。講者的叫 **Kai**，他基本上不做事，只指揮其他 agents。
2. **建專門的 sub agents**：每個 sub agent 擁有一個 workflow；主 agent 與它們溝通並分派工作。
3. **接上 Telegram**：用手機和 agent 對話。

**例子**：Reese 是講者的房地產 agent，負責找投資機會；Kai 每天向 Reese 和所有其他 agents 了解進度，再向講者匯報，全程不需講者動手。Agents 在設定的參數內自己思考、決定、執行 ——「我們在建造運行機器的機器，主 agent 就是那部機器。」

**平台**：講者用自己的平台 **Apex**（apex.host），但直接用 Claude 也能做到；Apex 背後的主 agent model 就是 Claude，Apex 只是令它更安全、更容易互動。

---
### Pro tip：Critique agent

主 agent 會請 **critique agent** 審閱 copywriting、research 等產出 → critique agent 列出改進意見交回 → 主 agent 重做 → 確保拿到最佳產出。

---
## 結語：30 天挑戰 (14:21)

多數人只是在「收集」Claude 功能（「這個我用過、那個我用過」），卻沒有把它們變成習慣。

**講者給的練習**：

- 選**一個**功能，承諾**連續 30 天**每天使用。例如 Claude 瀏覽器擴充；進階的可以是「每天做一個 agent」。
- 在影片留言寫下你承諾做甚麼。

> 講者再次推廣 AI company OS playbook（Instagram DM「YouTube OS」），以及另一條關於「六個最賺錢 AI 生意」的影片。
