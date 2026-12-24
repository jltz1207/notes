# EC2 Instance Storage — Index

對應 slides <u>Section 5</u> [Amazon EC2 – Instance Storage](<../../../slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [05 EC2 – Instance Storage].pdf>)（完整版 p.94–118 = split 檔第 1–25 頁）。

- [01-EBS.md](01-EBS.md) — EBS 特性（單一 AZ、network drive）、Multi-Attach、Volume Types、Root vs 其他 volume、Snapshot（增量、crash-consistent、跨 AZ / Region、Recycle Bin）
- [02-EBS-Encryption.md](02-EBS-Encryption.md) — 加密範圍、為甚麼不能原地加密、EBS → Snapshot → Copy & Encrypt → 新 EBS
- [03-Instance-Store.md](03-Instance-Store.md) — Instance Store vs EBS、Stop / Terminate 會清空資料、`d` 後綴、i3 / i3en IOPS 表、適用與禁用場景
- [04-AMI.md](04-AMI.md) — AMI 建立與使用、AMI vs User Data、Golden AMI + User Data
- [05-EFS.md](05-EFS.md) — EFS vs EBS、Throughput Mode、Mount Target、Regional vs One Zone、EFS Security Group 實作

---
## Quiz 中答錯、待複習的題目

課程 quiz 結果顯示要複習以下題目（題目在截圖中被截斷，原文照錄）：

- You are running a high-performance database that requires an IOPS of 310,000 for it…（相關：[03-Instance-Store.md](03-Instance-Store.md) <u>Section IOPS</u>）
- What is EBS Multi-Attach?（相關：[01-EBS.md](01-EBS.md) <u>Section EBS Multi-Attach</u>）
- You can use an AMI in N.Virginia Region `us-east-1` to launch an EC2 instance in any…（相關：[04-AMI.md](04-AMI.md)）
- You have launched an EC2 instance with two EBS volumes, Root volume type and the…（相關：[01-EBS.md](01-EBS.md) <u>Section Root Volume vs 其他 Volume</u>）
