---
title: EC2 Instance Types
aliases: [instance type, EC2 instance family]
tags: [aws, ec2]
created: 2026-10-17
related: ["[[03-Instance-Store]]", "[[aws/certified-solutions-architect–associate/self-notes/EC2/Basics/01-Overview]]"]
---

# EC2 Instance Types

Instance type（instance class）按不同用途 / use case 分類。比較各規格可以用 [https://instances.vantage.sh/](https://instances.vantage.sh/)。

---
## 四大類別

| 類別 | 核心特性 | 典型使用場景 |
|---|---|---|
| **General Purpose** | Compute、Memory、Networking 之間平衡；適合以相等比例使用這些資源的工作負載 | • Web servers<br>• Code repositories<br>• 課程中用的 `t2.micro` 屬於此類 |
| **Compute Optimized** | 為需要 High performance processors 的 compute-intensive tasks 設計，適合受計算能力限制的應用 | • Batch processing workloads<br>• Media transcoding<br>• High performance web servers<br>• High performance computing (HPC)<br>• Scientific modeling 與 Machine learning<br>• Dedicated gaming servers |
| **Memory Optimized** | 為在 Memory 中處理大型 data sets 的工作負載提供快速效能 | • High performance relational / non-relational databases<br>• Distributed web scale cache stores<br>• 針對 Business Intelligence (BI) 優化的 In-memory databases<br>• 對 Big unstructured data 做 Real-time processing 的應用 |
| **Storage Optimized** | 為在 Local storage 上對極大型數據集做高順序讀寫的工作負載設計；可提供數萬個 low-latency 的隨機 IOPS | • High frequency OLTP systems<br>• Relational 與 NoSQL databases<br>• In-memory databases 的 Cache（例如 Redis）<br>• Data warehousing applications<br>• Distributed file systems |

---
## 規格名稱的 `d` 後綴

API 名稱結尾帶小寫 `d` 的規格（例如 `c6gd.xlarge`、`m6id.large`、`i3en.xlarge`），代表附帶特定容量的本地 Instance Store 硬碟。詳見 [../Instance-Storage/03-Instance-Store.md](../Instance-Storage/03-Instance-Store.md)。
