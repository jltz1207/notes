---
title: EC2 Instance Store
aliases: [Instance Store, ephemeral storage]
tags: [aws, ec2, storage]
created: 2026-10-17
related: ["[[04-Hibernate]]", "[[02-Instance-Types]]", "[[05-EFS]]"]
---

# EC2 Instance Store

## 是什麼

- Instance 所在的宿主機 (host server) 上**物理連接的硬碟**。
- 高效能硬碟，I/O performance 比 EBS 更好。
- Instance 停止或 terminate 後資料會消失（要長期保存就用 EBS）。
- 需要自己備份。
- 費用已包含在 instance 價格內。

---
## EBS vs Instance Store

| | **EBS（網絡型磁碟）** | **Instance Store（本地實體磁碟）** |
|---|---|---|
| 連接方式 | EC2 與硬碟分開，經數據中心內部網絡 (Storage Area Network) 連接，封包要經過網絡 | **直接插在宿主機主機板上的實體硬碟**（通常是高速 NVMe SSD），EC2 就運行在這台宿主機上 |
| 效能 | 有些許網絡延遲 | 極高 IOPS |
| 持久性 | Persistent | Ephemeral（見下表） |
| 怎麼取得 | Console 隨時新建並掛載 | 選 instance type 時決定（見下面 <u>Section 怎麼取得</u>） |

---
## 資料什麼時候會消失

| 事件 | Instance Store 的資料 |
|---|---|
| OS 內 **Reboot** | ✅ 保留 |
| **Stop** | ❌ 永久遺失 |
| **Terminate** | ❌ 永久遺失 |
| 底層硬件故障 (Hardware Failure)，AWS 把 VM 遷移到新宿主機 | ❌ 永久遺失 |

- 遺失時，底層實體硬碟會被 AWS 徹底初始化，**資料絕對無法找回**。
- 所以 Hibernate 不能用 Instance Store 作 root volume（見 [../Associate/04-Hibernate.md](../Associate/04-Hibernate.md)）。

---
## 怎麼取得 Instance Store

Instance Store **不是**可以在 Console 隨時「新建磁碟並掛載」的東西：

- 它在挑選 **instance type** 時就已決定。
- 在 [instances.vantage.sh](https://instances.vantage.sh/) 或 AWS 官網上，**API 名稱結尾帶小寫 `d`** 的規格（例如 `c6gd.xlarge`、`m6id.large`、`i3en.xlarge`）就代表附帶特定容量的本地 Instance Store。

---
## IOPS

**IOPS (Input/Output Operations Per Second)**：數值越高，代表儲存裝置一秒內能完成的讀寫動作越多。

Storage Optimized 的 `i3` / `i3en` 系列 Instance Store 效能：

| Instance Size | 100% Random Read IOPS | Write IOPS |
|---|---|---|
| `i3.large`* | 100,125 | 35,000 |
| `i3.xlarge`* | 206,250 | 70,000 |
| `i3.2xlarge` | 412,500 | 180,000 |
| `i3.4xlarge` | 825,000 | 360,000 |
| `i3.8xlarge` | 1.65 million | 720,000 |
| `i3.16xlarge` | 3.3 million | 1.4 million |
| `i3.metal` | 3.3 million | 1.4 million |
| `i3en.large`* | 42,500 | 32,500 |
| `i3en.xlarge`* | 85,000 | 65,000 |
| `i3en.2xlarge`* | 170,000 | 130,000 |
| `i3en.3xlarge` | 250,000 | 200,000 |
| `i3en.6xlarge` | 500,000 | 400,000 |
| `i3en.12xlarge` | 1 million | 800,000 |
| `i3en.24xlarge` | 2 million | 1.6 million |
| `i3en.metal` | 2 million | 1.6 million |

- 大型號的 IOPS 達到百萬級，遠高於 EBS，這就是需要極高 IOPS 時選 Instance Store 的原因。

---
## 使用場景

✅ 適合：

- Caching
- Scratch space
- Replicated NoSQL clusters（資料在其他節點有副本）
- Buffer

❌ 絕對不要用來放：

- 作業系統的開機碟（root volume；少數舊版 AMI 例外，但現代架構不建議）
- 正式環境關聯式資料庫的主節點（如單機運行的 PostgreSQL / MSSQL 核心數據）
- 用戶上傳的圖片、影片，或敏感的核心業務資料

> [!warning] Stop 就會清空
> Instance Store 不只在 terminate 時清空，**Stop 也會**。任何不能重建的資料都不應只存在 Instance Store 上。
