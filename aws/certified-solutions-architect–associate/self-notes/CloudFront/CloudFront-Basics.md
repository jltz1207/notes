---
title: CloudFront 基礎
aliases: [CloudFront, CDN]
tags: [aws, cloudfront, cdn, networking]
created: 2026-12-21
related: [../VPC/VPC-Basics.md, ../../../plan/asistapp-aws-deployment/aws-deployment-explained.md]
---

# CloudFront 基礎

對應 slides §13 [CloudFront & Global Accelerator](<../../slides/Phase4 - S3 與 Content Delivery/[Phase4] - [13 CloudFront & Global Accelerator].pdf>)。目前只涵蓋基本概念，Global Accelerator、signed URL 等待補。

> [!note] 沒有在 AWS 上實測
> 例子來自 [AsistAI 部署計劃](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md)，網域 `app.example.com` 是示意。

## TL;DR

- **CloudFront** 是 AWS 的 CDN（Content Delivery Network，內容傳遞網路）。
- 它做兩件事：在靠近使用者的地方 cache 檔案，以及當入口，把 request 轉到正確的地方。
- 它是全球服務，**不在你的 VPC 裡面**。

---

## 1. 香港使用者開網頁，檔案從哪裡來？

CloudFront 在世界各地有很多 **edge location**（節點）。使用者連到就近的節點，不是直接連到你的伺服器。

```mermaid
flowchart LR
    U1["第 1 個香港使用者"] -->|"GET /index.html"| E["香港 edge location"]
    E -->|"cache 沒有，去拿一次"| S3["S3：index.html"]
    U2["第 2 個香港使用者"] -->|"GET /index.html"| E
    E -.->|"cache 有，直接回傳"| U2
```

- 第 2 個使用者不用等 S3，速度較快，S3 的負擔也較少。

---

## 2. 同一個網域，送去不同地方

CloudFront 也是入口，按路徑把 request 轉走：

```mermaid
flowchart LR
    U["使用者"] -->|"HTTPS"| CF["CloudFront：app.example.com"]
    CF -->|"/*（會 cache）"| S3["S3：React 網頁"]
    CF -->|"/api/*（不 cache，只轉發）"| EC2["EC2：FastAPI"]
```

| 名詞 | 意思 | 例子 |
|---|---|---|
| **Distribution** | 你建立的一個 CloudFront 設定 | 整個 `app.example.com` |
| **Origin** | 內容的真正來源 | S3、EC2 |
| **Behavior** | 哪個路徑送去哪個 origin、要不要 cache | `/*`、`/api/*` |

**好處**：
- **不用處理 CORS**：網頁和 API 在同一個網域。
- **HTTPS**：使用者到 CloudFront 這段的憑證由 ACM 提供和自動更新。
- **保護後面的機器**：S3 不用公開，EC2 可以設成只接受 CloudFront 的連線。

---

## 3. 要注意什麼

- **更新前端後，使用者可能還看到舊版**，因為節點還有 cache。
  - 部署後要做 **invalidation**，叫 CloudFront 丟掉舊的 `index.html`。
- **API 不要 cache**，否則 A 的回應可能送給 B。
- **怎麼連到 VPC 裡的 EC2 要另外設計**，因為 CloudFront 在 VPC 外面。
  - 兩個方案的比較見 [aws-deployment-explained.md](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md) <u>Section 4</u>。

> S3、`Authorization` header、SSE timeout 的設定細節，見同一篇的 <u>Section 2</u>、<u>Section 3</u>、<u>Section 7</u>。
