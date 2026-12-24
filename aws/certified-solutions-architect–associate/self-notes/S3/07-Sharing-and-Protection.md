---
title: S3 的分享和防刪除
aliases: [pre-signed URL, Object Lock, Access Points, S3 access logs, WORM]
tags: [aws, s3, security]
created: 2026-12-22
related: ["[[02-Access-Control]]", "[[04-Versioning-and-Replication]]", "[[06-Encryption]]"]
---

# S3 的分享和防刪除

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，bucket 是示意。

---
## TL;DR

- **Pre-signed URL**：暫時讓別人下載或上傳一個檔案，bucket 不用公開。
- **Object Lock**：在期限內誰都不能刪，用於法規和防勒索軟體。
- **Access Point**：很多團隊共用一個 bucket 時，每組有自己的入口和 policy。
- **Access log**：記錄誰存取過 bucket，log 要放在**另一個** bucket。

---
## 1. Pre-signed URL：暫時分享一個檔案

`asistai-documents` 不公開，但 Alice 要下載自己的 `report.pdf`：

```mermaid
sequenceDiagram
    participant A as Alice 的瀏覽器
    participant F as FastAPI
    participant S as S3
    A->>F: 我要下載 report.pdf（JWT）
    F->>F: 檢查是不是 Alice 的檔案，簽一個 5 分鐘的 URL
    F-->>A: 回傳 pre-signed URL
    A->>S: GET 這個 URL
    S-->>A: report.pdf
```

- 檔案直接由 S3 送出，不經過 EC2，減輕後端負擔。
- 也可以用 `PUT`，讓瀏覽器**直接上傳**到 S3 **[文件]**。這時 bucket 要設 CORS，見 [03-Static-Website.md](03-Static-Website.md) <u>Section 5</u>。

**期限** **[文件]**：

| 用什麼產生 | 最長 |
|---|---|
| Console | 12 小時 |
| CLI / SDK | 7 天 |

> [!warning] 兩個容易忽略的地方
> - **拿到 URL 的人就能用**，不用登入。所以期限要短。
> - **URL 可能提早失效**：用 IAM role 產生的話，role 的臨時憑證過期，URL 也跟著失效 **[文件]**。EC2 上的程式就是這種情況。

<br/>

> URL 的權限來自**簽的人**：FastAPI 的 role 不能讀這個檔案，簽出來的 URL 也讀不到 **[文件]**。

---
## 2. Object Lock：期限內不准刪

做法叫 **WORM**（Write Once Read Many）：寫了之後只能讀。要先開 versioning，已有的 bucket 也可以開 **[文件]**。

| | Governance mode | Compliance mode |
|---|---|---|
| 一般使用者可以刪嗎？ | 不行 | 不行 |
| 有特別權限的人呢？ | 可以（`s3:BypassGovernanceRetention`） | **不行，root 也不行** |
| 可以縮短期限嗎？ | 有特別權限就可以 | 不行 |
| 適合 | 防止誤刪 | 法規要求 |

**Legal hold** 是另一個開關：沒有期限，直到有 `s3:PutObjectLegalHold` 權限的人解除 **[文件]**。例如訴訟期間保留證據。

> [!warning] Compliance mode 設錯就要一直付錢
> 期限設成 10 年，就真的 10 年刪不掉。唯一的方法是關閉整個 AWS 帳號 **[文件]**。

<br/>

> **鎖的是版本，不是檔名**：對鎖住的檔案做一般刪除，仍然會加 delete marker，看起來像被刪了，但原本的版本還在 **[文件]**。

---
## 3. Access Point：一個 bucket，多個入口

Finance 和 Sales 共用 `company-data`（示意）。全部規則寫在一份 bucket policy 會越來越長，所以分開：

```mermaid
flowchart LR
    F["Finance 團隊"] --> AF["Access point：finance-ap<br>只准 finance/"]
    S["Sales 團隊"] --> AS["Access point：sales-ap<br>只准 sales/"]
    AF --> B["Bucket：company-data"]
    AS --> B
```

- 每個 access point 有自己的 policy，和 bucket policy 一起生效 **[文件]**。
- 可以限制只准從某個 VPC 存取 **[文件]**。

---
## 4. Access log：誰存取過？

Server access log 記錄對 bucket 的 request，寫進另一個 bucket。

- 兩個 bucket 要在同一個 region、同一個帳號 **[文件]**。
- **不要寫回自己**：每寫一個 log 又產生一個新 log，會不停增加 **[文件]**。
- 不保證齊全，可能遲到或漏掉 **[文件]**。

---
## 5. 考題可能出現，但新帳號用不到

| 功能 | 做什麼 | 現況 |
|---|---|---|
| **Glacier Vault Lock** | 鎖住 vault 的 WORM policy，鎖了不能改 | 只限舊客戶，新的用 Object Lock **[文件]** |
| **S3 Object Lambda** | 讀取時用 Lambda 改內容，例如遮蓋個人資料 | 2025-11-07 起只限現有客戶 **[文件]** |

> **官方文件來源**：
> - [Pre-signed URL](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)、[分享 object](https://docs.aws.amazon.com/AmazonS3/latest/userguide/ShareObjectPreSignedURL.html)
> - [Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)、[設定](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-configure.html)、[注意事項](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)
> - [Access points](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-points.html)、[Access logs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerLogs.html)、[設定 access logs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/enable-server-access-logging.html)
> - [Vault Lock](https://docs.aws.amazon.com/amazonglacier/latest/dev/vault-lock.html)、[Object Lambda](https://docs.aws.amazon.com/AmazonS3/latest/userguide/transforming-objects.html)
