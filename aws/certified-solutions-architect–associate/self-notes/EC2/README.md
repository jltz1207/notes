# EC2 — Index

對應 slides <u>Section 3</u>–<u>Section 5</u>：[<u>Section 3</u> EC2 – Basics](<../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [03 EC2 – Basics].pdf>)、[<u>Section 4</u> EC2 – Associate](<../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [04 EC2 – Associate].pdf>)、[<u>Section 5</u> EC2 – Instance Storage](<../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [05 EC2 – Instance Storage].pdf>)（完整版 p.41–118）。三個 subfolder 按 slides 的 section 劃分。

---
## Basics（slides Section 3）

- [Basics/Overview.md](Basics/Overview.md) — EC2 是什麼、啟動配置選項、User Data、Stop vs Terminate
- [Basics/Instance-Types.md](Basics/Instance-Types.md) — General Purpose / Compute / Memory / Storage Optimized
- [Basics/Security-Groups.md](Basics/Security-Groups.md) — Security Group 運作、綁在 ENI 上、只有 Allow + Stateful、Time out vs Connection refused
- [Basics/SSH.md](Basics/SSH.md) — SSH 原理、SSH vs HTTPS、用 `.pem` 或 EC2 Instance Connect 連線
- [Basics/Purchasing-Options.md](Basics/Purchasing-Options.md) — On-Demand / RI / Savings Plans / Spot / Dedicated / Capacity Reservations

---
## Associate（slides Section 4）

- [Associate/IP-Addresses.md](Associate/IP-Addresses.md) — Private vs Public vs Elastic IP
- [Associate/Placement-Groups.md](Associate/Placement-Groups.md) — Cluster / Spread / Partition
- [Associate/ENI.md](Associate/ENI.md) — ENI 屬性、單一 AZ、多網卡、容器 ENI Trunking、failover
- [Associate/Hibernate.md](Associate/Hibernate.md) — Hibernate 運作與限制

---
## Instance Storage（slides Section 5）

- [Instance-Storage/EBS.md](Instance-Storage/EBS.md) — EBS Volume、Volume Types、Root vs 其他 volume、Snapshot
- [Instance-Storage/EBS-Encryption.md](Instance-Storage/EBS-Encryption.md) — 加密範圍、為何不能原地加密、加密流程
- [Instance-Storage/Instance-Store.md](Instance-Storage/Instance-Store.md) — Instance Store vs EBS、資料何時消失、IOPS 表
- [Instance-Storage/AMI.md](Instance-Storage/AMI.md) — AMI 建立、AMI vs User Data、Golden AMI
- [Instance-Storage/EFS.md](Instance-Storage/EFS.md) — EFS vs EBS、Mount Target、Regional vs One Zone
