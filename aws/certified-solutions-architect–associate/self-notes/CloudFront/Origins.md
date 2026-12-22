---
title: CloudFront 的 origin 類型
aliases: [CloudFront origin, S3 origin, custom origin, VPC origin, OAC, origin group]
tags: [aws, cloudfront, origin, networking]
created: 2026-12-22
related: [CloudFront-Basics.md, Behaviors.md, Caching.md, ../VPC/VPC-Basics.md]
---

# CloudFront 的 origin 類型

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，`api.my-server.com` 是示意。

---

## TL;DR

- **Origin** 是內容的真正來源：CloudFront 沒有 cache 時，就去那裡拿。
- 常用的有三種：S3 origin、custom origin、VPC origin。
- 選哪一種，看 CloudFront 是**經公開網址**還是**私有連線**去連它。
- Origin 不在 AWS 也可以，但通常要有公開網址。

---

## Origin 是什麼？

**Origin 是內容的真正來源**，也就是 CloudFront 沒有 cache 時，要去拿內容的地方。

```mermaid
flowchart LR
    U["使用者"] -->|"GET /index.html"| CF["CloudFront 節點"]
    CF -.->|"有 cache：直接回傳，S3 不知道有這個 request"| U
    CF -->|"沒有 cache：去 origin 拿"| S3["Origin：S3 的 index.html"]
```

| | CloudFront | Origin |
|---|---|---|
| 放的是 | 副本，會過期 | 正本 |
| 內容不見了 | 再去 origin 拿 | 真的沒有了 |
| 更新內容時 | 等過期，或做 invalidation | 在這裡改 |

- 一個 distribution 可以有多個 origin，由 **[behavior](Behaviors.md)** 決定哪個路徑送去哪個。例如 `/*` 去 S3，`/api/*` 去 EC2。

> **不是 CORS 的 origin**：CORS 的 origin 是網址的「協定 + 網域 + port」，例如 `https://app.example.com`。

---

## 1. 三種 origin

| 類型 | 用在哪裡 | 怎麼不讓人繞過 CloudFront |
|---|---|---|
| **S3 origin** | S3 bucket 裡的檔案 | **OAC**：bucket 只允許你的 distribution 來讀 |
| **Custom origin** | 有公開網址的 HTTP / HTTPS 伺服器 | Secret header：後端沒看到就拒絕 |
| **VPC origin** | Private subnet 裡的 EC2、ALB、NLB **[文件]** | 沒有 public IP，外面連不到 |

> OAC 不只用於 S3，也支援 Lambda function URL、MediaStore、MediaPackage v2 **[文件]**。EC2 和 ALB 不能用 OAC。

---

## 2. AsistAI 用哪一種？

```mermaid
flowchart LR
    CF["CloudFront：app.example.com"] -->|"S3 origin + OAC"| S3["S3：React 網頁"]
    CF -->|"方案 A：custom origin，HTTPS"| A["EC2：public subnet"]
    CF -->|"方案 B：VPC origin，私有連線"| B["EC2：private subnet"]
```

- 部署計劃裡待決定的 A / B，就是選 custom origin 還是 VPC origin。比較見 [aws-deployment-explained.md](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md) <u>Section 4</u>。
- **同一種服務可以是不同的 origin**：EC2 是哪一種，看 CloudFront 怎麼連它。

---

## 3. 應用程式不在 AWS

FastAPI 放在公司機房或其他雲端，把 custom origin 填成它的網址就可以 **[文件]**：

```mermaid
flowchart LR
    U["使用者"] --> CF["CloudFront：app.example.com"]
    CF -->|"custom origin"| M["https://api.my-server.com（不在 AWS）"]
```

| | Origin 在 AWS | Origin 在其他地方 |
|---|---|---|
| Cache、HTTPS、behavior | ✅ | ✅ |
| 可以完全不公開 | ✅ OAC 或 VPC origin | ❌ 通常要有公開網址 |
| Origin → CloudFront 的流量費 | 免費 **[文件]** | 由那邊的供應商決定 |

---

## 4. 容易踩的坑

- **S3 website endpoint 是 custom origin，不是 S3 origin** **[文件]**。
  - 它不能用 OAC（推論：文件只列出一般的 S3 origin）。
  - React build 要用一般的 bucket endpoint，不要開 static website hosting。
- **Origin group 不是新的類型**：它把兩個 origin 組成一組，主要的失敗時改用備用的。
  - 只對 `GET`、`HEAD`、`OPTIONS` 有效 **[文件]**，所以 `POST /api/v1/chats/chat` 不會自動切換。

> **官方文件來源**：
> - [Various origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistS3AndCustomOrigins.html)
> - [限制存取 AWS origin（OAC）](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-origin.html)
> - [VPC origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.html)
> - [Origin failover](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/high_availability_origin_failover.html)
> - [Pricing](https://aws.amazon.com/cloudfront/pricing/)
