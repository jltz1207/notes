---
title: CloudFront 基礎
aliases: [CloudFront, CDN, Distribution, Behavior]
tags: [aws, cloudfront, cdn, networking]
created: 2026-12-21
related: [Behaviors.md, Caching.md, Origins.md, ../VPC/VPC-Basics.md]
---

# CloudFront 基礎

> [!note] 查證日期：2026-12-22
> - 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。
> - `app.example.com` 是示意，來自 [AsistAI 部署計劃](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md)，還沒在 AWS 上實測。

---

## TL;DR

- **CloudFront** 是 AWS 的 CDN（Content Delivery Network，內容傳遞網路）。
- 它做兩件事：
  - 在靠近使用者的地方 **cache** 內容，見 [Caching.md](Caching.md)。
  - 當**入口**，把 request 轉到正確的 origin，見 [Origins.md](Origins.md)。
- 應用程式**不一定要放在 AWS**，也可以用 CloudFront。

---

## 1. 同一個網域，送去不同地方

使用者只看到 `app.example.com`，CloudFront 按路徑把 request 轉走：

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
| **Behavior** | 哪個路徑送去哪個 origin、要不要 cache，見 [Behaviors.md](Behaviors.md) | `/*`、`/api/*` |

**好處**：
- **不用處理 CORS**：網頁和 API 在同一個網域。
- **HTTPS**：使用者到 CloudFront 這段的憑證由 ACM 提供和自動更新。
- **保護後面的機器**：S3 不用公開，EC2 可以設成只接受 CloudFront 的連線。

---

## 2. CloudFront 和 AWS 是什麼關係？

CloudFront 是 AWS 的其中一項服務，和 EC2、S3 一樣，用同一個 AWS 帳號和帳單。

| 問題 | 答案 |
|---|---|
| 應用程式一定要在 AWS 嗎？ | 不用，origin 可以是其他地方的伺服器 **[文件]** |
| 使用者要有 AWS 帳號嗎？ | 不用，他們只是開一個普通網址 |
| 用 AWS 一定要用 CloudFront 嗎？ | 不用，使用者也可以直接連 EC2 |
| 要選 region 嗎？ | 不用，它的節點分佈在世界各地 |

> CloudFront **不在你的 VPC 裡面**：VPC 屬於某一個 region，CloudFront 是全球網路。所以它怎麼連到 VPC 裡的 EC2 要另外設計，見 [Origins.md](Origins.md) <u>Section 2</u>。

<br/>

> **CloudFront 會自動加速所有網站嗎**：不會，要符合兩個條件。
> - 網站的擁有者建立了 distribution，並指定 origin。
> - Request 經過這個 distribution 的網域。直接連 EC2 的 IP，就不經過 CloudFront。
>
> 其他公司也有同類的 CDN，例如 Cloudflare、Akamai、Fastly。

---

## 3. 在 AsistAI 部署裡的設定

這些坑和 CloudFront 有關，細節在 [aws-deployment-explained.md](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md)：

- 轉發 `Authorization` header：<u>Section 2</u>
- SPA 路由不要用 custom error response：<u>Section 3</u>
- CloudFront 怎麼連到 EC2：<u>Section 4</u>
- SSE 的 30 秒 timeout：<u>Section 7</u>

> **官方文件來源**：[Various origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistS3AndCustomOrigins.html)
