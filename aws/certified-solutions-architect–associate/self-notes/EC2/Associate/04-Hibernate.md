---
title: EC2 Hibernate
aliases: [EC2 Hibernate, 休眠]
tags: [aws, ec2]
created: 2026-10-17
related: ["[[03-Instance-Store]]", "[[03-ENI]]", "[[01-IP-Addresses]]"]
---

# EC2 Hibernate

## 這是什麼

- 暫時不用 server 時讓它休眠：AWS 把**作業系統記憶體 (RAM) 中的所有狀態保存到 EBS**，然後關機，**停止 compute（vCPU / RAM）計費**。
- 重新啟動 (wake up) 時不用經歷完整的 OS 開機流程，而是把磁碟中的狀態倒回記憶體，所有執行中的應用程式、執行緒和暫存都無縫恢復到休眠前的狀態。

---
## 圖解：底層運作

```mermaid
flowchart LR
    A["① Freeze<br>OS 暫停所有用戶層級程序"] --> B["② Memory Dump<br>RAM 全部寫入 EBS root volume<br>預先配置的 swap / dump file"]
    B --> C["③ Power Off<br>狀態變 Stopped<br>釋放 vCPU、RAM"]
    C --> D["④ Resume<br>分配新的計算資源<br>dump file 載回 RAM"]
```

1. **Freeze**：OS 收到訊號，暫停所有用戶層級的應用程式。
2. **Memory Dump**：RAM 內所有資料（執行中的行程、核心快取、開放的連線狀態等）完整寫入 **EBS root volume** 預先配置好的 swap space / dump file。
3. **Power Off**：寫完後 instance 轉為 `Stopped`。宿主機釋放 vCPU 和 RAM，**AWS 停止收取 compute 費用**（EBS 儲存和 Elastic IP 仍要付費）。
4. **Resume**：再次 Start 時，AWS 分配新的計算資源，把 EBS 內的 dump file 載回 RAM，應用程式幾秒內恢復運作。

---
## 優勢

- **Fast Bootstrap**：跳過 OS 初始化與應用程式重載。
- **Maintain Context**：記憶體中執行到一半的任務、未寫完的暫存、複雜的環境狀態都保留。

---
## 限制

因為要把整塊 RAM 寫進硬碟，所以限制很嚴格：

| 項目 | 限制 |
|---|---|
| **Root volume 類型** | 必須是 **EBS**（通常 `gp3` 或 `io2`），**不能用 Instance Store**（關機資料就全毀） |
| **Root volume 空間** | 除 OS 外，**剩餘可用空間必須大於 RAM 容量**。例：16 GB RAM 的 EC2，root volume 至少要留大於 16 GB 的空白空間 |
| **Root volume 加密** | **必須加密**，防止記憶體中的敏感資料（解密金鑰、連線密碼）以明文落地 |
| **Instance family** | 不是所有機型都支援，主要是常見的 `C`、`M`、`R`、`T` 系列（如 `t3`、`m5`、`c5`）；slides 列出 C3、C4、C5、I3、M3、M4、R3、R4、T2、T3 等 |
| **RAM 大小** | 必須**小於 150 GB** |
| **Instance size** | 不支援 bare metal |
| **AMI** | 必須支援 Hibernate Agent：Amazon Linux 2、Amazon Linux 2023、Ubuntu、RHEL、CentOS、Windows Server 等 |
| **購買選項** | On-Demand、Reserved、Spot 都可以 |
| **休眠時長** | 一個 instance **不能休眠超過 60 天** |

> [!note] 和 slides 的差異
> 原筆記寫 RAM 「通常必須小於 100 GB」；slides p.93 寫的是 **less than 150 GB**，這裡以 slides 為準。「不支援 bare metal」、「On-Demand / Reserved / Spot 都可用」、「不能休眠超過 60 天」三點是原筆記沒有、從 slides p.93 補上的。
