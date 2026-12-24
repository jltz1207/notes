---
title: S3 的加密
aliases: [SSE-S3, SSE-KMS, DSSE-KMS, SSE-C, client-side encryption]
tags: [aws, s3, encryption, kms, security]
created: 2026-12-22
related: ["[[02-Access-Control]]", "[[07-Sharing-and-Protection]]"]
---

# S3 的加密

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，bucket 是示意。

---
## TL;DR

- 新 object **預設就會加密**（SSE-S3），不用設定。
- 要控制誰能解密、留下使用紀錄，用 **SSE-KMS**。
- 不想讓 AWS 看到內容，用 **client-side encryption**。
- 傳輸途中的加密是另一件事：用 bucket policy 強制 HTTPS。

---
## 1. 誰保管 key，誰負責加密？

| 方式 | Key 由誰保管 | 在哪裡加密 | 什麼時候用 |
|---|---|---|---|
| **SSE-S3** | S3 | AWS | 預設，一般情況夠用 |
| **SSE-KMS** | AWS KMS，你設定誰能用 | AWS | 要控制解密權限、要有紀錄 |
| **DSSE-KMS** | AWS KMS | AWS，加密兩層 | 法規要求雙重加密 |
| **SSE-C** | 你，每次 request 都要附上 key | AWS | 很少用，新 bucket 預設停用 |
| **Client-side** | 你 | 你的程式，上傳之前 | 不讓 AWS 看到內容 |

SSE 是 Server-Side Encryption，由 AWS 那邊加密和解密。

> [!warning] SSE-C 預設已停用
> 2026 年 4 月起，新 bucket 預設不接受 SSE-C 寫入，會回 403。要用的話，要自己改 bucket 的加密設定 **[文件]**。舊教材不會提到這點。

---
## 2. SSE-KMS：多一道權限

FastAPI 讀取用 SSE-KMS 加密的 `report.pdf`：

```mermaid
sequenceDiagram
    participant F as FastAPI（EC2 role）
    participant S as S3
    participant K as KMS
    F->>S: GetObject report.pdf
    S->>K: 這個 role 可以用這把 key 嗎？
    K-->>S: 有 kms:Decrypt，可以
    S-->>F: 解密後的 report.pdf
```

- 要**兩個權限**：`s3:GetObject` 和 `kms:Decrypt` **[文件]**。上傳則要 `kms:GenerateDataKey` **[文件]**。
- 好處：就算 bucket policy 寫錯而公開了，沒有 key 權限的人也讀不到（推論）。
- 每次使用 key，都可以在 CloudTrail 查到（來自 slides）。

> [!warning] KMS 有每秒 request 上限
> 大量上傳和下載時，可能先撞到 KMS 的上限，而不是 S3 的 **[文件]**。開 **S3 Bucket Key** 可以減少呼叫 KMS，KMS 費用最多減 99% **[文件]**。

---
## 3. 指定用哪一種

**設 bucket 的預設加密**就可以，上傳時不用再寫。也可以在上傳時用 header 指定：

| 方式 | `x-amz-server-side-encryption` |
|---|---|
| SSE-S3 | `AES256` |
| SSE-KMS | `aws:kms` |
| DSSE-KMS | `aws:kms:dsse` |

- 有 header 就照 header，沒有就用 bucket 的預設 **[文件]**。
- 也可以寫 bucket policy，拒絕沒有這個 header 的上傳。這時就算有預設加密，沒寫 header 仍然會被拒絕（推論自文件的例子）。

---
## 4. 強制 HTTPS

以上是存放時的加密。傳輸途中要靠 HTTPS，用 bucket policy 拒絕 HTTP **[文件]**：

```json
{
  "Sid": "RestrictToTLSRequestsOnly",
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": [
    "arn:aws:s3:::asistai-documents",
    "arn:aws:s3:::asistai-documents/*"
  ],
  "Condition": { "Bool": { "aws:SecureTransport": "false" } }
}
```

- 意思是：request 不是用 HTTPS，就拒絕。
- 用 `Deny` 是因為它蓋過所有 `Allow`，見 [02-Access-Control.md](02-Access-Control.md) <u>Section 3</u>。

> **官方文件來源**：
> - [Server-side encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/serv-side-encryption.html)、[SSE-S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingServerSideEncryption.html)、[預設加密](https://docs.aws.amazon.com/AmazonS3/latest/userguide/default-bucket-encryption.html)
> - [SSE-KMS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingKMSEncryption.html)、[Bucket Key](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html)、[DSSE-KMS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingDSSEncryption.html)
> - [SSE-C](https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerSideEncryptionCustomerKeys.html)、[Client-side](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingClientSideEncryption.html)
> - [Bucket policy 例子](https://docs.aws.amazon.com/AmazonS3/latest/userguide/example-bucket-policies.html)
