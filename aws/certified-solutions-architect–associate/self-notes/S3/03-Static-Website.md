---
title: 用 S3 放靜態網站
aliases: [S3 static website hosting, website endpoint, S3 CORS]
tags: [aws, s3, cloudfront, frontend, cors]
created: 2026-12-22
related: [01-S3-Basics.md, 02-Access-Control.md, ../CloudFront/04-Origins.md, ../CloudFront/03-Caching.md]
---

# 用 S3 放靜態網站

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，網域和 bucket 名稱是示意。

---

## TL;DR

- **Static website hosting** 是 bucket 的一個設定，讓 S3 直接當網站。
- 放網站有兩種做法：用這個設定，或 **CloudFront + 不公開的 bucket**。
- AsistAI 用 CloudFront，**不要開 static website hosting**：它沒有 HTTPS，而且 bucket 要公開。
- 部署就是把 `dist/` 上傳，兩種檔案用不同的 `Cache-Control`。
- 網頁經 CloudFront 用同一個網域，S3 **不用設 CORS**。

---

## Static website hosting 是什麼？

**它是 S3 的一個 bucket 設定**。開了之後，bucket 會有一個網站網址，瀏覽器可以直接開，不用另外架伺服器：

```text
http://asistai-frontend.s3-website-us-east-1.amazonaws.com
```

普通 bucket 只按 key 給你檔案，開了之後多了一些「像網站」的行為 **[文件]**：

| | 普通 bucket | 開了 static website hosting |
|---|---|---|
| 開 `/` | 列出 key，沒有權限就回 403 | 自動給 `index.html` |
| 檔案不存在 | XML 錯誤 | HTML 錯誤網頁 |
| Redirect（轉去另一個網址） | 沒有 | 有 |

**Static** 的意思是原樣送出檔案，不在伺服器執行程式：
- **可以放**：HTML、CSS、JS、圖片。React build 也可以，因為 React 在瀏覽器執行。
- **不可以放**：FastAPI、PHP 等要在伺服器執行的程式。

> **把網站檔案放在 S3，不等於要開 static website hosting**。AsistAI 的 S3 只負責存檔案，由 CloudFront 當網站入口。

---

## 1. 兩種做法

```mermaid
flowchart LR
    U1["使用者"] -->|"只有 HTTP"| W["Website endpoint<br>bucket 要公開"]
    U2["使用者"] -->|"HTTPS"| CF["CloudFront：app.example.com"]
    CF -->|"OAC"| S["Bucket：asistai-frontend<br>不公開"]
```

- 上面那條要把 bucket 公開，而且只有 HTTP。
- 下面那條 bucket 不公開，由 CloudFront 提供 HTTPS，再用 OAC 去讀。

| | Static website hosting | CloudFront + 一般 bucket |
|---|---|---|
| HTTPS | ❌ **[文件]** | ✅ |
| Bucket | 要關 BPA，並公開讀取 **[文件]** | 不公開，用 OAC |
| 在使用者附近 cache | ❌ | ✅ |
| `/docs/` 自動找 `/docs/index.html` | ✅ **[文件]** | ❌ 只有根目錄 `/` 可以 **[文件]** |
| 適合 | 練習、內部示範 | 正式網站 |

<br/>

> **兩種 S3 網址**，CloudFront 的 origin 要選第一種：
> - 一般（REST endpoint）：`asistai-frontend.s3.<region>.amazonaws.com`，支援 HTTPS 和 OAC。
> - Website endpoint：`asistai-frontend.s3-website-<region>.amazonaws.com`，不能用 OAC **[文件]**。有些 region 是 `s3-website.<region>`。

---

## 2. 設定 AsistAI 的 bucket

1. 建立 bucket，Block Public Access **保持開啟**。
2. CloudFront 加 S3 origin，選 OAC。
3. 把 OAC 的 bucket policy 貼到 bucket，見 [02-Access-Control.md](02-Access-Control.md) <u>Section 2</u>。
4. CloudFront 的 **Default root object** 設 `index.html`，這樣開 `/` 才會有網頁。

