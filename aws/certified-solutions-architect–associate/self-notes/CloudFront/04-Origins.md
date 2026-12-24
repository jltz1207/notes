---
title: CloudFront 的 origin 類型
aliases: [CloudFront origin, S3 origin, custom origin, VPC origin, OAC, origin group]
tags: [aws, cloudfront, origin, networking]
created: 2026-12-22
related: ["[[01-CloudFront-Basics]]", "[[02-Behaviors]]", "[[03-Caching]]", "[[05-Security]]", "[[06-Signed-URLs]]", "[[02-Access-Control]]", "[[01-VPC-Basics]]"]
---

# CloudFront 的 origin 類型

> [!note] 查證日期：2026-12-22（<u>Section 1.2</u>：2026-12-23）
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，`api.my-server.com` 是示意。

---
## TL;DR

- **Origin** 是內容的真正來源：CloudFront 沒有 cache 時，就去那裡拿。
- 常用的有三種：S3 origin、custom origin、VPC origin。
- **OAC** 讓 S3 bucket 不用公開，只准你的 distribution 讀取。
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

- 有 cache 時走虛線，S3 完全不會收到 request。
- 只有沒有 cache 時才會到 origin，所以 origin 的負擔比使用者的 request 數少。

| | CloudFront | Origin |
|---|---|---|
| 放的是 | 副本，會過期 | 正本 |
| 內容不見了 | 再去 origin 拿 | 真的沒有了 |
| 更新內容時 | 等過期，或做 invalidation | 在這裡改 |

- 一個 distribution 可以有多個 origin，由 **[behavior](02-Behaviors.md)** 決定哪個路徑送去哪個。例如 `/*` 去 S3，`/api/*` 去 EC2。

> **不是 CORS 的 origin**：CORS 的 origin 是網址的「協定 + 網域 + port」，例如 `https://app.example.com`。

---
### Origin 不是 domain，所以可以是 private

Origin 是**存放內容的機器或服務**，domain 只是找到它的地址。這裡有兩個 domain：

| | 誰用它 | AsistAI 的例子（示意） | 公開嗎？ |
|---|---|---|---|
| **網站的 domain** | 使用者 → CloudFront | `app.example.com` | 公開 |
| **Origin 的 domain** | CloudFront → origin | `asistai-frontend.s3.<region>.amazonaws.com` | 不一定 |

**Private** 是指外面的人不能直接連到或讀取它，不是沒有 domain：
- **S3 + OAC**：網址存在，但不是經你的 distribution 就回 403。這是**權限**上的 private。
- **Private subnet 裡的 EC2**：只有 private IP，從網際網路連不到。這是**網絡**上的 private。

```mermaid
flowchart LR
    U["使用者"] -->|"app.example.com（公開）"| CF["CloudFront"]
    CF -->|"VPC origin：AWS 內部連線"| E["EC2：10.0.2.15<br>（示意，private）"]
    U -.->|"直接連：連不到"| E
```

- 使用者只能經過 CloudFront 這一條路到 EC2。
- EC2 只有 private IP，所以直接連是連不到，不是被權限擋下。

---
## 1. 三種 origin

| 類型 | 用在哪裡 | 怎麼不讓人繞過 CloudFront |
|---|---|---|
| **S3 origin** | S3 bucket 裡的檔案 | **OAC**：bucket 只允許你的 distribution 來讀 |
| **Custom origin** | 有公開網址的 HTTP / HTTPS 伺服器 | Secret header：後端沒看到就拒絕 |
| **VPC origin** | Private subnet 裡的 EC2、ALB、NLB **[文件]** | 沒有 public IP，外面連不到 |

> OAC 不只用於 S3，也支援 Lambda function URL、MediaStore、MediaPackage v2 **[文件]**。EC2 和 ALB 不能用 OAC。

<br/>

> **Private 的是 origin，不是內容**：使用者仍然可以經 CloudFront 的公開網址拿到內容。要限制誰能看：
> - API（EC2）：後端檢查登入，例如 FastAPI 驗證 JWT。
> - 檔案（S3）：用 [signed URL 或 signed cookies](06-Signed-URLs.md)。

---
### 1.1 OAC：S3 不公開，CloudFront 怎麼讀得到？

**OAC（Origin Access Control，來源存取控制）** 是 CloudFront 的一個設定：S3 bucket 保持不公開，只准**你的 distribution** 讀取。

- **管哪一段**：CloudFront → S3，不是使用者 → CloudFront。
- **怎麼做到**：CloudFront 簽署 request 證明身分，S3 用 bucket policy 檢查。
- **在 AsistAI**：用在 `/*` → S3；`/api/*` → EC2 用不到。

