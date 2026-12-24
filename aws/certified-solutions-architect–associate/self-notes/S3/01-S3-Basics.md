---
title: S3 基礎
aliases: [S3, Simple Storage Service, bucket, object, key]
tags: [aws, s3, storage]
created: 2026-12-22
related: [02-Access-Control.md, 03-Static-Website.md, ../EC2/Instance-Storage/EBS.md, ../EC2/Instance-Storage/EFS.md]
---

# S3 基礎

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。其他是一般知識。沒有在 AWS 上實測，bucket 名稱 `asistai-frontend` 是示意。

---

## TL;DR

- **S3（Simple Storage Service）** 是檔案儲存服務：用 URL 或 API 存取檔案，不用管理伺服器或硬碟。
- 檔案叫 **object**，放在 **bucket** 裡，用 **key** 找到它。
- **沒有真正的資料夾**，`/` 只是 key 的一部分。
- S3 只會原樣送出檔案，不會執行後端程式。
- 不只給前端用：不同用途的檔案放不同的 bucket，權限分開管理。

---

## 1. React build 放上去之後，變成什麼？

```mermaid
flowchart LR
    D["dist/index.html<br>dist/assets/index-a1b2.js"] -->|"上傳"| B
    subgraph B["Bucket：asistai-frontend"]
        O1["key：index.html"]
        O2["key：assets/index-a1b2.js"]
    end
```

- S3 沒有真正的資料夾：`assets/index-a1b2.js` 整串就是一個 object 的 key。

| 名詞 | 意思 | 例子 |
|---|---|---|
| **Bucket** | 放檔案的容器 | `asistai-frontend` |
| **Object** | 檔案內容，加上 metadata | `index.html` 的內容和 `Content-Type: text/html` |
| **Key** | object 在 bucket 裡的完整名稱 | `assets/index-a1b2.js` |

同一個 object 有兩種常見寫法：
- S3 URI，給 CLI 用：`s3://asistai-frontend/assets/index-a1b2.js`
- HTTPS 網址：`https://asistai-frontend.s3.<region>.amazonaws.com/assets/index-a1b2.js`

---

### 1.1 `assets/` 不是資料夾

Bucket 是平的，裡面只有一個個 key **[文件]**：

- `assets/` 叫 **prefix**，是 key 開頭的一段文字。
- Console 按 `/` 把 key 分組，所以看起來像資料夾。
- 列出檔案時可以用 prefix 篩選，例如只列 `assets/` 開頭的。

> 所以不能只「改資料夾名稱」：要把每個 object 複製到新的 key，再刪掉舊的。

---

## 2. Bucket 的規則

- **屬於一個 region**，建立後不能改名稱和 region **[文件]**。
- **名稱預設全球唯一**：別人用了 `asistai-frontend`，你就不能用 **[文件]**。
- 名稱是 3–63 個字元，只用小寫字母、數字、`.` 和 `-` **[文件]**。
- 每個帳號預設最多 10,000 個 bucket **[文件]**。

> **Account regional namespace**：較新的選項，名稱後面加上 `-<帳號 ID>-<region>-an`，只有你的帳號能建立 **[文件]**。這樣就不用怕名稱被別人用了。

---

## 3. Object 的限制和保證

| 項目 | 數值 |
|---|---|
| 一個 object 最大 | 約 50 TB **[文件]** |
| 一次 `PUT` 最大 | 5 GB，超過就要用 multipart upload **[文件]** |
| 建議用 multipart upload | 100 MB 或以上 **[文件]** |
| Durability（資料不會遺失） | S3 Standard 是 99.999999999%（11 個 9），存在至少 3 個 AZ **[文件]** |
| Availability（隨時可以存取） | S3 Standard 是每年 99.99% **[文件]** |

- **寫完馬上讀到新版**：`PUT` 和 `DELETE` 都是 strong read-after-write consistency **[文件]**。
- **預設會加密**：新 object 自動用 SSE-S3 加密，不另外收費 **[文件]**，見 [06-Encryption.md](06-Encryption.md)。

> [!warning] Durability 防不了誤刪
> 11 個 9 指的是硬體故障時資料不會遺失。你自己刪掉的檔案，沒有開 versioning 就救不回來，見 [04-Versioning-and-Replication.md](04-Versioning-and-Replication.md)。

<br/>

> **舊資料寫 5 TB**：以前 object 上限是 5 TB，舊的考題和文章可能還是這個數字。

---

## 4. 什麼時候用 S3，什麼時候用 EBS 或 EFS？

| | S3 | [EBS](../EC2/Instance-Storage/EBS.md) | [EFS](../EC2/Instance-Storage/EFS.md) |
|---|---|---|---|
| 是什麼 | 用 HTTP API 存取的檔案庫 | 接在 EC2 上的硬碟 | 多台 EC2 共用的網路檔案系統 |
| 誰能用 | 有權限的人或服務 | 通常是一台 EC2 | 多台 EC2 |
| 改檔案的一小部分 | 不行，要上傳整個 object | 可以 | 可以 |
| 收費 | 用多少算多少，另加 request 和流量 | 按你開的容量 | 用多少算多少 |
| AsistAI 的例子 | React build | Chroma 資料、上傳的文件 | 沒有用 |

- Chroma 要不停改檔案的一小部分，所以放 EBS。
- FastAPI 要執行 Python，S3 做不到，所以放 EC2。

---

## 5. S3 只放前端的檔案嗎？

不是。S3 是通用的檔案儲存服務，前端只是其中一個用途。你可以建立多個 bucket，每個有自己的內容和權限：

| Bucket（示意） | 放什麼 | 誰可以讀 |
|---|---|---|
| `asistai-frontend` | React build | CloudFront，再送給所有人 |
| `asistai-documents` | 使用者上傳的 PDF | 只有 FastAPI |

> 上傳的文件和前端檔案只是**用同一種服務**，不是放在同一個地方。

---

### 5.1 如果用 S3 存文件，流程是怎樣？

1. 使用者在網頁選 `report.pdf`。
2. 前端把檔案送去 FastAPI：`POST /api/v1/knowledgeBases/upload`。
3. FastAPI 檢查 JWT，確認是誰上傳。
4. FastAPI 用 EC2 的 IAM role，把檔案寫進 `asistai-documents`。

前端只負責送出檔案，存在哪裡由後端決定。

> [!note] AsistAI 現在的計劃不是這樣
> 上傳的文件放在 EC2 的 EBS（`storages`），見 [aws-deployment-explained.md](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md) <u>Section 6</u>。只有一台 EC2 時這樣最簡單；有多台時，才需要改用每台都讀得到的 S3。

<br/>

> **官方文件來源**：
> - [What is S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html)、[Objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingObjects.html)、[Prefixes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-prefixes.html)
> - [Bucket 命名規則](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucketnamingrules.html)、[Bucket 限制](https://docs.aws.amazon.com/AmazonS3/latest/userguide/BucketRestrictions.html)
> - [上傳](https://docs.aws.amazon.com/AmazonS3/latest/userguide/upload-objects.html)、[Multipart upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
> - [Durability](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DataDurability.html)、[預設加密](https://docs.aws.amazon.com/AmazonS3/latest/userguide/default-bucket-encryption.html)
