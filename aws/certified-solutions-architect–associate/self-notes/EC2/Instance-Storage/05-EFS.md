---
title: EFS（Elastic File System）
aliases: [EFS, Elastic File System, Mount Target]
tags: [aws, ec2, efs, storage]
created: 2026-10-17
related: ["[[01-S3-Basics]]", "[[01-EBS]]", "[[03-Instance-Store]]"]
---

# EFS (Elastic File System)

## 是什麼

- 給多台 EC2 instances 共用的**共享資料夾**（類似企業內部的 NAS，或可以讓多台電腦同時同步讀寫的 Google Drive / OneDrive）。
- EFS 有自己的 ENI（即 Mount Target，見下面 <u>Section Mount Target</u>）。

```mermaid
flowchart TD
    W["Web Server<br>us-east-1a"] --> E["EFS<br>同一個共享檔案系統"]
    A["App Server<br>us-east-1b"] --> E
    B["Batch Job<br>us-east-1c"] --> E
```

- 不同 AZ 的 instances 同時存取同一個檔案系統，看到的內容完全同步。

---
## 優勢

- **支援多台 instance 同時掛載**：這是 EFS 最強的地方。一個 EFS 可以同時被成百上千台 EC2、ECS 容器或 Lambda 函數掛載並同時讀寫，所有機器看到的檔案內容完全同步。
- **Elastic（自動彈性擴展）**：
  - 建立時不需要決定買 100 GB 還是 1 TB
  - 存入檔案時**自動變大**，刪除檔案時**自動變小**
  - 只為實際使用的儲存量付費

---
## EFS vs EBS

| 特性 | **EBS (Elastic Block Store)** | **EFS (Elastic File System)** |
|---|---|---|
| 主要定位 | 單台電腦的內置硬碟（虛擬專屬硬碟） | 辦公室的共享網絡硬碟 (NAS) |
| 連接數量 | 預設只能接一台 EC2 | 可以同時接成百上千台 EC2 / 容器 |
| 容量管理 | 必須手動指定大小（例如固定 50 GB） | 自動擴展，無限容量，用多少算多少 |
| 速度與延遲 | 極快，超低延遲，適合作 OS 碟、跑數據庫 | 中等，因為走網絡傳輸，延遲比 EBS 稍高 |
| 價格 | 較便宜 | 較貴（大約是標準 EBS 的 3 倍） |
| 最適合 | PostgreSQL、Chroma DB、作業系統 boot 碟 | 用戶上傳的媒體檔案、多機共享的設定檔 |

---
## 使用場景

| 場景 | 說明 |
|---|---|
| **多台後端 server 的共享目錄** | 為應付高流量開了 3 台 EC2 跑 Backend API。用戶上傳的大頭貼如果存在其中一台 EC2 的 EBS，另外兩台就看不到。上傳目錄設在 EFS，3 台就能立即共享 |
| **網頁內容管理（如 WordPress）** | 多台網頁 server 同時讀取同一個程式碼目錄和靜態圖片庫 |
| **大數據與 AI 訓練** | 多個並行的 ML worker 同時讀取同一個大型數據集，或寫入日誌 |

---
## Throughput Mode

| 模式 | 說明 |
|---|---|
| **Bursting**（預設） | 效能隨儲存量增加而提升（slides p.115：1 TB = 50 MiB/s + burst 到 100 MiB/s） |
| **Enhanced → Elastic** | 隨工作負載自動擴展 |
| **Enhanced → Provisioned** | 設定 throughput 範圍，24/7 保證 throughput |

- Enhanced 的兩種模式，**讀寫速度和存了多少資料完全脫鉤**：即使只存 1 GB 的設定檔，依然可以有極高讀寫速度。

---
## Mount Target

Mount Target 就是一張**虛擬網卡 (ENI)**，讓 VPC 內的 EC2 可以透過私有 IP 連到 EFS。

