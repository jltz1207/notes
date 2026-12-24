---
title: Elastic Network Interface（ENI）
aliases: [ENI, Elastic Network Interface]
tags: [aws, ec2, networking]
created: 2026-10-17
related: ["[[03-Security-Groups]]", "[[04-Hibernate]]"]
---

# Elastic Network Interface (ENI)

ENI 就是 AWS 虛擬環境中的「虛擬網路卡」（Virtual Network Interface Card）。

---
## ENI 包含什麼

建立或啟動一個 ENI 時，會綁定以下網路屬性：

| 屬性 | 說明 |
|---|---|
| **Primary Private IPv4** | 網卡在 VPC 內的身份，例如 `10.0.1.50` |
| **Secondary Private IPv4** | 一張網卡可綁多個私有 IP，適合運行多個網站或做 IP 漂移 |
| **Elastic IP / Public IP** | 可關聯一個外網 IP，讓網卡與 Internet 通訊 |
| **MAC Address** | 每張虛擬網卡都有全球唯一的硬件位址 |
| **Security Groups** | Security Group 是直接套用在 ENI 上的（見 [../Basics/03-Security-Groups.md](../Basics/03-Security-Groups.md)） |
| **Source/Destination Check** | 預設開啟。要拿 EC2 做 NAT gateway、防火牆或路由代理時，需要關閉 |

---
## ENI 綁定在單一 AZ

ENI 是 **AZ 層級**的元件，無法 attach 到其他 AZ 的 EC2。原因在於網路元件的層層包含關係：

1. **VPC**：可以跨越同一 Region 內的所有 AZ。
2. **Subnet**：**必須綁定在某一個特定 AZ**，建立時就要指定（例如 `ap-east-1a`）。
3. **ENI**：必須隸屬於某一個 Subnet，並從該 Subnet 的 CIDR 取得私有 IP。

Subnet 限制在單一 AZ，ENI 又限制在單一 Subnet，所以 ENI 一建立就固定在它所在的 AZ。

![ap-east-1 Region 內，VPC 10.0.0.0/16 跨兩個 AZ；AZ A 有 Public Subnet 10.0.1.0/24（2 台 EC2）和 Private Subnet 10.0.3.0/24（RDS），AZ B 有 Public Subnet 10.0.2.0/24 和 Private Subnet 10.0.4.0/24；AZ 之間以專屬光纖互聯，延遲小於 2ms](images/vpc-two-az-subnets.png)

---
## 用途 1：多網卡架構

依 instance type 不同，一台 EC2 可以附加多張 ENI，用來分離管理與業務流量：

| 網卡 | 連接 | 綁定的 Security Group | 用途 |
|---|---|---|---|
| ENI 1 (`eth0`) | Public Subnet | 允許 HTTP / HTTPS（80 / 443） | 接收一般用戶流量 |
| ENI 2 (`eth1`) | Private Subnet | 只允許內部管理 | SSH 維護、監控、日誌傳輸、資料庫同步、備份 |

- 高度敏感的管理流量不會暴露在外網。
- 如果 Security Group 只能綁在 EC2 上，就無法對同一台機器的不同網卡做這種隔離。

---
## 用途 2：容器化 (ECS / EKS)

- 舊式 Docker 網路模式：多個容器共享主機（EC2）的網卡與 IP，導致 **Port Conflict**，Security Group 也無法精細控制。
- 現代 AWS 容器架構（`awsvpc` 網路模式）採用 **ENI Trunking**：
  - AWS 為**每一個 Pod 或 Task 分配一張獨立的 ENI**。
  - 每個容器在 VPC 裡就像一台獨立的機器，擁有自己的私有 IP、獨立的路由，以及**專屬的 Security Group**。
  - 這些容器雖然共享同一台 EC2 的 CPU / RAM，但網路層面完全隔離，在微服務架構中提供最高層級的網路隔離。

---
## 用途 3：用 ENI 做 Failover

### 為什麼不用 DNS 切換

傳統機房的 failover，通常要更新 **DNS 紀錄**把流量導到備用 server。但 DNS 有 **TTL（Time to Live，快取存活時間）**：即使改了 DNS，客戶端、瀏覽器、下游微服務在快取過期前，依然會連到已經死機的舊 IP，造成服務中斷。

---
### 圖解

ENI 可以從一台 EC2 **Detach**，再 **Attach** 到**同一 AZ** 內的另一台 EC2。網卡上的私有 IP、Public / Elastic IP、Security Group 規則都會跟著網卡一起轉移。

```mermaid
sequenceDiagram
    participant U as 上游服務（寫死 10.0.1.50）
    participant ENI as eni-0123456789（10.0.1.50）
    participant A as Instance-A（主機）
    participant B as i-9876543210（備用機，同一 AZ）
    U->>ENI: 請求送往 10.0.1.50
    ENI->>A: 轉給 Instance-A
    Note over A: ❌ Instance-A Crash
    ENI-->>A: ① detach-network-interface
    ENI->>B: ② attach-network-interface（device-index 1）
    Note over ENI,B: AWS SDN 自動更新底層路由，IP 與 SG 跟著網卡走
    U->>ENI: 請求照樣送往 10.0.1.50
    ENI->>B: 改由 i-9876543210 處理
```

- 上游服務的目的地 IP 從頭到尾都是 `10.0.1.50`，不需要改設定，也不需要重新解析 DNS。
- 前提是備用機和 ENI 在同一個 AZ（見上面 <u>Section ENI 綁定在單一 AZ</u>）。

---
### 三個技術優勢

| 優勢 | 說明 |
|---|---|
| **A. 秒級生效，無需變更客戶端配置** | 上游應用程式（API gateway、load balancer、其他微服務）只需寫死同一個私有 IP。主機故障時直接把網卡移到備用機，對上游而言目的地 IP 沒變 |
| **B. AWS 底層自動更新 ARP 與路由表** | ENI 移動時，AWS 的軟件定義網絡 (SDN) 立即更新內部交換機的對應表，把發往該私有 IP 的封包重新導向 (reroute) 到新 instance 所在的宿主機。免去在 Linux 內手動發送 Gratuitous ARP 的步驟 |
| **C. Security Group 與網路策略無縫繼承** | Security Group 直接套用在 ENI 上，網卡移過去後防火牆規則維持不變，新機器不需要重新配置 |

---
### 怎麼操作

```bash
# ① detach：把 ENI 從故障的主機拔下
aws ec2 detach-network-interface --attachment-id eni-attach-xxxxxx

# ② attach：插到同一 AZ 的備用機
aws ec2 attach-network-interface \
  --network-interface-id eni-0123456789 \
  --instance-id i-9876543210 \
  --device-index 1
```

- `--attachment-id`：ENI 和原本 instance 之間的 attachment ID（`eni-attach-` 開頭）。
- `--device-index 1`：在新 instance 上作為第二張網卡（`eth1`）；`0` 是 primary 網卡，不能被 detach。

> [!note] 和原筆記的差異
> 原筆記寫的是 `--association-id eni-assoc-xxxxxx`。`detach-network-interface` 的參數是 `--attachment-id`（值為 `eni-attach-…`）；`--association-id` 是 Elastic IP 解除關聯 (`disassociate-address`) 用的。（引自 AWS CLI 文件，未實測）
