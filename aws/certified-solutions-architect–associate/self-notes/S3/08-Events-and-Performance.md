---
title: S3 的事件通知、效能和大量操作
aliases: [S3 event notifications, multipart upload, Transfer Acceleration, byte-range fetch, Batch Operations, Storage Lens, Requester Pays]
tags: [aws, s3, performance, event-driven]
created: 2026-12-22
related: ["[[01-S3-Basics]]", "[[05-Storage-Classes]]", "[[07-Sharing-and-Protection]]"]
---

# S3 的事件通知、效能和大量操作

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，bucket 是示意。

---
## TL;DR

- **Event notification**：檔案一上傳，就自動通知 SQS、SNS、Lambda 或 EventBridge。
- **大檔案**：上傳用 multipart，下載用 byte-range，都是切開同時傳。
- **距離遠**：用 Transfer Acceleration。
- **大量 object**：用 Batch Operations 一次處理。

---
## 1. 上傳後自動處理

如果 AsistAI 改用 S3 存文件，上傳 `report.pdf` 就可以自動觸發 ingest（示意，不在現在的計劃裡）：

```mermaid
flowchart LR
    U["上傳 docs/report.pdf"] --> S["asistai-documents"]
    S -->|"ObjectCreated，只限 .pdf"| Q["SQS"]
    Q --> W["Worker：切 chunk，寫入 Chroma"]
```

- 可以按 prefix 和 suffix 篩選，例如只限 `docs/` 和 `.pdf` **[文件]**。
- 通常幾秒內送到，有時要一分鐘或更久 **[文件]**。
- **可能重複送，也不保證次序** **[文件]**。所以 worker 處理同一個檔案兩次，結果要一樣，即 idempotent（冪等）。

---
### 1.1 通知送去哪裡？

| 目的地 | 適合 |
|---|---|
| **SQS** | 排隊，由 worker 慢慢處理 |
| **SNS** | 同時通知多個訂閱者 |
| **Lambda** | 直接執行一小段程式，例如產生縮圖 |
| **EventBridge** | 送去更多 AWS 服務，或要更細的篩選 |

- **權限設在目的地**：SQS、SNS、Lambda 要用自己的 policy 允許 S3，不是給 S3 一個 role。
- **不支援 FIFO**：SQS FIFO 要經 EventBridge **[文件]**。

> [!warning] 小心無限循環
> Lambda 把縮圖寫回**同一個** bucket，又會觸發自己。用兩個 bucket，或只監聽某個 prefix **[文件]**。

---
## 2. 大檔案怎麼加快？

```mermaid
flowchart LR
    F["video.mp4：1 GB"] --> P1["Part 1：100 MB"]
    F --> P2["Part 2：100 MB"]
    F --> P3["其餘 parts"]
    P1 -->|"同時上傳"| S["S3 合併成一個 object"]
    P2 -->|"失敗：只重傳這個"| S
    P3 --> S
```

- 檔案切成多個 part 同時上傳，全部到齊後由 S3 合併成一個 object。
- 其中一個 part 失敗時只重傳那一個，不用整個 1 GB 重來。

| 方法 | 解決什麼 | 重點 |
|---|---|---|
| **Multipart upload** | 上傳大檔案 | 100 MB 或以上建議用 **[文件]**；一次 `PUT` 最多 5 GB **[文件]** |
| **Byte-range fetch** | 下載大檔案 | 用 `Range` header 同時拿不同部分 **[文件]**，也可以只拿檔案開頭 |
| **Transfer Acceleration** | 使用者離 bucket 很遠 | 先傳到最近的 edge location，再走 AWS 網路；另外收費 **[文件]** |

- **沒完成的 multipart 會一直收費** **[文件]**：用 lifecycle 清理，見 [05-Storage-Classes.md](05-Storage-Classes.md) <u>Section 3</u>。
- **Transfer Acceleration 用另一個網址**：`<bucket>.s3-accelerate.amazonaws.com`，bucket 名稱不能有 `.` **[文件]**。

<br/>

> **Transfer Acceleration 和 CloudFront 的分別**：兩個都用 edge location。
> - CloudFront 會 cache，適合很多人**下載**同一個檔案。
> - Transfer Acceleration 不 cache，主要用來加快**上傳**。

---
## 3. S3 每秒可以處理多少 request？

每個 partitioned prefix 每秒**至少** **[文件]**：

- 3,500 個 `PUT` / `COPY` / `POST` / `DELETE`
- 11,000 個 `GET` / `HEAD`

流量增加時 S3 會自動擴展，期間可能回 `503 Slow Down`，重試就可以 **[文件]**。把檔案分散到多個 prefix，總量就會增加，例如 4 個 prefix 平均讀取：4 × 11,000 = 44,000 個 `GET`。

> [!note] 和課程 slides 的差異
> Slides v49 寫 `GET` / `HEAD` 是 **5,500**，4 個 prefix 是 22,000。官方文件現在寫 11,000。考題可能還用舊數字。

<br/>

> 用 SSE-KMS 的話，可能會先撞到 KMS 的上限，見 [06-Encryption.md](06-Encryption.md) <u>Section 2</u>。

---
## 4. 管理大量 object

| 工具 | 做什麼 | 例子 |
|---|---|---|
| **S3 Inventory** | 定期列出 bucket 裡的 object | 找出哪些還沒加密 |
| **Batch Operations** | 對一份清單上的 object 做同一件事 | 全部改用 SSE-KMS、改 tag、從 Glacier 取回 |
| **Storage Lens** | 看整個 organization 的用量 | 找出增長最快的 bucket |
| **Requester Pays** | 由下載的人付 request 和流量費 | 分享很大的公開資料集 |

- **Batch Operations** 的清單可以用 Inventory 的報告或 CSV，完成後有報告 **[文件]**。
- **Storage Lens** 免費版可以查 14 天，付費版 15 個月 **[文件]**。
- **Requester Pays** 的下載者一定要有 AWS 身分，不能匿名；存放費仍由 bucket 擁有者付 **[文件]**。

> **官方文件來源**：
> - [Event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)、[目的地](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-how-to-event-types-and-destinations.html)、[篩選](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-how-to-filtering.html)
> - [效能](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html)、[效能建議](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-guidelines.html)
> - [Multipart upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)、[上傳](https://docs.aws.amazon.com/AmazonS3/latest/userguide/upload-objects.html)、[Transfer Acceleration](https://docs.aws.amazon.com/AmazonS3/latest/userguide/transfer-acceleration.html)
> - [Batch Operations](https://docs.aws.amazon.com/AmazonS3/latest/userguide/batch-ops.html)、[Storage Lens](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage_lens_basics_metrics_recommendations.html)、[Requester Pays](https://docs.aws.amazon.com/AmazonS3/latest/userguide/RequesterPaysBuckets.html)
