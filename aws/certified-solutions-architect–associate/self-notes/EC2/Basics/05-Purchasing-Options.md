---
title: EC2 Purchasing Options
aliases: [On-Demand, Reserved Instances, Spot, Savings Plans]
tags: [aws, ec2, cost]
created: 2026-10-17
related: ["[[aws/certified-solutions-architect–associate/self-notes/EC2/Basics/01-Overview]]", "[[04-SSH]]"]
---

# EC2 Purchasing Options

## 總覽

| 選項 | 折扣 | 承諾 | 會被中斷？ | 適用場景 |
|---|---|---|---|---|
| **On-Demand** | 無（最貴的常規選項） | 無 | 否 | 短期、無法預測的工作負載；所有新專案的起點 |
| **Reserved Instances** | 最高 72%（Convertible 最高 66%） | 1 或 3 年，鎖定 Instance Type / Region / Tenancy / OS | 否 | 穩定狀態的應用，例如數據庫 |
| **Savings Plans** | 最高 72%（與 RI 相當） | 1 或 3 年，承諾每小時消費金額 | 否 | 長期使用但規格可能會變 |
| **Spot Instances** | 最高 90% | 無 | ✅ 會（2 分鐘通知） | 可中斷、無狀態的批次工作 |
| **Dedicated Hosts** | 無（所有選項中最貴） | On-demand 或 1/3 年 Reserved | 否 | 合規要求、BYOL |
| **Dedicated Instances** | — | — | 否 | 不與其他租戶共用硬件 |
| **Capacity Reservations** | 無（但可被 Savings Plans 抵扣） | 任意時長 | 否 | 確保特定 AZ 有容量 |

---
## 該選哪一個

```mermaid
flowchart TD
    S["新專案：FastAPI 後端剛上線"] --> Q1{"知道負載基線了嗎？"}
    Q1 -->|"未知"| OD["On-Demand<br>先跑 1–3 個月觀察 baseline"]
    Q1 -->|"知道"| Q2{"工作可以被中斷嗎？"}
    Q2 -->|"可以：Spark 計算節點、影片轉碼、<br>ASG 後的 stateless web"| SPOT["Spot<br>最高 90% off"]
    Q2 -->|"不可以"| Q3{"有合規 / BYOL 要求？"}
    Q3 -->|"是"| DH["Dedicated Host"]
    Q3 -->|"否"| Q4{"未來規格會變嗎？<br>例：m5 → m6i、EC2 → Fargate"}
    Q4 -->|"會"| SP["Savings Plans"]
    Q4 -->|"不會：固定跑 m6i.large 數據庫"| RI["Reserved Instances"]
    CR["Capacity Reservation<br>雙 11 必須保證有機器"] -.->|"可疊加，費用由 Savings Plans 抵扣"| SP
```

- 判斷順序：先確認能否中斷（決定 Spot），再看合規（決定 Dedicated），最後看規格穩定度（RI vs Savings Plans）。
- Capacity Reservation 解決的是「拿不拿得到機器」，不是「省不省錢」，所以和其他選項是疊加關係。

---
## 1. On-Demand Instances

- 「用多少付多少」，費用最高但最靈活，無需長期承諾或預付。
- 只要沒有硬件故障，AWS 不會主動關閉你的機器（Uninterrupted）。
- **適用**：短期、無法預測行為的 uninterrupted workloads。
- **實務**：它是所有新專案的起點。FastAPI 應用或 AI Agent 系統剛上線、無法預估 CPU / RAM 負載與流量時，先用 On-Demand 跑 1–3 個月，觀察出效能基線 (Baseline)，再轉換為其他省錢選項。

---
## 2. Reserved Instances (RI)

- 承諾使用 1 年或 3 年，最高 **72%** 折扣。
- 預訂的是特定屬性：**Instance Type**、**Region**、**Tenancy**、**OS**。
  - 例：承諾接下來 3 年每天 24 小時都開一台東京 Region 的 `m6i.large` Linux instance。
- 兩種：
  - **Standard RI**：適合固定工作負載。
  - **Convertible RI**：可以更換 instance 系列，最高折扣 **66%**。
- **適用**：穩定狀態的應用，例如數據庫。

> [!warning] Standard RI 的痛點
> 如果一年後後端重構，改用運算比重更高的 `c6g`（ARM 架構），原本的 Standard RI 就直接浪費掉。除非一開始買折扣較低、允許更換的 Convertible RI。

---
## 3. Savings Plans

- 承諾在 1 年或 3 年內每小時消費特定金額（例如 $10/hour），折扣與 RI 相當（最高 72%）。
- 可以跨 **Instance Size**、**OS**、**Tenancy** 靈活使用。
- **技術優勢**：靈活性完勝 RI。不論從 `m5` 升級到 `m6i`、從 Linux 換成 Windows，甚至把 EC2 上的 Docker 容器搬到 AWS Fargate，只要還在 AWS 內消費算力，都能扣抵折扣。現代雲端架構師基本上已全面用 **Compute Savings Plans** 取代傳統 RI。

---
## 4. Spot Instances

- 利用 AWS 的剩餘容量，折扣最高 **90%**，是最划算的選項。
- 你的出價低於當前 Spot price 時，instance 可能隨時被中斷。
- **2 分鐘中斷通知 (Spot Instance Interruption Notice)**：On-Demand 客戶突然變多、機房容量不夠時，AWS 發出 2 分鐘倒數訊號，時間一到直接強行關機或回收。
- **適合**：大數據集群（Hadoop / Spark）的計算節點、資料清洗、影片轉碼，或搭配 Auto Scaling Group 的 stateless web 服務群（死掉一台，Load Balancer 立刻把流量導給其他機器，ASG 自動補一台新的）。

> [!warning] 不適合 Spot 的工作
> 不能放單機運行的 API 服務，或未同步的資料庫——被回收時沒有其他機器接手，資料也可能遺失。

---
## 5. Dedicated Hosts

- 租用整台物理 server，可以完全控制 instance 在硬件上的放置。
- 幫助滿足嚴格的合規要求，或支持 **BYOL (Bring Your Own License)**。
- **缺點**：所有購買選項中最昂貴。

---
## 6. Dedicated Instances

- Instance 運行在專屬於你的硬件上，但可能與你同帳號的其他 instances 共享物理主機。
- 這台物理 server 上只會運行你這個 AWS 帳號（或企業組織）的 VM，不會與外界陌生租戶 (multi-tenancy) 共用 CPU、RAM、網卡。
- **和 Dedicated Host 的區別**：你對 instance 的物理放置位置**沒有控制權**。

---
## 7. Capacity Reservations

- 在特定 AZ 為任意時長預留 On-Demand instance 的容量。
- 解決的是「有錢卻買不到機器」的情況，例如電商雙 11、跨年夜，或某個 AZ 大範圍災難、所有人都在搶開機器的時候。
- **收費**：純粹買一個「保留權」。不論 instance 是 Running 還是 Stopped，都按 On-Demand rate 計費，**沒有折扣**。
- **組合用法**：本身沒有折扣，但如果帳戶內有 **Savings Plans**，容量預留的費用可以被 Savings Plans 抵扣——既保證拿得到機器，又享有 RI 級別折扣。
