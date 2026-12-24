---
title: Serverless 與 Lambda 概念
aliases: [Lambda, serverless]
tags: [aws, serverless, lambda]
created: 2026-10-17
related: ["[[aws/certified-solutions-architect–associate/self-notes/EC2/Basics/01-Overview]]"]
---

# Serverless 與 Lambda 概念

對應 slides <u>Section 17</u> [Serverless Overview](<../../slides/Phase5 - Decoupling 與 Modern Compute/[Phase5] - [17 Serverless Overview].pdf>)（完整版 p.441–493 = split 檔第 1–53 頁）。目前只有概念部分，Lambda 細節（Concurrency、Cold Start 等）待補。

---
## Serverless 是什麼

Serverless 不是「沒有 server」，而是「**沒有需要你管理的 server**」。

---
## 誰負責什麼

| | **你負責** | **AWS 負責** |
|---|---|---|
| Lambda | • 寫 code<br>• 定義 triggers<br>• 設定上限（RAM / timeout）<br>• Deploy | • Provision servers<br>• 管理 OS patches<br>• 處理 virtualization<br>• 管理 networking<br>• 處理 security patches<br>• 監控 health<br>• 提供 runtime |

---
## Traditional (EC2) vs Lambda (Serverless)

| 層級 | Traditional (EC2) | Lambda (Serverless) |
|---|---|---|
| App Code | 你 | 你 |
| Runtime / Env | 你 | AWS |
| OS / Patches | 你 | AWS |
| Virtualization | AWS | AWS |
| Hardware | AWS | AWS |
| **Scaling** | 手動 (Manual) | 自動 (Automatic) |
| **Billing** | 24/7 計費 | 按使用量 (Per Use) |

```mermaid
flowchart LR
    subgraph EC2["Traditional（EC2）"]
        direction TB
        E1["App Code：你"] --- E2["Runtime / Env：你"] --- E3["OS / Patches：你"] --- E4["Virtualization：AWS"] --- E5["Hardware：AWS"]
    end
    subgraph LAMBDA["Lambda（Serverless）"]
        direction TB
        L1["App Code：你"] --- L2["Runtime / Env：AWS"] --- L3["OS / Patches：AWS"] --- L4["Virtualization：AWS"] --- L5["Hardware：AWS"]
    end
```

- 從 EC2 換到 Lambda，你交出去的是 Runtime 和 OS 兩層，換來自動 scaling 和按使用量計費。

> [!note] 和原筆記截圖的差異
> 原筆記的對照圖把 EC2 的五層（包括 Virtualization、Hardware）全部畫在「YOUR RESPONSIBILITY」框內。按照 AWS Shared Responsibility Model，EC2 的 virtualization 和 hardware 由 AWS 負責，用戶負責 OS 以上，所以上表做了修正。（推論：依據 EC2 屬 IaaS，見 [../EC2/Basics/01-Overview.md](../EC2/Basics/01-Overview.md)）
