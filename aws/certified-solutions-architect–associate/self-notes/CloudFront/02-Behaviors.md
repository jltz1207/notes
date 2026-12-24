---
title: CloudFront 的 behavior
aliases: [CloudFront behavior, cache behavior, path pattern, origin request policy]
tags: [aws, cloudfront, behavior, cache]
created: 2026-12-22
related: ["[[01-CloudFront-Basics]]", "[[04-Origins]]", "[[03-Caching]]"]
---

# CloudFront 的 behavior

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。其他是一般做法或推論。沒有在 AWS 上實測，例子來自 [AsistAI 部署計劃](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md)。

---
## TL;DR

- **Behavior** 是 CloudFront 的路由規則：看 URL path，決定 request 送去哪個 origin、怎麼處理。
- 由上而下比對，**第一個符合的就用**。`*` 永遠排最後。
- `/api/*` 不 cache，因為回應每個人都不同，cache 了可能把 A 的資料送給 B。

---
## 1. 一個 request 會用哪個 behavior？

AsistAI 有兩個 behavior：

| 順序 | Path pattern | Origin | Cache | Methods |
|---|---|---|---|---|
| 0 | `/api/*` | EC2（FastAPI） | 關 | 全部（要用 `POST`） |
| Default | `*` | S3（React 網頁） | 開 | `GET`、`HEAD` |

```mermaid
flowchart TD
    R1["POST /api/v1/chats/chat"] --> Q{"符合 /api/* 嗎？"}
    R2["GET /index.html"] --> Q
    Q -->|"是：POST /api/v1/chats/chat"| EC2["EC2：FastAPI"]
    Q -->|"否：GET /index.html 落到 *"| C["查 cache，沒有才去 S3"]
```

- CloudFront 按列表順序比對，用第一個符合的，不會再往下看 **[文件]**。
- Default（`*`）一定存在，而且最後才比對 **[文件]**。
- 所以**越具體的要放越前**：`/api/public/*` 放在 `/api/*` 後面，就永遠不會用到。

---
## 2. 每個 behavior 可以設定什麼

| 設定 | 決定什麼 | `/api/*` 的選擇 |
|---|---|---|
| **Origin** | 送去哪裡，見 [04-Origins.md](04-Origins.md) | EC2 |
| **Viewer protocol policy** | HTTP 怎麼處理 | 只准 HTTPS，或轉去 HTTPS |
| **Allowed methods** | 准許哪些 method | 全部 |
| **Cache policy** | TTL 和 cache key | `CachingDisabled`（TTL 全部是 0 **[文件]**） |
| **Origin request policy** | 把哪些 header、cookie、query string 傳給 origin | `AllViewerExceptHostHeader` |
| **Function** | 在節點上改 request 或 response | 不掛 |

> **Cache key** 是 CloudFront 用來分辨「是不是同一份內容」的依據。預設只有 distribution 的網域和 URL path **[文件]**，不包括 header、cookie 和 query string。

---
## 3. 為什麼 `/api/*` 不 cache？

網頁檔案所有人拿到的都一樣，API 的回應通常**每個人、每次都不同**。假設 `/api/*` 開了 cache，而 cache key 用預設值：

```mermaid
sequenceDiagram
    participant A as Alice
    participant CF as CloudFront
    participant E as EC2
    participant B as Bob
    A->>CF: GET /api/v1/knowledgeBases（Alice 的 token）
    CF->>E: 沒有 cache，轉發
    E-->>CF: Alice 的列表
    CF-->>A: Alice 的列表（同時存進 cache）
    B->>CF: GET /api/v1/knowledgeBases（Bob 的 token）
    CF-->>B: 有 cache：Alice 的列表
```

- 兩個 request 的 path 一樣，cache key 就一樣。CloudFront 不知道是不同的人。
- 官方文件也有這個警告：轉發了 `Authorization` 但沒放進 cache key，有權限和沒權限的人可能拿到同一份 cache **[文件]**。

**把 `Authorization` 放進 cache key 可以嗎？** 可以分開每個人，但不值得：
- **會過時**：Alice 新增 knowledge base 後，TTL 內仍然看到舊列表。
- **很少命中**：每人一份 cache，幾乎不會重複使用。

> Chat 本來就 cache 不到：它用 `POST`，見 [03-Caching.md](03-Caching.md) <u>Section 3</u>。

---
### 3.1 不 cache，為什麼還要經過 CloudFront？

- **同一個網域**：網頁和 API 都在 `app.example.com`，不用設 CORS。
- **HTTPS**：對外的憑證由 CloudFront 處理。
- **保護 EC2**：可以設成只接受 CloudFront 的連線。

---
### 3.2 例外

「API 不 cache」是安全的預設，不是硬性規定。符合兩個條件就可以 cache：
- 所有人看到的都一樣。
- 可以接受稍舊的資料。

例如 `GET /api/public/models`（示意）：另開一個 behavior，給它短 TTL，放在 `/api/*` 前面。

---
## 4. 容易踩的坑

- **Path 不會被刪短**：CloudFront 把原本的 path 送去 origin **[文件]**。所以 FastAPI 的 route 要包含 `/api`。
- **`/api/*` 不包括 `/api`**：後面沒有斜線的 `/api` 會落到 S3（推論：pattern 裡有 `/api/`，文件沒有直接說明）。
- **分大小寫**：`/API/v1/chats/chat` 不符合 `/api/*` **[文件]**。
- **比對時不看 query string 和 cookie** **[文件]**。
- **`Authorization` 預設會被拿掉** **[文件]**：後端收不到 JWT，就會回 401。要用 origin request policy 轉發。
- **Function 改了 URI，也不會重新選 behavior 或 origin** **[文件]**。

> **官方文件來源**：
> - [Cache behavior settings](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistValuesCacheBehavior.html)
> - [Cache key](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/understanding-the-cache-key.html)
> - [Managed cache policies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-cache-policies.html)、[managed origin request policies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-origin-request-policies.html)
> - [轉發 `Authorization`](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/add-origin-custom-headers.html)
> - [Edge function 的限制](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/edge-function-restrictions-all.html)
