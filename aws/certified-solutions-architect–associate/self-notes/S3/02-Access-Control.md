---
title: S3 的存取控制
aliases: [bucket policy, Block Public Access, S3 permissions, S3 ACL]
tags: [aws, s3, iam, security]
created: 2026-12-22
related: ["[[01-S3-Basics]]", "[[03-Static-Website]]", "[[aws/certified-solutions-architect–associate/self-notes/IAM/01-Concept]]", "[[04-Origins]]"]
---

# S3 的存取控制

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，bucket、帳號 ID 和 role 都是示意。

---
## TL;DR

- 新 bucket **預設不公開**，要有 policy 允許才讀得到。
- **IAM policy** 寫在使用者或 role 上；**bucket policy** 寫在 bucket 上。
- 分開同帳號的 user，通常用 IAM policy。網站的使用者不是 IAM user，由後端檢查權限。
- 同一個帳號：其中一邊 `Allow` 就可以。跨帳號：**兩邊都要** `Allow`。任何一邊 `Deny` 就不行。
- **Block Public Access** 是最後的保險，擋住不小心公開的設定。

---
## 1. 誰可以讀 `asistai-frontend`？

```mermaid
flowchart LR
    CF["你的 CloudFront distribution"] -->|"bucket policy：Allow GetObject"| B["Bucket：asistai-frontend"]
    R["部署用的 IAM role"] -->|"IAM policy：Allow PutObject"| B
    X["直接開 S3 網址的人"] -.->|"沒有人允許：403"| B
```

- CloudFront 是 AWS 服務，不是你帳號裡的 user，所以在 bucket policy 允許它。
- 部署用的 role 在同一個帳號，在 IAM policy 允許就夠了。

---
## 2. IAM policy 和 bucket policy

| | IAM policy | Bucket policy |
|---|---|---|
| 寫在哪裡 | User、group、role | Bucket |
| 回答的問題 | 「這個人可以做什麼？」 | 「誰可以動這個 bucket？」 |
| `Principal` | 不用寫，就是它自己 | 一定要寫 |
| 適合 | 同帳號的人和程式 | 跨帳號、AWS 服務、公開讀取 |

