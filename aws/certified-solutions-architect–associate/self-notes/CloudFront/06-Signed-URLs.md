---
title: CloudFront 的 signed URL 和 signed cookies
aliases: [CloudFront signed URL, signed cookies, trusted key group]
tags: [aws, cloudfront, security]
created: 2026-12-23
related: [04-Origins.md, 05-Security.md, ../S3/07-Sharing-and-Protection.md]
---

# CloudFront 的 signed URL 和 signed cookies

> [!note] 查證日期：2026-12-23
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，`/videos/*` 是示意，不在 AsistAI 的部署計劃裡。

---

## TL;DR

- OAC 只管 CloudFront 到 S3，**不管使用者是誰**。要限制使用者，用 signed URL 或 signed cookies。
- **一個檔案**用 signed URL，**很多檔案**用 signed cookies。
- 後端用 private key 簽名，CloudFront 用 public key 驗證。
- 只分享 S3 的檔案、不需要 CloudFront，用 S3 pre-signed URL 較簡單。

---

## 1. 只有付費的 Alice 可以看 `lesson-1.mp4`

```mermaid
sequenceDiagram
    participant A as Alice 的瀏覽器
    participant F as FastAPI
    participant CF as CloudFront
    participant S as S3
    A->>F: 我要看 lesson-1.mp4（JWT）
    F->>F: 檢查有沒有付費，用 private key 簽名
    F-->>A: 回傳 signed URL（10 分鐘內有效）
    A->>CF: GET /videos/lesson-1.mp4?Expires=...&Signature=...
    CF->>CF: 用 public key 檢查簽名和期限
    CF->>S: 沒有 cache 才去拿
    CF-->>A: lesson-1.mp4
```

- **「誰可以看」由你的程式決定**，CloudFront 只檢查簽名和期限。
- 有 cache 也會先檢查簽名 **[文件]**，所以沒付費的人拿不到 cache 裡的影片。

> [!warning] 拿到 URL 的人就能用
> Alice 把 URL 傳給 Bob，Bob 在期限內也看得到。所以期限要短；custom policy 也可以限制使用者的 IP **[文件]**。

---

## 2. 怎麼設定

1. 產生一對 key（RSA 2048 或 ECDSA 256 **[文件]**）。
2. Public key 上傳到 CloudFront，放進 **trusted key group**。
3. Private key 只放在後端，用來簽名。
4. 在 behavior `/videos/*` 選這個 key group。

- **以 behavior 為單位** **[文件]**：只在 `/videos/*` 設定，`/index.html` 仍然可以直接開。設在 `*`，連首頁都要簽名。
- S3 仍然要用 OAC，不然使用者可以繞過 CloudFront，直接開 S3 網址。

> 另一種 signer 是用 AWS 帳號的 key pair，AWS 建議改用 trusted key group **[文件]**。

---

## 3. Signed URL 還是 signed cookies？

| | Signed URL | Signed cookies |
|---|---|---|
| 適合 | 一個檔案，例如 `lesson-1.mp4` | 很多檔案，例如切成幾百段的 HLS 影片 |
| 網址 | 會變長，每個檔案都要簽 | 不變 |
| Client 不支援 cookie | 可以用 | 不能用 |

- 兩個都有時，CloudFront 只看 signed URL **[文件]**。

---

## 4. 和 S3 pre-signed URL 的分別

兩個都是「有期限的網址」，但連去的地方不同：

| | CloudFront signed URL | S3 pre-signed URL |
|---|---|---|
| 使用者連去 | CloudFront | S3 |
| 有 cache | ✅ | ❌ |
| 用什麼簽 | 你自己的 private key | IAM 憑證 |
| 可以保護的 origin | 任何 origin | 只有 S3 |
| 可以一次涵蓋多個檔案 | ✅ custom policy 可用萬用字元 **[文件]** | ❌ 一個 URL 一個 object |
| 適合 | 很多人看同一段影片 | Alice 下載自己的 `report.pdf` |

- AsistAI 的文件每人不同，cache 沒有幫助，用 S3 pre-signed URL 就夠。流程見 [07-Sharing-and-Protection.md](../S3/07-Sharing-and-Protection.md) <u>Section 1</u>。

> **官方文件來源**：
> - [Private content](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/PrivateContent.html)、[選 signed URL 還是 cookies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-choosing-signed-urls-cookies.html)
> - [Signed URL](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-signed-urls.html)、[signed cookies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-signed-cookies.html)
> - [Signer 和 key group](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-trusted-signers.html)
