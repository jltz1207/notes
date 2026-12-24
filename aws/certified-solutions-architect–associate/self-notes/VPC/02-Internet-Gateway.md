---
title: Internet Gateway (IGW)
aliases: [IGW]
tags: [aws, vpc, networking]
created: 2026-12-21
related: ["[[01-VPC-Basics]]", "[[04-NAT-Gateway]]", "[[03-Route-Tables]]"]
---

# Internet Gateway (IGW)

Internet Gateway 是一個 horizontally scaled、redundant、highly available 的 VPC 元件，讓 VPC 內的資源可以和 Internet 通訊。它會為 public instances 執行 NAT（Network Address Translation）。

- 和 NAT Gateway 的分別見 [04-NAT-Gateway.md](04-NAT-Gateway.md) <u>Section 4</u>。
