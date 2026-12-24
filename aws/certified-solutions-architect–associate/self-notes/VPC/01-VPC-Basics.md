---
title: VPC 基礎
aliases: [VPC, CIDR, subnet]
tags: [aws, vpc, networking]
created: 2026-10-17
related: ["[[02-Internet-Gateway]]", "[[04-NAT-Gateway]]", "[[03-Route-Tables]]", "[[05-Security-Group-vs-NACL]]"]
---

# VPC 基礎

對應 slides <u>Section 25</u> [Amazon VPC](<../../slides/Phase8 - Networking/[Phase8] - [25 Amazon VPC].pdf>)（完整版 p.700–777 = split 檔第 1–78 頁）。目前涵蓋基本元件，VPC Peering、Endpoints、VPN、Direct Connect 等待補。

其他 VPC 元件各有獨立檔案：

- [02-Internet-Gateway.md](02-Internet-Gateway.md)
- [04-NAT-Gateway.md](04-NAT-Gateway.md)
- [03-Route-Tables.md](03-Route-Tables.md)
- [05-Security-Group-vs-NACL.md](05-Security-Group-vs-NACL.md)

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

- 每個 `/24` subnet 有 2^8 = 256 個 IP，但 AWS 會先拿走 5 個（見下面 <u>Section AWS 保留的 5 個 IP</u>）。

---
### 1.1 `/16` 和 `/24` 是指什麼？

是指 IP **前面有多少個 bits 固定不變**。剩下的 bits 可以變，用來分配給機器。

| 寫法 | 固定的部分 | 可以變的部分 | IP 數量 |
|---|---|---|---|
| `10.0.0.0/16` | 前 2 段：`10.0` | `10.0.x.x` | 2^(32−16) = 65,536 |
| `10.0.3.0/24` | 前 3 段：`10.0.3` | `10.0.3.x` | 2^(32−24) = 256 |
| `203.0.113.10/32` | 全部 | 無 | 1 |
| `0.0.0.0/0` | 無 | 全部 | 所有 IP |

> **數字越大，範圍越小**，因為固定的部分越多。

- **VPC 用 `/16`**：範圍大，最多可以切成 256 個 `/24`（`10.0.0.0/24` 到 `10.0.255.0/24`）。
- **Subnet 用 `/24`**：第 3 段用來分辨 subnet，例如 `10.0.1.x` 是 public，`10.0.3.x` 是 private。
- **`/32` 和 `/0` 的用途**：
  - `/32`：security group 只允許某一個 IP。
  - `/0`：route table 的「其他所有位址」。
- **不一定是 8 的倍數**：例如 `/20` 有 2^12 = 4,096 個 IP，只是不會剛好對齊每一段。

<br/>

>**有兩點要注意：**
>
>1. 10.0.x.x 只是這個例子的範圍。它是你建 VPC 時自己選的，也可以選 172.31.0.0/16 之類的網段。
>
>2. IP 開頭是 10.0 不代表一定在你的 VPC 裡。別人的 VPC 也可以用 10.0.0.0/16，兩個網路互相隔開，所以不會衝突。這也是 private IP 不能直接在網際網路上使用的原>因：同一個 IP 很多人都在用。

---
## 2. Subnets

VPC 涵蓋整個 Region。你把 VPC 的 CIDR 切成較小的區塊，稱為 **Subnets**，每個 subnet 綁定一個特定 **AZ**，以達成 high availability。

| | **Public Subnet** | **Private Subnet** |
|---|---|---|
| 路由 | 流量路由到 **Internet Gateway** | 沒有直接通往 Internet 的路由 |
| 放什麼 | Web servers、Load balancers | 後端數據庫、內部 application servers |
| 特性 | 可以直接收發公網流量 | 與外界隔離，提升安全 |

<br/>

> **VPC 就是 private subnet 嗎**：不是。VPC 是整個私有網路，private subnet 只是它裡面的一小塊。一個 VPC 可以同時有 public 和 private subnet：
>
> ```text
> VPC 10.0.0.0/16
> ├── Public subnet  10.0.1.0/24  ← NAT Gateway
> └── Private subnet 10.0.3.0/24  ← App Server
> ```
>
> 兩個 private 的意思不同：
> - **VPC 的 private**：這個網路是你專用的，和其他 AWS 客戶隔開。
> - **Private subnet 的 private**：這個 subnet 沒有直接通往 Internet 的路由。
>
> Subnet 是 public 還是 private，由 [route table](03-Route-Tables.md) 的 `0.0.0.0/0` 指向哪裡決定：
> - **Public**：指向 Internet Gateway。
> - **Private**：指向 NAT Gateway，或沒有這條路由。
>
> CloudFront 的「**VPC origin**」是功能名稱，意思是 CloudFront 可以連到 VPC 裡沒有公開的機器，不是指 VPC 等於 private subnet。例子見 [04-NAT-Gateway.md](04-NAT-Gateway.md) <u>Section 2</u>。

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
