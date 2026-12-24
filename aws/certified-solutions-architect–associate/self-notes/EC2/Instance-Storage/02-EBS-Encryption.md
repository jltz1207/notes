---
title: EBS Encryption
aliases: [EBS encryption, encrypted snapshot]
tags: [aws, ec2, ebs, encryption]
created: 2026-10-17
related: ["[[01-EBS]]", "[[04-AMI]]"]
---

# EBS Encryption

確保附加在 EC2 上的 EBS volume，不論在**靜態儲存**、**資料傳輸**還是**備份**狀態下，都不會被未授權的第三方或底層物理硬件看到。

---
## 加密了什麼

| 範圍 | 說明 |
|---|---|
| **Data at rest** | 寫入磁碟內的所有檔案、資料庫數據都以加密狀態儲存 |
| **Data in transit** | 資料在 EC2 instance 與底層 EBS 儲存 server 之間傳輸時就已加密 |
| **Snapshots** | 從加密 volume 建立的所有 snapshot 自動加密 |
| **從快照還原的 volume** | 用加密快照還原出來的新 EBS 也必定是加密的 |

---
## 為什麼不能直接加密一個使用中的 volume

**不能對使用中的 EBS volume 原地加密。** 就像不能在別人開車時重新噴漆——要先停下來、處理、再繼續。

- EC2 運行時，OS 和應用程式（例如 FastAPI 後端或資料庫）正以每秒數千次的速度在 EBS blocks 上讀寫 (I/O Operations)。
- 如果允許「原地加密」，系統就必須從 block 01 開始，一邊讀明文、一邊用 KMS 金鑰轉成密文、再寫回 block 01，這會導致：
  - **Race Condition（資料不一致）**：OS 正準備寫入一筆新資料到 block 05，而加密引擎也剛好在重寫 block 05，造成寫入衝突，**檔案系統直接損壞** (File System Corruption)。
  - **Locking Overhead（鎖定開銷）**：為防止上述衝突，底層必須把正在加密的 block 鎖住，導致 OS 的 I/O 請求被無限期掛起 (Hang)，整台 EC2 卡死無回應。
- 在 AWS 軟件定義儲存的底層架構中，一個 EBS volume 的基本屬性（是否加密、加密中繼資料、對應的 KMS 金鑰）在 `CreateVolume` API 被呼叫時就已固定，之後不可變。

---
## 怎麼加密：EBS → Snapshot → Copy & Encrypt → 新 EBS

```mermaid
flowchart LR
    A["vol-old123<br>未加密，運行中"] -->|"① Create Snapshot"| S["Snapshot<br>凍結的副本，資料靜止"]
    S -->|"② Copy 並勾選 Encrypt"| E["加密的 Snapshot<br>沒有應用程式在用，無時間壓力"]
    E -->|"③ Create Volume"| B["vol-new456<br>已加密"]
    A -.->|"原 volume 繼續讀寫，不受影響"| A
```

1. **Create Snapshot**：原 volume 繼續被應用程式讀寫，snapshot 是凍結的副本，資料靜止，可以安全加密。
2. **Encrypt Snapshot Copy**：讀 snapshot block → 加密 → 寫入**新的**加密 snapshot。沒有應用程式在使用它，沒有時間壓力。
3. **Create New Volume from Encrypted Snapshot**：得到 snapshot 當下所有資料的加密版本。

---
### 切換後

最常見的做法是兩個 volume 都保留，改用加密的那個：

| Volume | 狀態 | 角色 |
|---|---|---|
| `vol-new456`（Encrypted） | **ACTIVE** | EC2 重啟後的正式 volume |
| `vol-old123`（Unencrypted） | **INACTIVE** | 保留作 backup / rollback |

- 切換 root volume 需要先 Stop EC2（見 [01-EBS.md](01-EBS.md) <u>Section Root Volume vs 其他 Volume</u>）。
- Snapshot 之後寫入舊 volume 的資料不會出現在新 volume 裡，所以切換前要停止寫入。（推論：步驟 ① 的 snapshot 只包含建立當下的資料）
