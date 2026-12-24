---
title: AWS Global Infrastructure：Regions、Availability Zones
aliases: [Region, Availability Zone, AZ]
tags: [aws, global-infrastructure]
created: 2026-10-17
related: ["[[01-VPC-Basics]]", "[[aws/certified-solutions-architect–associate/self-notes/EC2/Basics/01-Overview]]"]
---

# AWS Global Infrastructure：Regions、Availability Zones

對應 slides <u>Section 1</u> [Getting Started with AWS](<../../slides/Phase1 - 基礎/[Phase1] - [01 Getting Started with AWS].pdf>)（完整版 p.14–23 = split 檔第 1–10 頁）。

---
## 什麼是 AWS

**AWS (Amazon Web Services)** 是一家**雲端供應商 (Cloud Provider)**，提供各類 servers 和 services，可以**按需使用 (on demand)**，並且能**輕鬆擴展 (scale easily)**。

---
## AWS Regions

- **定義**：一個 Region 是一個**數據中心集群 (cluster of data centers)**。
- **命名**：通常反映地理位置，例如 `us-east-1`（北維吉尼亞）、`eu-west-3`（巴黎）、`ap-southeast-2`（悉尼）。
- **服務範圍**：大多數 AWS services（如 Amazon EC2、Elastic Beanstalk）都是 **Region-scoped**，只在你部署的那個 Region 內運行。

---
### 如何選擇 Region

啟動新應用程式時，按以下四個因素選擇：

| 因素 | 說明 |
|---|---|
| **Compliance（合規性）** | 必須符合數據治理與法律要求。除非明確許可，數據不會離開選定的 Region |
| **Proximity（與客戶的鄰近度）** | 選離用戶最近的 Region，可以**降低延遲 (reduced latency)** |
| **Available Services（可用服務）** | 並非所有 Region 都提供最新服務或新功能，要先確認 |
| **Pricing（定價）** | 不同 Region 價格不同，可在各服務的定價頁面查看 |

---
## Availability Zones (AZ)

每個 Region 由多個 AZ 組成。

- **數量**：通常 3 個（最少 3 個，最多 6 個）。
- **組成**：每個 AZ 由**一個或多個離散的數據中心**組成，配備冗餘的電力、網絡和連接設備。
- **災難隔離**：AZ 彼此分開存放，確保發生災難時**相互隔離 (isolated from disasters)**。
- **高速連接**：物理上分開，但 AZ 之間以**高帶寬、極低延遲的網絡**相連。

---
### 範例

| Region | Region Name | Availability Zones |
|---|---|---|
| Sydney（悉尼） | `ap-southeast-2` | `ap-southeast-2a`、`ap-southeast-2b`、`ap-southeast-2c` |
| N. Virginia（北維吉尼亞） | `us-east-1` | `us-east-1a`、`us-east-1b`、`us-east-1c` |

```mermaid
flowchart TD
    R["Region：ap-southeast-2（悉尼）"] --> A["AZ：ap-southeast-2a"]
    R --> B["AZ：ap-southeast-2b"]
    R --> C["AZ：ap-southeast-2c"]
    A --> A1["一個或多個數據中心"]
    B --> B1["一個或多個數據中心"]
    C --> C1["一個或多個數據中心"]
```

- AZ 名稱 = Region 名稱 + 字母後綴。
- 同一 Region 內的 AZ 之間是高帶寬、低延遲網絡，所以 Multi-AZ 部署的成本主要在架構，而不是延遲。

---
## 設計理念：High Availability

AWS 的全球基礎設施是為 **High Availability** 架構而設計的。High Availability 通常與 horizontal scaling 並行：把應用程式同時運行在**至少兩個 AZ** 中，即使其中一個 AZ（數據中心）故障，系統仍能繼續運行。
