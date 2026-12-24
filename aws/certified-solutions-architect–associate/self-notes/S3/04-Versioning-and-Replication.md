---
title: S3 的 versioning 和 replication
aliases: [S3 versioning, delete marker, MFA Delete, CRR, SRR]
tags: [aws, s3, backup, replication]
created: 2026-12-22
related: ["[[01-S3-Basics]]", "[[05-Storage-Classes]]", "[[07-Sharing-and-Protection]]"]
---

# S3 的 versioning 和 replication

> [!note] 查證日期：2026-12-22
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，bucket 和 version ID 是示意。

---
## TL;DR

- **Versioning** 保留每個 key 的舊版本。蓋掉或刪掉檔案，都可以救回來。
- 一般刪除只是加一個 **delete marker**；指定 version ID 刪除，才是永久刪除。
- **Replication** 自動把新 object 複製到另一個 bucket，兩邊都要先開 versioning。
- 每個版本都要收費，所以要配合 lifecycle 清理舊版本。

---
## 1. 誤刪了 `report.pdf`，怎麼救？

`asistai-documents` 開了 versioning，`report.pdf` 上傳過兩次，然後被刪掉：

```mermaid
flowchart LR
    A["上傳：v1"] --> B["再上傳：v2<br>v1 還在"]
    B -->|"DELETE report.pdf"| C["加上 delete marker<br>GET 回 404"]
    C -->|"刪掉 delete marker"| D["v2 又讀得到"]
```

- v1 和 v2 一直都在，delete marker 只是把它們蓋住。

| 動作 | 結果 |
|---|---|
| 刪除，不寫 version ID | 加 delete marker，可以救回 **[文件]** |
| 刪除，指定 version ID | **永久刪除那個版本**，救不回來 **[文件]** |

---
### 1.1 開 versioning 之前要知道

- 預設關閉。開了之後只能**暫停**，不能變回沒有 versioning 的狀態 **[文件]**。
- 開啟前已有的 object，version ID 是 `null` **[文件]**。
- 每個版本都是完整的檔案，不是只存差異，**全部都要收費** **[文件]**。
  - 用 lifecycle rule 清理舊版本，見 [05-Storage-Classes.md](05-Storage-Classes.md) <u>Section 3</u>。

> **`asistai-frontend` 要不要開**：好處是可以快速換回舊的 `index.html`。但從 git 重新 build 也可以，所以不是必要。

<br/>

> **MFA Delete**：多一重保護，永久刪除版本或更改 versioning 狀態時，要輸入 MFA 驗證碼 **[文件]**。
> - 只有 root 帳號可以開，而且要用 CLI 或 API，Console 不行 **[文件]**。
> - 不能和 lifecycle 一起用 **[文件]**。

---
## 2. Replication：自動複製到另一個 bucket

```mermaid
flowchart LR
    A["asistai-documents<br>us-east-1"] -->|"新的 report.pdf，非同步複製"| B["asistai-documents-dr<br>eu-west-1"]
    A -.->|"開啟前已有的 old.pdf：不會複製"| B
```

- 只有開啟之後的新檔案會自動複製；`old.pdf` 這種舊檔要另外處理。
- 複製是非同步的，所以兩邊會有短暫的不一致。

| | CRR（Cross-Region） | SRR（Same-Region） |
|---|---|---|
| 複製到 | 另一個 region | 同一個 region |
| 適合 | 法規要求、災難復原、離使用者較近 | 集中 log、正式環境複製到測試環境 |

**條件** **[文件]**：
- 兩邊都要開 versioning。
- 要給 S3 一個有複製權限的 IAM role。
- 兩個 bucket 可以屬於不同帳號。

---
### 2.1 哪些不會複製

- **開啟前已有的 object**：要另外用 S3 Batch Replication **[文件]**。
- **Delete marker**：預設不複製，可以選擇開啟 **[文件]**。
- **指定 version ID 的永久刪除**：不會複製，防止有人惡意刪掉兩邊 **[文件]**。
- **複製品不會再複製**：A → B、B → C 時，A 的檔案不會去到 C **[文件]**。

> **Replication 不能代替 versioning**：有人用錯誤的檔案蓋掉 `report.pdf`，錯誤的版本也會複製過去。能救回來，是因為兩邊都有舊版本（推論）。

<br/>

> **官方文件來源**：
> - [Versioning](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html)、[Delete marker](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DeleteMarker.html)、[刪除版本](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DeletingObjectVersions.html)
> - [MFA Delete](https://docs.aws.amazon.com/AmazonS3/latest/userguide/MultiFactorAuthenticationDelete.html)
> - [Replication](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication.html)、[條件](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-requirements.html)、[哪些會複製](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-what-is-isnot-replicated.html)
