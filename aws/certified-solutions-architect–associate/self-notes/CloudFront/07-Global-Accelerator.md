---
title: Global Accelerator
aliases: [AWS Global Accelerator, Anycast IP, Unicast IP]
tags: [aws, global-accelerator, networking]
created: 2026-12-23
related: ["[[01-CloudFront-Basics]]", "[[03-Caching]]", "[[05-Security]]"]
---

# Global Accelerator

> [!note] 查證日期：2026-12-23
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，遊戲伺服器和 IP 是示意。AsistAI 用不到這個服務。

---
## TL;DR

- **Global Accelerator** 給你 2 個固定 IP，使用者從最近的 edge location 進入 AWS 網路，再到你的伺服器。
- 它**不 cache**，只是令路線更快、更穩定。
- 支援 **TCP 和 UDP**，不只 HTTP。
- 選法：要 cache 用 CloudFront；要固定 IP、非 HTTP、或跨 region 快速切換，用 Global Accelerator。

---
## 1. 倫敦玩家連新加坡的遊戲伺服器

遊戲用 UDP，每一刻的資料都不同，cache 幫不上忙。慢在路上：

```mermaid
flowchart LR
    P["倫敦玩家"] -.->|"沒有用：經公共網路，轉很多站"| G["新加坡：遊戲伺服器"]
    P -->|"有用：很短的公共網路"| E["倫敦 edge location"]
    E -->|"AWS 自己的網路"| G
```

- 距離沒有變短，但大部分路程改走 AWS 的網路，避開公共網路的塞車。

---
## 2. 兩個 IP，怎麼令每個人都連到最近的節點？

靠 **Anycast IP**：

| | Unicast IP | Anycast IP |
|---|---|---|
| 一個 IP 屬於 | 一台伺服器 | 很多台伺服器，用同一個 IP |
| 連去哪裡 | 那一台 | 最近的一台 |
| 例子 | EC2 的 public IP | Global Accelerator 的 2 個 IP |

倫敦和東京的玩家都連 `203.0.113.10`（示意），倫敦的進倫敦節點，東京的進東京節點。

- **為什麼有 2 個**：來自兩個獨立的 network zone，一個連不到，client 可以改用另一個 **[文件]**。
- IP 會一直不變，但**刪除 accelerator 就會失去** **[文件]**。
- 開了 dual-stack 會再多 2 個 IPv6，共 4 個 **[文件]**。

---
## 3. 後面可以接什麼？

- **Endpoint**：ALB、NLB、EC2、Elastic IP，可以分佈在多個 region **[文件]**。
- ALB 和 EC2 可以放在 private subnet，不用 public IP，但 VPC 要有 Internet Gateway **[文件]**。
- **Health check**：endpoint 壞了，不到 1 分鐘就停止送流量過去 **[文件]**，新連線改去其他健康的 endpoint。

```mermaid
flowchart LR
    U["使用者：203.0.113.10"] --> GA["Global Accelerator"]
    GA -.->|"health check 失敗：停止"| SG["新加坡 ALB"]
    GA -->|"新連線改來這裡"| TK["東京 ALB"]
```

> **為什麼比改 DNS 快**：改 DNS 後，使用者的裝置可能仍然 cache 舊 IP。Global Accelerator 的 IP 不變，只改後面的路線 **[文件]**。

---
## 4. 和 CloudFront 的比較

兩個都用 AWS 的 edge location，也都有 Shield 防護。

| | CloudFront | Global Accelerator |
|---|---|---|
| Cache | ✅ | ❌ 每次都去到你的伺服器 |
| Protocol | HTTP / HTTPS（包括 WebSocket） | TCP、UDP |
| 固定 IP | 一般用網域，不用固定 IP | ✅ 2 個 |
| Origin 不在 AWS | ✅ | ❌ 不能直接接 **[文件]** |
| 適合 | 網頁、圖片、影片、API | 遊戲（UDP）、IoT（MQTT）、VoIP |

**看題目的關鍵字**：

| 題目說 | 選 |
|---|---|
| 靜態內容、cache、減輕 origin 負擔 | CloudFront |
| UDP、遊戲、VoIP | Global Accelerator |
| 客戶的防火牆只准固定 IP | Global Accelerator |
| HTTP，但要跨 region 快速 failover | Global Accelerator |

---
## 5. 費用

- 每個 accelerator 每小時 USD 0.025 **[文件]**：0.025 × 720 小時 = 每月 USD 18，**停用了也要付，直到刪除**。
- 流量另外按 GB 收費，是在一般流量費之上再加 **[文件]**。
- Public IPv4 也要另外收費 **[文件]**。

> AsistAI 用不到：它是 HTTP 網站，只有一個 region，CloudFront 已經足夠。

<br/>

> **官方文件來源**：
> - [Global Accelerator 是什麼](https://docs.aws.amazon.com/global-accelerator/latest/dg/what-is-global-accelerator.html)、[怎麼運作](https://docs.aws.amazon.com/global-accelerator/latest/dg/introduction-how-it-works.html)、[組成部分](https://docs.aws.amazon.com/global-accelerator/latest/dg/introduction-components.html)
> - [Private subnet 的 endpoint](https://docs.aws.amazon.com/global-accelerator/latest/dg/secure-vpc-connections.html)
> - [FAQ（和 CloudFront 的分別、failover 時間）](https://aws.amazon.com/global-accelerator/faqs/)、[費用](https://aws.amazon.com/global-accelerator/pricing/)
