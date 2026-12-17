# VPC 基礎

對應 slides §25 [Amazon VPC](<../../slides/Phase8 - Networking/[Phase8] - [25 Amazon VPC].pdf>)（完整版 p.700–777 = split 檔第 1–78 頁）。目前涵蓋基本元件，VPC Peering、Endpoints、VPN、Direct Connect 等待補。

---
## VPC 是什麼

**VPC (Virtual Private Cloud)** 是你在 AWS cloud 中私有、隔離的區塊。你在自己定義和控制的虛擬網絡內啟動 AWS 資源。

---
## 圖解

![us-east-1 Region 內的 VPC（CIDR 10.0.0.0/16）跨 AZ-A 和 AZ-B：Public Subnet 10.0.1.0/24 和 10.0.2.0/24 放 Web Server，經 Internet Gateway 連外；Private Subnet 10.0.3.0/24 放 App Server、10.0.4.0/24 放 DB Server；Private Subnet 經 Public Subnet 的 NAT Gateway 出網；每個 instance 有 Security Group，每個 subnet 有 Network ACL；Public RT 指向 IGW，Private RT 指向 NAT GW](images/vpc-architecture.png)

- 整張圖用同一組網段：VPC `10.0.0.0/16` 切出 4 個 `/24` subnet，下面各節都沿用這組例子。
- 對外流量走 IGW，private subnet 的對外流量繞經 NAT Gateway，外界不能主動連進 private subnet。

---
## 1. CIDR Block（IP 位址範圍）

建立 VPC 時必須用 **CIDR (Classless Inter-Domain Routing)** 表示法分配一個 IPv4 範圍，例如 `10.0.0.0/16`。這定義了資源可以使用的私有 IP 總量。

- IP 位址由 32 個 bits 組成，分成 4 段（octets），每段 8 bits（例如 `10 . 0 . 0 . 0`）。
- `10.0.0.0`（Base Address）：網絡的起點。
- `/16`（Subnet Mask / Prefix Length）：前 16 bits 被鎖定，代表 **Network ID**；剩下 32 − 16 = 16 bits 可以分配給資源（例如 EC2），即 **Host ID**。
- 因為前 16 bits 被鎖定，這個網絡內所有 IP 都**必須以 `10.0.` 開頭**，後兩段可以變。

$$\text{Total IPs} = 2^{(32-16)} = 2^{16} = 65{,}536$$

```mermaid
flowchart LR
    V["VPC 10.0.0.0/16<br>65,536 個 IP<br>固定 10.0.x.x"] --> A["10.0.1.0/24<br>Public Subnet AZ-A"]
    V --> B["10.0.2.0/24<br>Public Subnet AZ-B"]
    V --> C["10.0.3.0/24<br>Private Subnet AZ-A"]
    V --> D["10.0.4.0/24<br>Private Subnet AZ-B"]
```

- 每個 `/24` subnet 有 2^8 = 256 個 IP，但 AWS 會先拿走 5 個（見下面 §AWS 保留的 5 個 IP）。

---
## 2. Subnets

VPC 涵蓋整個 Region。你把 VPC 的 CIDR 切成較小的區塊，稱為 **Subnets**，每個 subnet 綁定一個特定 **AZ**，以達成 high availability。

| | **Public Subnet** | **Private Subnet** |
|---|---|---|
| 路由 | 流量路由到 **Internet Gateway** | 沒有直接通往 Internet 的路由 |
| 放什麼 | Web servers、Load balancers | 後端數據庫、內部 application servers |
| 特性 | 可以直接收發公網流量 | 與外界隔離，提升安全 |

---
## 3. Internet Gateway (IGW)

Internet Gateway 是一個 horizontally scaled、redundant、highly available 的 VPC 元件，讓 VPC 內的資源可以和 Internet 通訊。它會為 public instances 執行 NAT（Network Address Translation）。

---
## 4. NAT Gateway

Private subnet 內的 EC2 需要從 Internet 下載軟件 patch 時，不能直接用 IGW。做法是在 **public** subnet 部署一個 **NAT Gateway**：

```mermaid
flowchart LR
    APP["App Server<br>Private Subnet 10.0.3.0/24"] -->|"① 下載 patch 的 outbound 請求"| NAT["NAT Gateway<br>Public Subnet 10.0.1.0/24"]
    NAT -->|"② 隱藏私有 IP 後轉出"| IGW["Internet Gateway"]
    IGW --> NET["Internet"]
    NET -.->|"❌ 不能主動發起 inbound 連線"| APP
```

- NAT Gateway 只放行由 private instance 主動發起的連線及其回應；Internet 無法主動連進來。

---
## 5. Route Tables

Route table 包含一組規則（routes），決定 subnet 或 gateway 的流量往哪裡走。VPC 內**每個 subnet 都必須關聯一個 route table**。

| Route Table | 規則（見上面的圖） |
|---|---|
| Public RT | `0.0.0.0/0` → IGW |
| Private RT | `0.0.0.0/0` → NAT GW |

---
## AWS 保留的 5 個 IP

把 `10.0.0.0/16` 分配給 VPC，並不代表 65,536 個位址都能給 EC2 或數據庫用。**AWS 在每個 subnet 自動保留 5 個 IP** 作內部網絡管理。

例：subnet `10.0.0.0/24`，AWS 鎖定：

| IP | 用途 |
|---|---|
| `10.0.0.0` | Network address |
| `10.0.0.1` | VPC router |
| `10.0.0.2` | Amazon-provided DNS server |
| `10.0.0.3` | AWS 保留作未來用途 |
| `10.0.0.255` | Network broadcast address（AWS VPC 不支援傳統 broadcast，但這個位址仍保留） |

- 所以一個 `/24` subnet 實際可用的是 256 − 5 = **251** 個 IP。

---
## Security Group vs NACL

| 特性 | **Security Group (SG)** | **Network ACL (NACL)** |
|---|---|---|
| **作用層級** | **Instance** 層級（EC2 的虛擬防火牆，實際綁在 ENI 上） | **Subnet** 層級（整個 subnet 的防火牆） |
| **狀態** | **Stateful**：允許了 inbound 請求，outbound 回應自動被允許 | **Stateless**：inbound 和 outbound 都必須明確定義 |
| **規則** | **只支援 Allow**（其他預設全部拒絕） | 支援 **Allow 和 Deny** |
| **評估方式** | 所有規則都評估後才決定是否放行 | 按**規則編號由小到大**依序處理，第一條符合的規則生效 |

Security Group 的細節見 [../EC2/Basics/Security-Groups.md](../EC2/Basics/Security-Groups.md)。

> [!note] 和原筆記的差異
> 原筆記寫 NACL 規則按 "chronological numerical order" 處理。NACL 是按**規則編號**的大小順序（lowest number first），和建立時間無關，所以這裡改成「按規則編號由小到大」。
