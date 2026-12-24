---
title: EC2 基礎：配置選項、User Data、Stop vs Terminate
aliases: [EC2 basics, User Data, Stop vs Terminate]
tags: [aws, ec2]
created: 2026-10-17
related: ["[[03-Security-Groups]]", "[[04-AMI]]", "[[01-IP-Addresses]]"]
---

# EC2 基礎：配置選項、User Data、Stop vs Terminate

對應 slides <u>Section 3</u> [EC2 – Basics](<../../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [03 EC2 – Basics].pdf>)（完整版 p.41–77 = split 檔第 1–37 頁）。

---
## Amazon EC2 是什麼

- 屬於 **Infrastructure as a Service (IaaS)**。
- 主要提供：
  - 租用 **Virtual machines**（EC2）
  - 在 **Virtual drives** 上儲存數據（EBS）
  - 負載分發（**Elastic Load Balancing**）
  - 自動擴展 instance 數量（**Auto Scaling Group**）

---
### 啟動 instance 時的配置選項

| 類別 | 選項 |
|---|---|
| OS | **Operating System**（Linux / Windows / macOS） |
| 運算 | **CPU** 與 **RAM** |
| 儲存 | ① **Network-attached**（EBS、EFS）<br>② 物理硬件級別的 **EC2 Instance Store** |
| 網絡 | **Network card** 速度、**Public IP address** |
| 安全 | **Firewall rules**，透過 **Security Group** 定義（見 [03-Security-Groups.md](03-Security-Groups.md)） |
| 自動化 | 首次啟動時執行的 **Bootstrap script**，即 **EC2 User Data** |

---
## EC2 User Data

- **定義**：一種 **Bootstrap script**，在 instance 首次啟動時自動化配置。
- **運行機制**：Bootstrapping = 機器啟動時自動執行指令。腳本**只在 instance 第一次啟動時執行一次**。
- **用途**：自動處理 boot tasks，例如：
  - 安裝 updates
  - 安裝 software
  - 從 Internet 下載通用文件
  - 任何自定義的 dynamic configuration
- **權限**：以 **Root user** 權限執行，可以修改系統配置。
- **架構集成**：大規模部署時，User Data 通常放在 **Auto Scaling Group** 的 **Launch Template** 內，確保所有自動生成的 instance 完成相同的初始化。

AMI 和 User Data 的分工見 [../Instance-Storage/04-AMI.md](../Instance-Storage/04-AMI.md) <u>Section AMI vs User Data</u>。

---
## Stop vs Terminate

| | **Stop** | **Terminate** |
|---|---|---|
| 意思 | Instance 進入 Stop state | 永久刪除 (Deletion) |
| 可否再啟動 | 可以 Start | ❌ 不可逆，不能 restart |
| Compute 計費 | 停止（按 OS 類型按秒或按小時計） | 停止 |
| Root EBS volume | 數據保持 **intact**，儲存費用**繼續計** | 預設**一併刪除**（Delete on Termination = 開啟） |
| Public IPv4 | Stop 後再 Start **可能會改變** | — |

- 需要重啟後不變的固定位址 → 用 **Elastic IP**（見 [../Associate/01-IP-Addresses.md](../Associate/01-IP-Addresses.md)）。
- Root volume 的 **Delete on Termination** 屬性可以透過 AWS Console 或 AWS CLI 修改，在 terminate 時保留 root volume。

> [!warning] Terminate 預設會刪掉 root volume
> Root EBS volume 的 Delete on Termination 預設開啟，terminate 之後 root volume 上的數據會一併消失。要保留就必須事先關掉這個屬性。
