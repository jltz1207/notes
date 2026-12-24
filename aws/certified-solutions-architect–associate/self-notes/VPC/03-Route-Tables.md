---
title: Route Tables
aliases: [Route Table, RT]
tags: [aws, vpc, networking]
created: 2026-12-21
related: ["[[01-VPC-Basics]]", "[[02-Internet-Gateway]]", "[[04-NAT-Gateway]]"]
---

# Route Tables

Route table 包含一組規則（routes），決定 subnet 或 gateway 的流量往哪裡走。VPC 內**每個 subnet 都必須關聯一個 route table**。

| Route Table | 規則 |
|---|---|
| Public RT | `0.0.0.0/0` → IGW |
| Private RT | `0.0.0.0/0` → NAT GW |

- 整體架構圖見 [01-VPC-Basics.md](01-VPC-Basics.md) 的「圖解」。
- `0.0.0.0/0` 的意思見 [01-VPC-Basics.md](01-VPC-Basics.md) <u>Section 1.1</u>。