```mermaid
flowchart LR
    U1["使用者"] -->|"app.example.com/index.html"| CF["CloudFront"]
    CF -->|"簽署過的 GetObject：准許"| S3["Bucket：asistai-frontend<br>（示意，不公開）"]
    U2["使用者"] -.->|"直接開 S3 網址：403"| S3
```

- 如果 bucket 公開，任何人都可以繞過 CloudFront，你在 CloudFront 設的 HTTPS、cache 就管不到他們。

**要設定兩邊**：
1. **CloudFront**：S3 origin 選用 OAC。CloudFront 去拿檔案時會用 SigV4（AWS 的簽章方式）**簽署 request**，證明自己是誰 **[文件]**。
2. **S3**：在 bucket policy 允許 `cloudfront.amazonaws.com` 做 `s3:GetObject`，並用 `Condition` 限定是**你的** distribution **[文件]**：

```json
"Condition": {
  "StringEquals": {
    "AWS:SourceArn": "arn:aws:cloudfront::111122223333:distribution/<ID>"
  }
}
```

完整的 policy 見 [02-Access-Control.md](../S3/02-Access-Control.md) <u>Section 2</u>。

**容易混淆**：
- **OAC 不驗證使用者**：它只管 CloudFront 到 S3 這一段，任何人仍然可以經 CloudFront 開網頁。怎麼限制見 <u>Section 1</u>。
- **OAI（Origin Access Identity）是舊做法**，AWS 建議改用 OAC **[文件]**。OAI 不支援 SSE-KMS，也不支援 `PUT`、`DELETE` **[文件]**。
- **用 SSE-KMS 加密的檔案**：KMS key policy 也要允許這個 distribution **[文件]**。

---
### 1.2 經 CloudFront 上傳檔案到 S3

CloudFront 不只可以下載，也可以把 `PUT` 轉去 S3：

```mermaid
flowchart LR
    U["使用者"] -->|"PUT /uploads/report.pdf"| CF["CloudFront"]
    CF -->|"OAC 簽署的 PutObject"| S3["Bucket：asistai-documents<br>uploads/report.pdf（示意）"]
```

**要多設定兩樣**：
- Behavior `/uploads/*` 的 allowed methods 選包括 `PUT` 的那組。
- Bucket policy 除了 `s3:GetObject`，再加 `s3:PutObject` **[文件]**。

**要注意**：
- `PUT` 不會 cache，只是經 edge location 轉發。
- 一個 request 的 body 最大 64 GB **[文件]**。

> [!warning] OAC 不檢查使用者是誰
> 只做上面的設定，任何人都可以上傳。要配合 [signed URL](06-Signed-URLs.md)。
> 也不要給 `s3:DeleteObject`：包括 `PUT` 的那組 methods 也有 `DELETE`，要靠 bucket policy 擋 **[文件]**。

<br/>

> AsistAI 目前由 FastAPI 接收上傳。之後改用 S3，較簡單的做法是 pre-signed URL，見 [07-Sharing-and-Protection.md](../S3/07-Sharing-and-Protection.md) <u>Section 1</u>。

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

- CloudFront 前面的部分不變，換掉的只有 origin 的網址。

| | Origin 在 AWS | Origin 在其他地方 |
|---|---|---|
| Cache、HTTPS、behavior | ✅ | ✅ |
| 可以完全不公開 | ✅ OAC 或 VPC origin | ❌ 通常要有公開網址 |
| Origin → CloudFront 的流量費 | 免費 **[文件]** | 由那邊的供應商決定 |

---
## 4. 容易踩的坑

- **S3 website endpoint 是 custom origin，不是 S3 origin** **[文件]**。
  - 它不能用 OAC **[文件]**，比較見 [03-Static-Website.md](../S3/03-Static-Website.md) <u>Section 1</u>。
  - React build 要用一般的 bucket endpoint，不要開 static website hosting。
- **Origin group 不是新的類型**：它把兩個 origin 組成一組，主要的失敗時改用備用的。
  - 只對 `GET`、`HEAD`、`OPTIONS` 有效 **[文件]**，所以 `POST /api/v1/chats/chat` 不會自動切換。

> **官方文件來源**：
> - [Various origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistS3AndCustomOrigins.html)
> - [S3 origin 的 OAC](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
> - [限制存取 AWS origin（OAC）](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-origin.html)
> - [S3 origin 的 HTTP methods](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/RequestAndResponseBehaviorS3Origin.html)、[quotas](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cloudfront-limits.html)
> - [VPC origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.html)
> - [Origin failover](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/high_availability_origin_failover.html)
> - [Pricing](https://aws.amazon.com/cloudfront/pricing/)