**CloudFront（OAC）用的 bucket policy** **[文件]**：

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "AllowCloudFrontReadOnly",
    "Effect": "Allow",
    "Principal": { "Service": "cloudfront.amazonaws.com" },
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::asistai-frontend/*",
    "Condition": {
      "StringEquals": {
        "AWS:SourceArn": "arn:aws:cloudfront::111122223333:distribution/<ID>"
      }
    }
  }]
}
```

- `Principal`：允許 CloudFront 這個服務。
- `Condition`：只限**你的** distribution。沒有它，別人的 distribution 也可能讀到你的 bucket（推論）。

> [!warning] `Resource` 有兩種寫法，寫錯就 403
> - `s3:ListBucket` 是對 bucket：`arn:aws:s3:::asistai-frontend`
> - `s3:GetObject`、`s3:PutObject` 是對 object：`arn:aws:s3:::asistai-frontend/*` **[文件]**

---
### 2.1 Bucket policy 可以分開不同的 IAM user 嗎？

可以，在 `Principal` 寫明是誰。例如 Amy 只能讀，Ben 可以讀和上傳（示意）：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AmyReadOnly",
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::111122223333:user/amy" },
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::asistai-documents/*"
    },
    {
      "Sid": "BenReadWrite",
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::111122223333:user/ben" },
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::asistai-documents/*"
    }
  ]
}
```

> [!warning] 這樣寫不會限制 Amy
> 同一個帳號裡，兩邊的 `Allow` 會加在一起。Amy 的 IAM policy 如果已經允許 `s3:PutObject`，她仍然可以上傳。要禁止，就要寫 `Deny`。

**但同帳號的 user，通常用 IAM policy**：

| 情況 | 用什麼 |
|---|---|
| 同帳號的不同 user | IAM policy，掛在 group 或 role 上 |
| 另一個帳號的 user | Bucket policy，加上對方自己的 IAM policy |
| CloudFront 等 AWS 服務 | Bucket policy |
| 所有人都要遵守的規則，例如只准 HTTPS | Bucket policy 的 `Deny` |

- 新同事加入 group 就有權限，不用每次改 bucket policy。
- Bucket policy 的 `Principal` **不能寫 IAM group** **[文件]**，只能逐個列出 user 或 role。

---
### 2.2 IAM user 不是你網站的使用者

| | 是誰 | 存在哪裡 |
|---|---|---|
| **IAM user** | 操作 AWS 的人，例如你和同事 | AWS 帳號 |
| **AsistAI 的使用者** | Alice、Bob | RDS，AWS 不認識他們 |

- 所以 Alice 不能看 Bob 的文件，**不是靠 bucket policy**，而是 FastAPI 檢查 JWT 和文件的擁有者。
- 對 S3 來說，來存取的一直都是 FastAPI 的 IAM role。

---
## 3. AWS 怎麼決定准不准？

```mermaid
flowchart TD
    A["GET index.html"] --> D{"有任何一邊寫 Deny？"}
    D -->|"有"| N["403"]
    D -->|"沒有"| S{"和 bucket 同一個帳號？"}
    S -->|"是"| O{"IAM policy 或 bucket policy<br>其中一邊 Allow？"}
    S -->|"否"| T{"兩邊都 Allow？"}
    O -->|"是"| Y["200"]
    O -->|"否"| N
    T -->|"是"| Y
    T -->|"否"| N
```

- 這是簡化版，只適用於 IAM user 和 role **[文件]**。
- **跨帳號要兩邊同意**：bucket 的擁有者允許對方帳號，對方帳號也要允許自己的 user。

> **程式要讀 S3，用 role，不要用 access key**：EC2 掛 IAM role 就有權限，見 [03-IAM-Role-for-EC2.md](../IAM/03-IAM-Role-for-EC2.md)。

---
## 4. Block Public Access

有人不小心寫了 `"Principal": "*"`，全世界就能讀你的檔案。**Block Public Access（BPA）** 就是防這件事：

- 新 bucket 預設開啟 **[文件]**。
- 它**蓋過** bucket policy 和 ACL：policy 寫了公開也沒有用 **[文件]**。
- 可以在 bucket 設，也可以在整個帳號設 **[文件]**。

它有四個開關 **[文件]**：

| 開關 | 作用 |
|---|---|
| `BlockPublicAcls` | 不准新增公開的 ACL |
| `IgnorePublicAcls` | 無視已有的公開 ACL |
| `BlockPublicPolicy` | 不准新增公開的 bucket policy |
| `RestrictPublicBuckets` | 已有公開 policy 時，只准 AWS 服務和自己帳號存取 |

> AsistAI 的 bucket 四個都保持開啟。<u>Section 2</u> 的 policy 只允許一個 distribution，不算公開，所以不受影響（推論）。

<br/>

> **ACL 是什麼**：較舊的權限做法，可以逐個 object 設定。
> - 新 bucket 預設停用 ACL，bucket 擁有者擁有所有 object **[文件]**。
> - 一般用 policy 就夠了。

---
## 5. 為什麼檔案不存在，也會回 403？

呼叫者沒有 `s3:ListBucket` 權限時，S3 不會說「沒有這個檔案」，而是回 403 **[文件]**：

| 有 `s3:ListBucket`？ | 檔案不存在時 |
|---|---|
| 有 | 404 |
| 沒有 | **403** |

- <u>Section 2</u> 的 policy 只有 `s3:GetObject`，所以經 CloudFront 讀不存在的檔案會是 403（推論）。
- 看到 403 時，**先檢查 key 有沒有打錯**，再檢查權限。

> **官方文件來源**：
> - [Policy 和 ARN](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-policy-language-overview.html)、[Policy evaluation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)、[跨帳號例子](https://docs.aws.amazon.com/AmazonS3/latest/userguide/example-walkthroughs-managing-access-example2.html)
> - [Principal](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_principal.html)
> - [Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html)、[Object Ownership](https://docs.aws.amazon.com/AmazonS3/latest/userguide/about-object-ownership.html)
> - [OAC 的 bucket policy](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
> - [GetObject 的 403 / 404](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html)
