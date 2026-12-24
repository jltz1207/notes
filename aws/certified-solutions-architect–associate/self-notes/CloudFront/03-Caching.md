---
title: CloudFront 的 cache
aliases: [CloudFront caching, edge location, invalidation, TTL]
tags: [aws, cloudfront, cdn, cache]
created: 2026-12-22
related: [01-CloudFront-Basics.md, 02-Behaviors.md, 04-Origins.md, ../S3/04-Versioning-and-Replication.md]
---

# CloudFront 的 cache

> [!note] 查證日期：2026-12-22（<u>Section 4.1</u>、<u>Section 5</u>：2026-12-23）
> - <u>Section 2</u> 的 header 是用 `curl` 實測真實網址的結果。
> - 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。其他是一般做法或推論。

---

## TL;DR

- 使用者連到就近的 **edge location**，有 cache 就直接回傳，不用回 origin 拿。
- Cache 的是 **HTTP response**，不只是檔案。只有 `GET`、`HEAD`（可加 `OPTIONS`）會 cache。
- Cache 不是 CloudFront 獨有，**瀏覽器也會 cache**，而且 invalidation 清不到它。
- 更新內容後，用**新檔名**或 **invalidation** 避免使用者看到舊版。

---

## 1. 香港使用者開網頁，檔案從哪裡來？

CloudFront 在世界各地有很多 **edge location**（節點，也叫 POP）。使用者連到就近的節點，不是直接連到你的伺服器。

```mermaid
flowchart LR
    U1["第 1 個香港使用者"] -->|"GET /index.html"| E["香港 edge location"]
    E -->|"cache 沒有，去拿一次"| S3["S3：index.html"]
    U2["第 2 個香港使用者"] -->|"GET /index.html"| E
    E -.->|"cache 有，直接回傳"| U2
```

- 第 2 個使用者不用等 S3，速度較快，S3 的負擔也較少。

> **Regional edge cache**：在 edge location 和 origin 中間還有一層，容量比單一節點大 **[文件]**。節點沒有 cache 時會先問它，再問 origin。

---

### 1.1 沒有用 CloudFront，就不會 cache 嗎？

不是。Cache 是通用的做法，CloudFront 只是其中一個地方。由使用者那邊往後數：

| 在哪裡 cache | 誰做的 | 誰能用到 |
|---|---|---|
| **瀏覽器** | Chrome 等，按 `Cache-Control` 存在使用者的電腦 | 只有這個使用者 |
| **CDN** | CloudFront、Cloudflare、Akamai 等 | 附近的所有使用者 |
| **伺服器前面** | Nginx 等 reverse proxy | 所有使用者 |
| **應用程式裡** | 自己的程式碼，例如用 Redis 存查詢結果 | 由程式決定 |

- React 網頁直接放 S3、沒有 CloudFront，使用者第 2 次開時，瀏覽器也可能用自己存的 JS。
- CloudFront 多做的是**共用**：第 1 個香港使用者拿過之後，其他香港使用者也會變快。

> 反過來，用了 CloudFront 也不一定會 cache，實例見 <u>Section 2.2</u>。

---

## 2. 用真實網址看 cache

### 2.1 有 cache：AWS 的 logo 圖片

AWS 自己的網站也用 CloudFront。用 Git Bash 看這張圖的 response header（`-D -` 印出 header，`-o /dev/null` 丟掉內容）：

```bash
curl -s -o /dev/null -D - https://a0.awsstatic.com/libra-css/images/logos/aws_logo_smile_1200x630.png
```

```text
Server: AmazonS3
Cache-Control: max-age=31536000
X-Cache: Hit from cloudfront
X-Amz-Cf-Pop: HKG1-P2
Age: 1145450
```

| Header | 意思 |
|---|---|
| `Server: AmazonS3` | 檔案的來源是 S3 |
| `X-Cache: Hit` | 節點有 cache，沒有回 S3 拿；`Miss` 就是要回去拿 |
| `X-Amz-Cf-Pop: HKG1-P2` | 由哪個節點回應，`HKG` 是香港機場代碼 |
| `Age: 1145450` | 已在 cache 裡 1,145,450 秒，約 13 天 |
| `Cache-Control: max-age=31536000` | 最多可以 cache 一年 |

> 你在瀏覽器也看得到：按 F12 → Network → 點一個 request → Response Headers。

---

### 2.2 有的會 cache，有的不會

每個網址連續請求兩次，兩次的 `X-Cache` 都一樣：

| 網址 | 內容 | `X-Cache` |
|---|---|---|
| `https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Introduction.html` | HTML | **Hit**（`max-age=300`，cache 5 分鐘） |
| `https://aws.amazon.com/api/dirs/items/search?item.directoryId=whats-new-v2&size=1` | JSON | **Miss** |
| `https://aws.amazon.com/cloudfront/` | HTML | **Miss** |