![ap-east-1（香港）Region：EFS file system 在 VPC 之上；AZ ap-east-1a 和 ap-east-1b 的 Private Subnet 各有一個 EFS Mount Target（ENI，私有 IP 10.0.3.5、10.0.4.5，掛 SG-EFS）；Public Subnet 的 EC2-A、EC2-B 經 NFS（port 2049）連到本地 AZ 的 Mount Target，跨 AZ 連線則延遲和成本較高](images/efs-mount-targets-architecture.png)

- EFS 檔案系統在邏輯上存在，但本身沒有可以直接連的網絡位址。
- AWS 在**每個 AZ 的 Subnet** 為它開一個實體的網絡入口（Mount Target），每個 AZ 需要一個。
- EC2 透過私有 IP 連到**本地 AZ** 的 Mount Target，使用 NFS（port 2049）。

> [!note] 和原筆記的差異
> 原筆記和上圖都把 EFS 描述為「懸浮在 S3 雲端裡的檔案庫（logical object in S3）」。EFS 是獨立的 NFS 檔案系統服務，資料不是存放在 S3 裡。這裡只把它當作「邏輯上存在、沒有直接網絡位址」的比喻。

---
## File System Type：Regional vs One Zone

![建立 EFS 時的 File system type 選項：Regional（跨多個 AZ 儲存，最高可用性與耐久性）或 One Zone（單一 AZ 內持續可用）](images/efs-file-system-type.png)

| | **Regional（Standard）** | **One Zone** |
|---|---|---|
| 資料複製 | 寫入時在 Region 內**多個 AZ**（通常至少 3 個）同步複製 | 必須**指定一個 AZ**（例如 `ap-east-1a`），只在該 AZ 內的多個機櫃間複製，**不會跨 AZ** |
| Mount Target | 可在 VPC 所有 Subnet（所有 AZ）建立，不論 EC2 在哪個 AZ 都以本地延遲存取 | 只能在指定的 AZ。其他 AZ 的 EC2 仍可跨 AZ 讀寫，但有額外跨 AZ 傳輸費用，延遲稍高 |

```mermaid
flowchart TD
    FS["EFS Regional File System<br>fs-regional-123"] --> A["AZ us-east-1a<br>Data Copy 1"]
    FS --> B["AZ us-east-1b<br>Data Copy 2"]
    FS --> C["AZ us-east-1c<br>Data Copy 3"]
```

- Regional 模式下每個 AZ 都有一份資料副本，所以任何一個 AZ 故障都不會影響存取。

Regional 的好處：

1. 可以承受 AZ 故障
2. 自動 failover（流量自動導到健康的 AZ）
3. 防範物理災難
4. 改善效能與延遲（client 連到最近的 AZ）
5. 分散負載（應付流量高峰）
6. 防範資料損壞

---
## EFS Security Groups

Security Group 用來精細控制 EC2 與 EFS 之間的網絡流量。

> 為 EFS 建立 Security Group，就是把特定 Security Group 掛在 EFS 的 ENI（Mount Target）上，像是擋在這個網絡入口前的防火牆。

---
### 實作

① 為 EFS 的每個 Mount Target 設定 Security Group：

![EFS Network 設定：eu-west-1a、1b、1c 三個 AZ 各有一個 Mount Target，都掛上 sg-0600b2c430ec51f45（efs-demo）](images/efs-network-settings.png)

② 建立 instance 時在 File systems 選 EFS 並加入共享檔案系統：

![Launch instance 的儲存設定：Volume 1（AMI Root，8 GiB gp2），File systems 選 EFS，Add shared file system](images/efs-launch-instance-storage.png)

- Console 會自動把需要的 Security Group（含 inbound rules）注入到 instance 和 EFS，讓兩者可以互通。

③ 在 EC2 上確認可以讀寫掛載的 EFS：

```text
[ec2-user@ip-172-31-22-220 ~]$ ls /mnt/efs/fs1/
[ec2-user@ip-172-31-22-220 ~]$ sudo su
[root@ip-172-31-22-220 ec2-user]# echo "hello world" > /mnt/efs/fs1/hello.txt
[root@ip-172-31-22-220 ec2-user]# cat /mnt/efs/fs1/hello.txt
hello world
```

- 在另一台掛同一個 EFS 的 instance 上，也能讀到這個 `hello.txt`。
