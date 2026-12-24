# EC2 Associate — Index

對應 slides <u>Section 4</u> [Amazon EC2 – Associate](<../../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [04 EC2 – Associate].pdf>)（完整版 p.78–93 = split 檔第 1–16 頁）。

- [01-IP-Addresses.md](01-IP-Addresses.md) — Private vs Public vs Elastic IP、Stop / Start 後 IP 變化、為何避免 Elastic IP（每帳戶預設 5 個）
- [02-Placement-Groups.md](02-Placement-Groups.md) — Cluster / Spread / Partition 比較（10 Gbps、每 AZ 7 台 / 7 partitions）與選擇
- [03-ENI.md](03-ENI.md) — ENI 屬性、為何綁定單一 AZ、多網卡架構、容器 ENI Trunking、用 ENI 做 failover
- [04-Hibernate.md](04-Hibernate.md) — Hibernate 運作四步驟、root volume 限制（EBS、加密、空間大於 RAM）、RAM 小於 150 GB、最多 60 天