- 三個都由香港節點 `HKG61-P1` 回應。`Miss` 也經過 CloudFront，只是內容要回 origin 拿。
- API 第 2 次仍然是 `Miss`，所以應該是設成不 cache（推論，從外面看不到它的設定）。
- **HTML 不一定會 cache**：要不要 cache 由網站自己設定，不是看檔案類型。

---

## 3. 什麼會被 cache，cache 多久？

**看 HTTP method** **[文件]**：
- `GET`、`HEAD`：會。
- `OPTIONS`：可以選擇開啟。
- `POST` 等其他 method：永遠不會。所以 `POST /api/v1/chats/chat` 本來就不會被 cache。

**看 TTL（可以 cache 多久）** **[文件]**：
- Origin 有送 `Cache-Control: max-age`：照它的時間，但不超過你設的 Minimum / Maximum TTL 範圍。
- Origin 沒有送：用 Default TTL，預設是 **1 天**。

> [!warning] `/api/*` 要明確關掉 cache
> `GET /api/v1/knowledgeBases` 每個使用者的內容都不同。如果 cache 了，A 的列表可能送給 B。用 managed cache policy `CachingDisabled`，詳見 [02-Behaviors.md](02-Behaviors.md) <u>Section 3</u>。

---

## 4. 更新前端後，怎麼避免看到舊版？

| 做法 | 怎麼運作 | 適合 |
|---|---|---|
| **新檔名** | 內容一改，檔名就改，例如 `index-a1b2.js` → `index-c3d4.js`（示意） | JS、CSS、圖片 |
| **Invalidation** | 叫 CloudFront 丟掉舊的 cache | 檔名不能改的 `index.html` |

- AWS 建議經常更新的檔案用新檔名 **[文件]**。Vite build 出來的 JS / CSS 檔名預設就帶 hash。
- 所以部署前端時，只需要 invalidate `/index.html`。
- 每個月頭 1,000 個 invalidation path 免費，由帳號內所有 distribution 共用 **[文件]**。

> [!warning] Invalidation 清不到使用者的瀏覽器
> 它只清 CloudFront 的 cache。瀏覽器存了舊的 `index.html`，使用者就還會看到舊版。所以兩種檔案要送不同的 `Cache-Control`（未實測）：
> - `index.html`：`no-cache`，瀏覽器每次都先問有沒有新版。
> - 檔名帶 hash 的 JS / CSS：`max-age=31536000`，內容改了檔名就會變，可以放心存一年。

---

### 4.1 Invalidation 的路徑怎麼寫

假設改了 `/images/` 裡的圖片：

| 路徑 | 清掉什麼 |
|---|---|
| `/index.html` | 只有這個檔案 |
| `/images/*` | `/images/` 底下全部，包括子資料夾 |
| `/images/logo.*` | `logo.png`、`logo.jpg` 等 |
| `/*` | 整個 distribution |

- `*` 只能放在**最後**。放在中間會當成普通字元，例如 `/images/*.png` 不會清掉所有 PNG **[文件]**。
- 分大小寫 **[文件]**。
- 有 `*` 的路徑只算 **1 個** path，就算清掉幾千個檔案 **[文件]**。
- 用 AWS CLI 時，有 `*` 的路徑要加引號：`--paths "/images/*"` **[文件]**。

> `/*` 最簡單，但所有檔案都要重新回 origin 拿一次，之後一段時間會較慢（推論）。

---

## 5. CloudFront 還是 S3 Cross-Region Replication？

兩個都是把內容放近使用者，但做法不同：

| | CloudFront | S3 Cross-Region Replication（CRR） |
|---|---|---|
| 放在哪裡 | 全球的 edge location | 你選的幾個 region，每個都要設定 |
| 怎麼過去 | 有人要才去拿，存到 TTL 過期 | 新檔案自動複製過去 |
| 更新後 | TTL 內可能是舊版 | 接近即時；要保證 15 分鐘內，要另開 Replication Time Control **[文件]** |
| 適合 | 給全世界看、不常改的檔案，例如 `logo.png` | 經常更新、只有幾個 region 要用的檔案 |

- AsistAI 的 React build 用 CloudFront。
- CRR 的細節見 [04-Versioning-and-Replication.md](../S3/04-Versioning-and-Replication.md) <u>Section 2</u>。

> **官方文件來源**：
> - [How CloudFront works](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/HowCloudFrontWorks.html)
> - [Cache behavior settings](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistValuesCacheBehavior.html)
> - [Expiration](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Expiration.html)
> - [Invalidation](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Invalidation.html)、[路徑寫法](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/invalidation-specifying-objects.html)、[費用](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/PayingForInvalidation.html)
> - [S3 replication](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication.html)
