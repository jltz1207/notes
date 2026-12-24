---
title: EC2 Placement Groups
aliases: [placement group, cluster, spread, partition]
tags: [aws, ec2, high-availability]
created: 2026-10-17
related: ["[[01-IP-Addresses]]"]
---

# Placement Groups

Placement Group 是控制 instance 在底層物理硬件上如何分佈的策略。

---
## 三種策略比較

| | **Cluster** | **Spread** | **Partition** |
|---|---|---|---|
| 分佈方式 | 集中在**單一 AZ** 內的底層硬件 | 每個 instance 放在**不同的物理硬件** | 分散到多個 partition，每個 partition 有自己的一組 racks |
| 可否跨 AZ | ❌ 同一 AZ | ✅ | ✅ 同一 Region 內多個 AZ |
| 數量限制 | — | 每個 AZ 每個 group 最多 **7 個 instances** | 每個 AZ 最多 **7 個 partitions**；可擴展到數百個 instances |
| 優點 | 極致網絡性能：開啟 Enhanced Networking 時 instances 之間 **10 Gbps** bandwidth，低 latency、高 throughput | 大幅降低多個 instances 同時失效的風險 | 一個 partition 失效（例如整個 rack 壞掉）不會影響其他 partitions |
| 缺點 | 該 AZ 故障（rack 故障或電力失效）時，所有 instances **同時失效** | 每個 AZ 只能 7 個 instances | 一個 partition 失效會影響該 partition 內的多個 instances |
| 使用場景 | 需要快速完成的 Big Data jobs；對網絡延遲極敏感的應用 | 需要最大化 High Availability 的 Critical Applications，instances 之間相互隔離 | 大型分散式、數據密集工作負載：**HDFS**、**HBase**、**Cassandra**、**Kafka** |

```mermaid
flowchart TD
    Q{"最在意什麼？"} -->|"網絡速度：Big Data job 要快速完成"| C["Cluster<br>同一 AZ、10 Gbps"]
    Q -->|"每台機器互相隔離：Critical App"| S["Spread<br>每 AZ 每 group 最多 7 台"]
    Q -->|"大量機器但要隔離故障：Kafka、Cassandra"| P["Partition<br>每 AZ 最多 7 partitions"]
```

- Cluster 用容錯換速度，Spread 用數量上限換隔離，Partition 介於兩者之間。

---
## Cluster

![Cluster placement group：6 台 EC2 全部在同一個 AZ 內互相連接](images/placement-group-cluster.png)

---
## Spread

![Spread placement group：us-east-1a/1b/1c 三個 AZ，每台 EC2 各自在 Hardware 1 到 Hardware 6 上](images/placement-group-spread.png)

---
## Partition

- Instance 可以透過 **Metadata** 得知自己所屬的 partition。

![Partition placement group：us-east-1a 有 Partition 1、2，us-east-1b 有 Partition 3，每個 partition 有 4 台 EC2](images/placement-group-partition.png)

---
## 實作

在建立 instance 時，於 Advanced settings 中選擇 Placement group：

![Launch instance 的 Advanced settings：Placement group name 下拉選單及 Create new placement group 連結](images/placement-group-launch-setting.png)