> `/kb/123` 這種 React Router 路徑在 S3 沒有檔案，要用 CloudFront Function 改寫。見 [aws-deployment-explained.md](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md) <u>Section 3</u>。

---

## 3. 上傳新版本

```bash
# Hashed files: safe to cache for one year
aws s3 sync dist/assets s3://asistai-frontend/assets --cache-control "max-age=31536000"

# index.html and other unhashed files: always revalidate
aws s3 sync dist s3://asistai-frontend --exclude "assets/*" --cache-control "no-cache"

aws cloudfront create-invalidation --distribution-id <ID> --paths "/index.html"
```

以上指令未實測。

- **先傳 `assets/`，後傳 `index.html`**：反過來的話，新的 `index.html` 會指向還沒上傳的 JS。
- `sync` 只上傳有改動的檔案，並按檔名猜 `Content-Type` **[文件]**。
- 為什麼要分兩種 `Cache-Control`，見 [03-Caching.md](../CloudFront/03-Caching.md) <u>Section 4</u>。

> [!warning] 小心 `--delete`
> 它會刪掉 bucket 裡有、但本機沒有的檔案 **[文件]**。還開著舊網頁的使用者，可能需要舊的 JS，刪了就會壞掉（推論）。

---

## 4. 開網頁出現 403

| 原因 | 怎麼處理 |
|---|---|
| Key 不存在，例如 `/kb/123` 或打錯字 | 檢查 bucket 裡的 key。為什麼不是 404，見 [02-Access-Control.md](02-Access-Control.md) <u>Section 5</u> |
| 沒設 Default root object，開 `/` 就出錯 | 設成 `index.html` |
| Bucket policy 沒有允許這個 distribution | 檢查 `AWS:SourceArn` 的 distribution ID |
| 用 website endpoint，但 bucket 沒公開 | 改用 CloudFront + OAC |

---

## 5. S3 什麼時候要設 CORS？

**CORS** 是瀏覽器的限制：網頁的 JS 要讀**另一個 origin** 的內容，對方要用 header 表示允許。Origin 是「協定 + 網域 + port」。

```mermaid
flowchart LR
    P["https://app.example.com 的 JS"] -->|"fetch 同一個網域：不用 CORS"| CF["app.example.com/assets/data.json"]
    P -->|"fetch 另一個網域：要設 CORS"| S["my-files.s3.us-east-1.amazonaws.com/a.pdf"]
```

- **AsistAI 的網頁不用設**：HTML、JS 和 API 都在 `app.example.com`。
- **要設的例子**：讓瀏覽器直接上傳檔案到 S3，不經過 FastAPI，見 [07-Sharing-and-Protection.md](07-Sharing-and-Protection.md) <u>Section 1</u>。

CORS 設在**被讀取的那個 bucket**，在 Console 用 JSON 寫 **[文件]**：

```json
[
  {
    "AllowedOrigins": ["https://app.example.com"],
    "AllowedMethods": ["GET", "PUT"],
    "AllowedHeaders": ["*"],
    "MaxAgeSeconds": 3000
  }
]
```

- S3 用第一條符合的規則 **[文件]**。

> **CORS 不是權限**：它只決定瀏覽器裡的 JS 能不能讀回應。用 `curl` 不受 CORS 影響，檔案安不安全要看 [02-Access-Control.md](02-Access-Control.md)。

<br/>

> **官方文件來源**：
> - [Website endpoints](https://docs.aws.amazon.com/AmazonS3/latest/userguide/WebsiteEndpoints.html)、[公開讀取設定](https://docs.aws.amazon.com/AmazonS3/latest/userguide/WebsiteAccessPermissionsReqd.html)、[Index document](https://docs.aws.amazon.com/AmazonS3/latest/userguide/IndexDocumentSupport.html)
> - [OAC](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)、[Default root object](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DefaultRootObject.html)
> - [CORS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cors.html)、[CORS 設定格式](https://docs.aws.amazon.com/AmazonS3/latest/userguide/ManageCorsUsing.html)
> - [`aws s3 sync`](https://docs.aws.amazon.com/cli/latest/reference/s3/sync.html)
