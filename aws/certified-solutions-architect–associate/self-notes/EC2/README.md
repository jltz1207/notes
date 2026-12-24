# EC2 — Index

對應 slides <u>Section 3</u>–<u>Section 5</u>：[<u>Section 3</u> EC2 – Basics](<../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [03 EC2 – Basics].pdf>)、[<u>Section 4</u> EC2 – Associate](<../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [04 EC2 – Associate].pdf>)、[<u>Section 5</u> EC2 – Instance Storage](<../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [05 EC2 – Instance Storage].pdf>)（完整版 p.41–118）。三個 subfolder 按 slides 的 section 劃分。

---
## Basics（slides Section 3）

- [Basics/01-Overview.md](Basics/01-Overview.md) — EC2 是什麼、啟動配置選項、User Data、Stop vs Terminate
- [Basics/02-Instance-Types.md](Basics/02-Instance-Types.md) — General Purpose / Compute / Memory / Storage Optimized
- [Basics/03-Security-Groups.md](Basics/03-Security-Groups.md) — Security Group 運作、綁在 ENI 上、只有 Allow + Stateful、Time out vs Connection refused
- [Basics/04-SSH.md](Basics/04-SSH.md) — SSH 原理、SSH vs HTTPS、用 `.pem` 或 EC2 Instance Connect 連線
- [Basics/05-Purchasing-Options.md](Basics/05-Purchasing-Options.md) — On-Demand / RI / Savings Plans / Spot / Dedicated / Capacity Reservations

---
## Associate（slides Section 4）

- [Associate/01-IP-Addresses.md](Associate/01-IP-Addresses.md) — Private vs Public vs Elastic IP
- [Associate/02-Placement-Groups.md](Associate/02-Placement-Groups.md) — Cluster / Spread / Partition
- [Associate/03-ENI.md](Associate/03-ENI.md) — ENI 屬性、單一 AZ、多網卡、容器 ENI Trunking、failover
- [Associate/04-Hibernate.md](Associate/04-Hibernate.md) — Hibernate 運作與限制

---
## Instance Storage（slides Section 5）

- [Instance-Storage/01-EBS.md](Instance-Storage/01-EBS.md) — EBS Volume、Volume Types、Root vs 其他 volume、Snapshot
- [Instance-Storage/02-EBS-Encryption.md](Instance-Storage/02-EBS-Encryption.md) — 加密範圍、為何不能原地加密、加密流程
- [Instance-Storage/03-Instance-Store.md](Instance-Storage/03-Instance-Store.md) — Instance Store vs EBS、資料何時消失、IOPS 表
- [Instance-Storage/04-AMI.md](Instance-Storage/04-AMI.md) — AMI 建立、AMI vs User Data、Golden AMI
- [Instance-Storage/05-EFS.md](Instance-Storage/05-EFS.md) — EFS vs EBS、Mount Target、Regional vs One Zone
