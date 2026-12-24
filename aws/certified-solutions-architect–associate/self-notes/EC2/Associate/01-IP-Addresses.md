---
title: Private IP vs Public IP vs Elastic IP
aliases: [Elastic IP, public IP, private IP]
tags: [aws, ec2, networking]
created: 2026-10-17
related: ["[[aws/certified-solutions-architect–associate/self-notes/EC2/Basics/01-Overview]]", "[[04-Hibernate]]", "[[02-Placement-Groups]]"]
---

# Private IP vs Public IP vs Elastic IP

## 比較

| | **Private IP** | **Public IP** | **Elastic IP** |
|---|---|---|---|
| 用途 | 在私有網絡 (LAN / VPC) 內識別機器 | 讓 Internet 上任何人都能存取 | 固定不變的 Public IP |
| 誰能存取 | 只有同一私有網絡 | 所有人 | 所有人 |
| Stop → Start 後 | 不變 | **可能改變** | **不變** |
| 適用 | 內部通訊 | 搭配 DNS（IP 變了就更新 DNS） | 需要固定位址時 |

---
## Stop / Start 時 IP 的變化

預設情況下，EC2 Stop 再 Start 後，**Public IPv4 可能會改變**。如果應用程式需要在 reboot 或 stop / start 後保持同一個位址，就必須用 **Elastic IP**。

---
## 盡量避免使用 Elastic IP

- 使用 Elastic IP 通常反映架構設計不佳。
- AWS 建議的替代做法：
  - 用隨機 Public IP，再註冊到 DNS 名稱（透過 Route 53）。
  - 用 **Load Balancer** 分發流量，個別 EC2 不需要固定的 Public IP。
- 每個帳戶預設最多 **5 個 Elastic IP**，可以向 AWS 申請提高。
