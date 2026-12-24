---
title: Security Groups
aliases: [security group, inbound rules]
tags: [aws, ec2, security, networking]
created: 2026-10-17
related: ["[[03-ENI]]", "[[05-Security-Group-vs-NACL]]"]
---

# Security Groups

## 基本功能

- **Firewall 角色**：充當 EC2 instance 的虛擬 firewall，規範哪些 **Ports** 可以被訪問，以及授權的 **IP ranges**（IPv4 與 IPv6）。
- **流量控制**：管理指向 instance 的 **Inbound traffic**，以及從 instance 發出的 **Outbound traffic**。
- **運作位置**：Security Group 運作於 EC2 instance **之外**。流量被攔截的話，instance 本身完全收不到。

![Inbound rules 範例：HTTP TCP 80 來源 0.0.0.0/0（test http page）、SSH TCP 22 來源 122.149.196.85/32、Custom TCP 4567 來源 0.0.0.0/0（java app）](images/security-group-inbound-example.png)

- `0.0.0.0/0` = 任何 IP。
- SSH 只允許一個 IP（`122.149.196.85/32`，`/32` = 單一 IP）。

---
## Security Group 綁在 ENI 上，不是綁在 EC2 上

在 Console 看起來是直接為 EC2 挑選 Security Group，但這只是介面設計。在底層，網絡安全策略是實施在**網路卡 (ENI)** 上的。

因此可以做到：

- 一台 EC2 掛多張 ENI，每張用不同的 Security Group（例如對外網卡只開 80/443，對內網卡只開管理流量）。
- 容器（ECS / EKS 的 `awsvpc` 模式）每個 Task / Pod 有自己的 ENI，可以各自綁不同的 Security Group。

詳見 [../Associate/03-ENI.md](../Associate/03-ENI.md)。

---
## Security Group Rules

![Create Security Group 畫面：Inbound 分頁有 SSH 22 Anywhere（Admin access）、HTTP 80 Anywhere（Web traffic）、HTTPS 443 Custom 0.0.0.0/0（Secure web traffic）](images/security-group-create.png)

| 特性 | 說明 |
|---|---|
| **只有 Allow 規則（白名單）** | 無法像傳統防火牆寫「Deny 某某 IP」。沒有明確放行的流量會自動被阻擋 (Drop) |
| **Stateful** | 允許了某 IP 的 Inbound 流量，EC2 回應該 IP 的 Outbound 流量會**自動被允許**，不需要另寫 outbound rule。防火牆會記住連線狀態 |

和 NACL（stateless、可寫 Deny）的比較見 [../../VPC/05-Security-Group-vs-NACL.md](../../VPC/05-Security-Group-vs-NACL.md)。

---
### Inbound vs Outbound

- **Inbound**：任何電腦向這台 server 發送 data / request。
- **Outbound**：這台 server 向任何電腦 / server 發送 data / request。

Rules 主要以 port 區分：

![Inbound rules 編輯畫面：SSH TCP 22 Custom 0.0.0.0/0、HTTP TCP 80 Custom 0.0.0.0/0](images/security-group-inbound-edit.png)

---
## Troubleshooting

```mermaid
flowchart TD
    Q["連不上 EC2 上的應用程式"] --> T{"錯誤訊息？"}
    T -->|"Time out"| SG["Security Group 設定問題<br>例：沒有放行 port 22 / 80"]
    T -->|"Connection refused"| APP["應用程式層級錯誤<br>或服務尚未啟動"]
```

- **Time out** = 封包被 Security Group 擋了，根本沒到 instance → 檢查 inbound rules。
- **Connection refused** = 封包到了 instance，但沒有程式在聽那個 port → Security Group 沒問題，檢查應用程式。
