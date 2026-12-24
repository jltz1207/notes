---
title: S3 的 storage class 和 lifecycle
aliases: [S3 storage classes, Glacier, Intelligent-Tiering, lifecycle rules]
tags: [aws, s3, cost, storage]
created: 2026-12-22
related: [01-S3-Basics.md, 04-Versioning-and-Replication.md]
---

# S3 的 storage class 和 lifecycle

> [!note] 查證日期：2026-12-22
> - 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，bucket 是示意。
> - 價格來自課程 slides（v49，us-east-1），**未能在官網核對**，只用來比較高低。

---

## TL;DR

- **Storage class** 決定一個 object 的存放價錢和取回方式。
- 存得越便宜，**取回就越貴或越慢**。
- 不知道多久讀一次，用 **Intelligent-Tiering**。
- **Lifecycle rule** 自動把舊檔案搬去便宜的 class，或到期刪除。

---

## 1. 每日備份，30 天後幾乎不會再讀

`asistai-backups` 有 100 GB 備份，放在不同 class，每月存放費大約是：

| Storage class | 每 GB 每月 | 100 GB 每月 | 取回時間 |
|---|---|---|---|
| Standard | USD 0.023 | USD 2.30 | 即時 |
| Standard-IA | USD 0.0125 | USD 1.25 | 即時，但取回要收費 |
| Glacier Deep Archive | USD 0.00099 | USD 0.10 | 12 小時內 |

> 所以問題不是「哪個最便宜」，而是**多久讀一次、可以等多久**。

---

## 2. 怎麼選？

```mermaid
flowchart TD
    A{"知道多久讀一次嗎？"} -->|"不知道"| IT["Intelligent-Tiering"]
    A -->|"經常：React build"| ST["Standard"]
    A -->|"很少"| B{"要馬上讀到嗎？"}
    B -->|"要，每月一次：上月備份"| IA["Standard-IA"]
    B -->|"要，每季一次：季度報表"| GI["Glacier Instant Retrieval"]
    B -->|"可以等幾小時：去年備份"| GF["Glacier Flexible Retrieval"]
    B -->|"可以等 12 小時：7 年帳目"| GD["Glacier Deep Archive"]
```

各 class 的限制 **[文件]**：

| Class | Availability | AZ | 最少收費天數 | 最少收費大小 | 取回費 |
|---|---|---|---|---|---|
| Standard | 99.99% | 3 個或以上 | 無 | 無 | 無 |
| Intelligent-Tiering | 99.9% | 3 個或以上 | 無 | 無 | 無，但有監察費 |
| Standard-IA | 99.9% | 3 個或以上 | 30 | 128 KB | 有 |
| One Zone-IA | 99.5% | **1 個** | 30 | 128 KB | 有 |
| Glacier Instant | 99.9% | 3 個或以上 | 90 | 128 KB | 有 |
| Glacier Flexible | 99.99%（取回後） | 3 個或以上 | 90 | 無，每個 object 另加 40 KB | 有 |
| Glacier Deep Archive | 99.99%（取回後） | 3 個或以上 | 180 | 無，每個 object 另加 40 KB | 有 |

- **最少收費天數**：Standard-IA 的檔案放 10 天就刪，仍然收 30 天。
- **One Zone-IA**：那個 AZ 毀了，資料就沒有了。只放可以重新產生的檔案，例如縮圖。

> **IA** 是 Infrequent Access，不常存取。

---

### 2.1 Glacier 取回要多久？

| | Expedited | Standard | Bulk |
|---|---|---|---|
| Flexible Retrieval | 1–5 分鐘 | 3–5 小時 | 5–12 小時 |
| Deep Archive | 沒有 | 12 小時內 | 48 小時內 |

以上來自 **[文件]**。Glacier Instant Retrieval 是即時的，不用先取回。

---

### 2.2 Intelligent-Tiering 怎麼運作？

它按實際讀取情況自動搬 **[文件]**：

- 30 天沒讀 → Infrequent Access tier
- 90 天沒讀 → Archive Instant Access tier
- 可以另外開啟：90 天以上的 Archive Access、180 天以上的 Deep Archive Access

低於 128 KB 的檔案不會搬，一直留在 Frequent Access tier **[文件]**。

<br/>

> **S3 Express One Zone**：另一個方向，追求**速度**而不是便宜。
> - 資料只放在你選的一個 AZ，availability 是 99.95% **[文件]**。
> - 延遲低於 10 毫秒，適合 AI 訓練等大量讀取（來自 slides）。

---

## 3. Lifecycle rule：自動搬和自動刪

```mermaid
flowchart LR
    A["db/2026-12-22.dump<br>第 0 天：Standard"] -->|"第 30 天"| B["Standard-IA"]
    B -->|"第 90 天"| C["Glacier Flexible"]
    C -->|"第 365 天"| D["刪除"]
```

- **Transition**：搬去另一個 class。只能往更便宜、更冷的方向搬 **[文件]**。
- **Expiration**：到期刪除。

可以按 prefix、tag 或檔案大小篩選 **[文件]**，例如只套用到 `db/`。

**另外兩個常用的規則** **[文件]**：
- `NoncurrentVersionExpiration`：刪除 versioning 留下的舊版本。
- `AbortIncompleteMultipartUpload`：清理沒完成的 multipart upload，不清就會一直收費。

> [!warning] 低於 128 KB 的檔案預設不會搬
> 2024 年 9 月起，lifecycle 預設不搬小檔案 **[文件]**。大量小檔案可以先合併壓縮。

<br/>

> **考試常見的「30 天」規則**：從 Standard 搬去 IA，要先放滿 30 天。這次看的官方頁面只寫 30 天是 IA 的最少收費天數，沒有找到這條規則，所以未查證。

---

### 3.1 例子：刪除後 30 天內要馬上救回，一年內可以等 48 小時

1. 開 versioning，刪除只會加 delete marker。
2. 舊版本先搬去 Standard-IA：馬上可以讀。
3. 30 天後搬去 Glacier Deep Archive：Bulk 48 小時內取回。
4. 365 天後永久刪除。

---

### 3.2 不知道該設幾天？

**Storage Class Analysis** 會分析讀取情況，告訴你多少天之後適合搬。

- 只建議 Standard → Standard-IA，不包括 One Zone-IA 和 Glacier **[文件]**。
- 設定後 24–48 小時開始有資料 **[文件]**。

> **官方文件來源**：
> - [Storage classes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html)、[Intelligent-Tiering](https://docs.aws.amazon.com/AmazonS3/latest/userguide/intelligent-tiering-overview.html)、[Glacier 取回選項](https://docs.aws.amazon.com/AmazonS3/latest/userguide/restoring-objects-retrieval-options.html)
> - [Lifecycle](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html)、[搬移的限制](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-transition-general-considerations.html)、[規則的元素](https://docs.aws.amazon.com/AmazonS3/latest/userguide/intro-lifecycle-rules.html)、[篩選](https://docs.aws.amazon.com/AmazonS3/latest/userguide/intro-lifecycle-filters.html)
> - [Storage Class Analysis](https://docs.aws.amazon.com/AmazonS3/latest/userguide/analytics-storage-class.html)、[價格](https://aws.amazon.com/s3/pricing/)
