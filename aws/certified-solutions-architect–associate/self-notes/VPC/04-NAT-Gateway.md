---
title: NAT Gateway
aliases: [NAT GW, Network Address Translation]
tags: [aws, vpc, networking, nat]
created: 2026-12-21
related: ["[[01-VPC-Basics]]"]
---

# NAT Gateway

> [!note] 查證日期：2026-12-21
> 標 **[文件]** 的說法對照過 AWS 官方文件（來源在文末）。沒有在 AWS 上實測，IP 是示意。

---
## TL;DR

- **NAT Gateway** 讓 private subnet 的機器主動連出去，但外面不能主動連進來。
- 它放在 **public** subnet，再經 Internet Gateway（IGW）出去。
- 按時間和流量收費，閒著也要付錢。

---
## 1. EC2 沒有 public IP，怎麼呼叫 Gemini？

例子是 [AsistAI 部署](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md) <u>Section 4</u> 的方案 B：EC2 放在 private subnet，但聊天功能要呼叫 Gemini API。

`10.0.3.15` 是 private IP，網際網路上沒有路可以回到它。所以要有人代它出去，這就是 **NAT（Network Address Translation，網路位址轉換）**：

```mermaid
flowchart LR
    EC2["EC2：10.0.3.15<br>Private subnet 10.0.3.0/24"] -->|"1. 來源 10.0.3.15"| NAT["NAT Gateway<br>Public subnet 10.0.1.0/24"]
    NAT -->|"2. 來源換成 NAT 的位址"| IGW["Internet Gateway"]
    IGW -->|"3. 來源 203.0.113.10"| G["Gemini API"]
    X["外面的人"] -.->|"主動連 203.0.113.10：丟掉"| NAT
```

- Gemini 只看到 `203.0.113.10`（NAT Gateway 的 Elastic IP）。
- 回應沿原路回來。NAT Gateway 記得這條連線是誰開的，所以會轉回 `10.0.3.15`。

<br/>

> **圖中的虛線「主動連 203.0.113.10：丟掉」是什麼意思**：外面的人想主動連 EC2，但在 NAT Gateway 就被擋下來，所以箭頭沒有通到 EC2。
>
> 外面的人只看得到 `203.0.113.10`，看不到 `10.0.3.15`。
>
> **為什麼 Gemini 的回應進得來，外面的人卻不行？** 因為 NAT Gateway 會記下 EC2 開過的連線（port 是示意）：
>
> | 誰開的連線 | NAT Gateway 的紀錄 |
> |---|---|
> | `10.0.3.15` → Gemini | 用 port 5001 代它送出 |
>
> 之後有兩種封包到達 `203.0.113.10`：
> - **Gemini 的回應，送到 port 5001**：查到紀錄，轉給 `10.0.3.15`。✅
> - **外面的人主動連進來**：查不到紀錄，不知道要轉給誰，所以丟掉。EC2 完全不會收到。❌
>
> 重點是**誰先開始連線**：EC2 先開始，回應就進得來；外面先開始，就進不來。

---
### 1.1 另一個例子：下載軟件 patch

Private subnet 內的 EC2 需要從 Internet 下載軟件 patch 時，不能直接用 [IGW](02-Internet-Gateway.md)。做法是在 **public** subnet 部署一個 **NAT Gateway**：

```mermaid
flowchart LR
    APP["App Server<br>Private Subnet 10.0.3.0/24"] -->|"① 下載 patch 的 outbound 請求"| NAT["NAT Gateway<br>Public Subnet 10.0.1.0/24"]
    NAT -->|"② 隱藏私有 IP 後轉出"| IGW["Internet Gateway"]
    IGW --> NET["Internet"]
    NET -.->|"❌ 不能主動發起 inbound 連線"| APP
```

- NAT Gateway 只放行由 private instance 主動發起的連線及其回應；Internet 無法主動連進來。

---
## 2. 使用者的 request 不經過 NAT

方案 B 有兩條方向相反的路：

```mermaid
flowchart LR
    U["使用者"] -->|"POST /api/v1/chats/chat"| CF["CloudFront"]
    CF -->|"進來：VPC origin"| EC2["EC2：10.0.3.15"]
    EC2 -->|"出去：NAT Gateway"| G["Gemini / Groq / Tavily"]
```

- **進來**：CloudFront 經 VPC origin 連到 EC2。聊天的回答也從這條路回去。
- **出去**：只有 EC2 自己發起的連線才走 NAT。

所以沒有 NAT 時，網頁打得開、API 也收得到 request，但一呼叫 LLM 就會 timeout（推論）。

方案 A 不需要 NAT：EC2 有 public IP，直接經 IGW 出去。

---
## 3. 怎麼設定

1. 在 **public** subnet 建 NAT Gateway，並綁一個 Elastic IP **[文件]**。
2. 改 private subnet 的 route table，加一條 `0.0.0.0/0` → NAT Gateway。

| Route table | `10.0.0.0/16` | `0.0.0.0/0` |
|---|---|---|
| Public subnet | local | Internet Gateway |
| Private subnet | local | **NAT Gateway** |

- `0.0.0.0/0` 是「其他所有位址」：不在 VPC 裡的都往這裡送。
- 常見錯誤：把 NAT Gateway 建在 private subnet。它自己也出不去，EC2 就連不到網際網路。

---
## 4. 和 Internet Gateway 的分別

| | Internet Gateway | NAT Gateway |
|---|---|---|
| 給誰用 | 有 public IP 的機器 | 只有 private IP 的機器 |
| 方向 | 進出都可以 | 只能由內部主動連出 |
| 放在哪 | 掛在 VPC 上 | Public subnet 裡 |
| 費用 | 本身不收費 | 按小時和流量收費 |

> NAT Gateway 不是取代 IGW，它自己也要靠 IGW 出去。

---
## 5. 限制和費用

- **費用**：0.045 × 730 小時 = 約 USD 33 / 月，每 GB 另收 USD 0.045。單價是 Ohio region 的例子 **[文件]**，其他 region 可能不同。
- **綁定一個 AZ**：那個 AZ 壞了，其他 AZ 共用它的機器也會斷網 **[文件]**。要 high availability，就每個 AZ 各建一個，費用也會倍增。
- **不能掛 security group** **[文件]**：要控制流量，用 EC2 的 security group 或 subnet 的 NACL。

> **官方文件來源**：
> - [NAT gateways](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html)
> - [NAT gateway basics](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-basics.html)
> - [NAT gateway use cases](https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-scenarios.html)
> - [VPC pricing](https://aws.amazon.com/vpc/pricing/)
