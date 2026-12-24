---
title: Security Group vs NACL
aliases: [NACL, Network ACL]
tags: [aws, vpc, networking, security]
created: 2026-12-21
related: ["[[01-VPC-Basics]]", "[[03-Security-Groups]]"]
---

# Security Group vs NACL

| 特性 | **Security Group (SG)** | **Network ACL (NACL)** |
|---|---|---|
| **作用層級** | **Instance** 層級（EC2 的虛擬防火牆，實際綁在 ENI 上） | **Subnet** 層級（整個 subnet 的防火牆） |
| **狀態** | **Stateful**：允許了 inbound 請求，outbound 回應自動被允許 | **Stateless**：inbound 和 outbound 都必須明確定義 |
| **規則** | **只支援 Allow**（其他預設全部拒絕） | 支援 **Allow 和 Deny** |
| **評估方式** | 所有規則都評估後才決定是否放行 | 按**規則編號由小到大**依序處理，第一條符合的規則生效 |

Security Group 的細節見 [../EC2/Basics/03-Security-Groups.md](../EC2/Basics/03-Security-Groups.md)。

> [!note] 和原筆記的差異
> 原筆記寫 NACL 規則按 "chronological numerical order" 處理。NACL 是按**規則編號**的大小順序（lowest number first），和建立時間無關，所以這裡改成「按規則編號由小到大」。
