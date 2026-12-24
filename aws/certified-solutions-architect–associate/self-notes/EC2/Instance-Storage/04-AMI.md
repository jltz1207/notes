---
title: AMI（Amazon Machine Image）
aliases: [AMI, Amazon Machine Image]
tags: [aws, ec2, ami]
created: 2026-10-17
related: ["[[aws/certified-solutions-architect–associate/self-notes/EC2/Basics/01-Overview]]", "[[01-EBS]]", "[[02-EBS-Encryption]]"]
---

# AMI (Amazon Machine Image)

## 是什麼

- Instance 的自定義模板：一個已經裝好所有軟件的 image。
- 打包了 **Operating System**、**Software**、**Configuration** 和 **Monitoring** 工具。
- 可以從自訂的 AMI 建立 instance。
- 三種來源：**Public AMI**（AWS 提供）、**Own AMI**（自己建立）、**Marketplace AMI**（第三方提供）。

---
## 怎麼建立

① 選中 instance → Actions → Image and templates → **Create image**：

![Instances 列表選中 i-0a404d2f2e247ab5f（Running，t2.micro），選單 Image and templates → Create image](images/ami-create-image-menu.png)

② 建立後，在左側選單 **Images → AMIs** 找到：

![EC2 左側選單的 Images 區塊：AMIs、AMI Catalog](images/ami-sidebar.png)

③ 建立新 instance 時，在 **My AMIs → Owned by me** 選用：

![Launch instance 的 AMI 選擇：My AMIs 分頁，Owned by me，選中 DemoImage（ami-019206cd8b19c8ffa，Root device type: ebs）](images/ami-launch-from-my-amis.png)

- 用這個 AMI 開出的新 instance，原本 User Data 安裝的東西已經在裡面，不需要再寫任何 User Data。

---
## AMI vs User Data

| | **AMI** | **User Data** |
|---|---|---|
| 是什麼 | Image 模板 | 一段自動化腳本（通常是 Shell 或 cloud-init 格式） |
| 發生時間 | **啟動前**：EC2 還沒開機時就固定了 | **啟動時**：EC2 第一次開機時在背景以 `root` 權限執行 |
| 包含內容 | • OS（如 Ubuntu 22.04、Windows Server 2025、Amazon Linux 3）<br>• 預裝的軟件（如 Docker、Nginx、Python 環境）<br>• Volume 的映射設定 | • 系統更新（如 `apt-get update`）<br>• 從 GitHub 拉取最新代碼<br>• 設定環境變數（如資料庫連線字串）<br>• 下載並啟動臨時的 Docker 容器 |
| 特性 | **靜態、唯讀**。要修改就得開一台 EC2，改完再重新打包成新的 AMI | **動態**。每次啟動不同 EC2 時可以傳入不同 User Data，讓同一個 AMI 做出不同變化 |
| 比喻 | 買手機時原廠內建的作業系統（或整機備份的 Recovery 檔），一開機就長那樣 | 開機後自動執行的設定腳本 |

- User Data 預設**只在 EC2 第一次建立時執行一次**，之後的正常 Reboot 不會重複執行。

---
## Best Practice：Golden AMI + User Data

```mermaid
flowchart LR
    G["Golden AMI<br>OS 更新、Docker、AWS CLI、<br>日誌收集工具、核心依賴"] --> L["Auto Scaling 開新機器<br>開機時間大幅縮短"]
    U["User Data<br>拉最新代碼、注入 ENV=production、<br>向 ALB 註冊服務"] --> L
```

1. **大且不常變動的放進 AMI**：先更新 OS，把重型軟件（Docker、AWS CLI、日誌收集工具、核心依賴套件）安裝好並打包成專屬 AMI。Auto Scaling 時新機器的開機時間可以大幅縮短。
2. **小且經常變動的放進 User Data**：拉取最新代碼、注入當前環境變數（例如 `ENV=production` 或 `ENV=staging`），或向負載均衡器（ALB）註冊服務。
