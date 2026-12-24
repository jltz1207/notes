---
title: EBS Volume 與 Snapshot
aliases: [EBS, EBS snapshot, Multi-Attach]
tags: [aws, ec2, ebs, storage]
created: 2026-10-17
related: ["[[04-AMI]]", "[[02-EBS-Encryption]]", "[[01-S3-Basics]]"]
---

# EBS Volume 與 Snapshot

## EBS Volume 是什麼

- **Persistent**：即使 instance 被 terminate，資料依然存在（前提是 Delete on Termination 已關閉，見下面 <u>Section Root Volume vs 其他 Volume</u>），可以把資料取回。
- **綁定單一 AZ**：位於 `us-east-1a` 的 volume 不能直接掛載到 `us-east-1b` 的 instance，除非先建立 Snapshot。
- **Network drive，不是物理硬碟**：透過網絡與 instance 通訊，因此可能有些許 latency。

![us-east-1a 有兩台 EC2 掛著 EBS（10 GB；100 GB + 50 GB），us-east-1b 有一台 EC2 掛 50 GB EBS，另有一個 10 GB EBS 處於 unattached 狀態](images/ebs-volumes-across-az.png)

- 一個 EC2 可以掛多個 EBS，但每個 EBS 只在自己的 AZ 內使用。
- EBS 可以不掛在任何 instance 上（unattached）。

---
### EBS Multi-Attach

一般來說，一個 EBS volume **同一時間只能 attach 到一個 EC2 instance**。

例外是 **EBS Multi-Attach**：必須是 Provisioned IOPS SSD（`io1` 或 `io2`）類型。

---
## EBS Volume Types

| 類型 | 介質 | 說明 |
|---|---|---|
| **gp2 / gp3** | SSD | General purpose，平衡價格與效能，適合大多數工作負載 |
| **io1 / io2 Block Express** | SSD | 最高效能，用於 mission-critical 的低延遲或高 throughput 工作負載 |
| **st1** | HDD | 低成本，適合經常存取、throughput 密集的工作負載 |
| **sc1** | HDD | 最低成本，適合較少存取的工作負載 |

- 只有 **gp2 / gp3** 和 **io1 / io2 Block Express** 可以作為 boot volume（root volume）。

---
## 在 instance 運行中掛載新 volume

步驟：create volume → attach volume 到 instance。

![Instance i-034466697feb9ef80 的 Block devices：/dev/xvda（8 GiB root）與 /dev/sdf（2 GiB，新掛載），兩者都是 Attached](images/ebs-block-devices.png)

---
## Root Volume vs 其他 Volume

| 特性 | **Root Volume** | **其他附加的 EBS volumes** |
|---|---|---|
| 來源 | 直接從啟動 EC2 時選擇的 **AMI** 還原而來 | 全新空白硬碟，或從某個 EBS Snapshot 還原的資料碟 |
| 內容 | 啟動 instance 用的 OS；首次啟動時 OS 從這裡引導，並執行 EC2 User Data | 應用程式數據、資料庫文件、日誌，與 OS 分開管理 |
| 預設刪除行為 | Instance terminated 時**一併刪除** | Instance 刪除後**保留** |
| Delete on Termination | 預設 **Enabled** | 預設 **Disabled** |
| 磁碟類型限制 | 只有 SSD（`gp2`/`gp3`、`io1`/`io2`）能作為 root volume | HDD（`st1`、`sc1`）不能作 root，只能作數據碟 |
| 數據持久性 | 不改設定的話，數據隨 instance 銷毀而消失 | 天然具備持久性，instance 刪除後變成 unattached，可重新掛到其他 instance |
| 可否在運行中分離 | 技術上可以強行分離，但 OS 會立刻崩潰 (Kernel Panic)。要更換 root volume，標準做法是先 **Stop** EC2 | 可以 |

---
## EBS Snapshot

把運行中或已停止的 EBS volume 在某一時間點的完整資料狀態，備份並儲存到 Amazon S3。

---
### 特性

**A. Incremental Backups（增量備份）**

- **首次快照**：複製 volume 上所有已寫入的 data blocks，即 Full Snapshot。
- **後續快照**：只複製自上一次快照以來有變動 (modified / dirty) 的 blocks。
- 底層是增量儲存（節省 S3 空間和成本），但對用戶而言，每個快照在邏輯上都是獨立的完整備份。
- 刪除舊快照時，AWS 會把仍被後續快照依賴的 blocks 合併到下一個快照，所以**刪除早期快照不會導致後期快照失效或資料遺失**。

```mermaid
flowchart LR
    S1["Snapshot 1（Full）<br>複製全部已寫入 blocks"] --> S2["Snapshot 2<br>只複製變動過的 blocks"]
    S2 --> S3["Snapshot 3<br>只複製變動過的 blocks"]
    S1 -.->|"刪除 Snapshot 1 時<br>仍被依賴的 blocks 併入下一個"| S2
```

- 每個 snapshot 在邏輯上都可以獨立還原，雖然實際只存了差異。

**B. Crash-Consistent（崩潰一致性）**

- 預設情況下快照是 crash-consistent：已寫入 EBS 的資料會完整保留，但還在 OS 記憶體快取 (RAM cache)、尚未 flush 到磁碟的資料**不會被捕捉**。
- **正式環境最佳實踐**：對高度敏感的資料庫（如 PostgreSQL / MSSQL）快照前，先暫停資料庫寫入 (Freeze I/O)、flush 快取，或直接 **Stop** EC2 再建立快照，確保 Application-Consistent。

---
### 使用場景

| 場景 | 做法 |
|---|---|
| **Disaster Recovery / Rollback** | 應用程式升級失敗、遭勒索軟件攻擊或人為誤刪時，用快照在幾分鐘內建立全新的 EBS volume，直接掛回 EC2 接管業務 |
| **跨 AZ 遷移** | EBS 和 ENI 一樣被限制在單一 AZ。要把 AZ-A 的硬碟移到 AZ-B：對 AZ-A 的 EBS 做快照 → 在 AZ-B 用該快照還原成新的 EBS |
| **跨 Region 遷移** | 把快照 Copy 到其他 Region（例如香港 → 東京），實現跨國機房遷移 |
| **建立自訂 AMI** | 把包含 OS 和特定後端環境（如 FastAPI + Docker）的系統碟快照註冊成 AMI，之後大量啟動一模一樣的 EC2（見 [04-AMI.md](04-AMI.md)） |

```mermaid
flowchart LR
    A["EBS @ us-east-1a"] -->|"① Create Snapshot"| S["Snapshot（存於 S3）"]
    S -->|"② Restore"| B["新 EBS @ us-east-1b"]
    S -->|"Copy 到其他 Region"| T["Snapshot @ 東京 Region"]
    S -->|"Register"| AMI["自訂 AMI"]
```

- Snapshot 是 EBS 跨 AZ / 跨 Region 移動的唯一途徑。

---
### Console 操作

- **建立快照**：選 volume → Actions → Create snapshot

![Volumes 列表選中 vol-066e0164889e6ed9f（gp2，2 GiB），Actions 選單中的 Create snapshot](images/ebs-create-snapshot.png)

- **Copy Snapshot**：可以複製到不同 AZ / Region。
- **Recreate（從 Snapshot 建立 volume）**：可以指定不同 AZ。
- **Recycle Bin（EBS snapshot 用）**：
  - 建立 retention setting（保留規則）
  - 設定刪除後保留多少天，期間內可以從 Recycle Bin 還原誤刪的快照
