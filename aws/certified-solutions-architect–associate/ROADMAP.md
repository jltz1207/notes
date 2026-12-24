---
title: AWS SAA-C03 學習 Roadmap
aliases: [SAA-C03, Solutions Architect Associate]
tags: [aws, certification, roadmap]
created: 2026-10-17
related: ["[[Global-Infrastructure]]", "[[aws/certified-solutions-architect–associate/self-notes/EC2/Basics/01-Overview]]"]
---

# AWS Certified Solutions Architect – Associate（SAA-C03）學習 Roadmap

來源：[AWS Certified Solutions Architect Slides v49.pdf](<slides/AWS Certified Solutions Architect Slides v49.pdf>)，共 **879 頁**，分成 **30 個 section**（目錄在 p.3–5）。

> [!note] 頁碼對照
> 表中「頁碼」是**完整版 PDF** 的頁碼。每個 section 另有 split PDF（按 Section 名稱打開，存放在 `slides/PhaseN - …/`），split 檔從第 1 頁開始：split 檔第 k 頁 = 完整版第（起始頁 + k − 1）頁。例：<u>Section 5</u> 完整版 p.94–118 = split 檔第 1–25 頁。

---
## 總覽

```mermaid
flowchart TD
    P1["Phase 1 基礎<br>Section 1–2 · p.14–40"] --> P2["Phase 2 Compute 與 Storage 核心<br>Section 3–5 · p.41–118"]
    P2 --> P3["Phase 3 HA、Database、DNS<br>Section 6–9 · p.119–267"]
    P3 ==>|"checkpoint：Section 9 Classic SA"| P4["Phase 4 S3 與 Content Delivery<br>Section 10–14 · p.268–376"]
    P4 --> P5["Phase 5 Decoupling 與 Modern Compute<br>Section 15–18 · p.377–515"]
    P5 ==>|"checkpoint：Section 18 Serverless Architectures"| P6["Phase 6 Data、Analytics、ML<br>Section 19–21 · p.516–577"]
    P6 --> P7["Phase 7 Operations、Identity、Security<br>Section 22–24 · p.578–699"]
    P7 --> P8["Phase 8 Networking（VPC）<br>Section 25 · p.700–777"]
    P8 ==>|"checkpoint：Section 27 More SA"| P9["Phase 9 架構整合與考試準備<br>Section 26–30 · p.778–877"]
```

- 三個 checkpoint（<u>Section 9</u>、<u>Section 18</u>、<u>Section 27</u>）都是 case study sections。到了這幾節，先試試能不能從頭解釋每個架構選擇，再繼續往下讀。
- 份量最重的是 Phase 8，VPC 一個 section 就有 78 頁；其次是 Phase 5 和 Phase 4。

---
## Phase 1｜基礎（p.14–40）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 1 | [Getting Started with AWS](<slides/Phase1 - 基礎/[Phase1] - [01 Getting Started with AWS].pdf>) | 14–23 | • Regions<br>• Availability Zones<br>• Edge Locations（PoP）<br>• 怎樣選 Region<br>• Global vs Regional services |
| 2 | [IAM](<slides/Phase1 - 基礎/[Phase1] - [02 IAM].pdf>) | 24–40 | • Users / Groups / Policies（JSON 結構與繼承）<br>• Password Policy<br>• MFA<br>• Access Keys<br>• CLI / SDK<br>• IAM Roles for Services<br>• Credentials Report<br>• Best Practices |

---
## Phase 2｜Compute 與 Storage 核心（p.41–118）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 3 | [EC2 – Basics](<slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [03 EC2 – Basics].pdf>) | 41–77 | • Instance Types（General / Compute / Memory / Storage Optimized）<br>• User Data<br>• Security Groups<br>• 常用 ports<br>• SSH / Instance Connect<br>• **Purchasing Options**（On-Demand、Reserved、Savings Plans、Spot、Dedicated Host / Instance、Capacity Reservations）<br>• Spot Fleets |
| 4 | [EC2 – Associate](<slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [04 EC2 – Associate].pdf>) | 78–93 | • Public vs Private IP<br>• Elastic IP<br>• **Placement Groups**（Cluster / Spread / Partition）<br>• ENI<br>• EC2 Hibernate |
| 5 | [EC2 – Instance Storage](<slides/Phase2 - Compute 與 Storage 核心/[Phase2] - [05 EC2 – Instance Storage].pdf>) | 94–118 | • EBS（Snapshots、Volume Types gp/io/st/sc、Multi-Attach、Encryption）<br>• AMI<br>• Instance Store<br>• **EFS**（Performance modes、Storage Classes）<br>• EBS vs EFS |

---
## Phase 3｜High Availability、Database、DNS（p.119–267）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 6 | [High Availability & Scalability](<slides/Phase3 - HA、Database、DNS/[Phase3] - [06 High Availability & Scalability].pdf>) | 119–160 | • Vertical vs Horizontal scaling<br>• **ELB**（CLB / ALB / NLB / GWLB）<br>• Target Groups<br>• Sticky Sessions<br>• Cross-Zone LB<br>• SSL/SNI<br>• Connection Draining<br>• **Auto Scaling Group** 與 Scaling Policies |
| 7 | [RDS, Aurora & ElastiCache](<slides/Phase3 - HA、Database、DNS/[Phase3] - [07 RDS, Aurora & ElastiCache].pdf>) | 161–193 | • RDS（Read Replicas vs Multi-AZ、Storage Auto Scaling、RDS Custom）<br>• **Aurora**（Endpoints、Serverless、Global、Cloning、Babelfish）<br>• Backups / Restore<br>• RDS Proxy<br>• ElastiCache（Redis vs Memcached、caching patterns） |
| 8 | [Amazon Route 53](<slides/Phase3 - HA、Database、DNS/[Phase3] - [08 Amazon Route 53].pdf>) | 194–227 | • DNS 基礎<br>• Record Types<br>• Hosted Zones（Public / Private）<br>• TTL<br>• **CNAME vs Alias**<br>• **Routing Policies**（Simple / Weighted / Latency / Failover / Geolocation / Geoproximity / IP-based / Multi-Value）<br>• Health Checks<br>• Hybrid DNS 與 Resolver Endpoints |
| 9 | [Classic Solutions Architecture](<slides/Phase3 - HA、Database、DNS/[Phase3] - [09 Classic Solutions Architecture].pdf>) | 228–267 | • 用三個 case study 把 Phase 1–3 串起來：WhatIsTheTime.com（stateless）<br>• MyClothes.com（stateful）<br>• MyWordPress.com；3-tier 架構<br>• **Elastic Beanstalk** |

> [!note] Checkpoint
> <u>Section 9</u> 是第一個 checkpoint。如果三個 case study 看不懂，先回頭補 Phase 2–3，再往下讀。

---
## Phase 4｜S3 與 Content Delivery（p.268–376）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 10 | [Amazon S3](<slides/Phase4 - S3 與 Content Delivery/[Phase4] - [10 Amazon S3].pdf>) | 268–293 | • Buckets / Objects<br>• Bucket Policies<br>• Block Public Access<br>• Static Website<br>• Versioning<br>• **Replication（CRR / SRR）**<br>• **Storage Classes**（Standard / IA / Glacier tiers / Intelligent-Tiering / Express One Zone） |
| 11 | [S3 – Advanced](<slides/Phase4 - S3 與 Content Delivery/[Phase4] - [11 S3 – Advanced].pdf>) | 294–313 | • Lifecycle Rules<br>• Storage Class Analysis<br>• Requester Pays<br>• Event Notifications<br>• Performance（Multipart、Transfer Acceleration、Byte-Range Fetch）<br>• Batch Operations<br>• Storage Lens |
| 12 | [S3 – Security](<slides/Phase4 - S3 與 Content Delivery/[Phase4] - [12 S3 – Security].pdf>) | 314–336 | • **Encryption**（SSE-S3 / SSE-KMS / DSSE-KMS / SSE-C / Client-side）<br>• in-transit encryption<br>• CORS<br>• MFA Delete<br>• Access Logs<br>• Pre-Signed URLs<br>• Glacier Vault Lock<br>• Object Lock<br>• Access Points<br>• Object Lambda |
| 13 | [CloudFront & Global Accelerator](<slides/Phase4 - S3 與 Content Delivery/[Phase4] - [13 CloudFront & Global Accelerator].pdf>) | 337–351 | • CloudFront Origins（S3 / ALB / EC2）<br>• Geo Restriction<br>• Cache Invalidation<br>• Unicast vs Anycast IP<br>• **Global Accelerator vs CloudFront** |
| 14 | [AWS Storage Extras](<slides/Phase4 - S3 與 Content Delivery/[Phase4] - [14 AWS Storage Extras].pdf>) | 352–376 | • Snowball（Edge Computing）<br>• **FSx**（Windows / Lustre / NetApp ONTAP / OpenZFS）<br>• **Storage Gateway**（S3 File / Volume / Tape Gateway）<br>• Transfer Family<br>• DataSync<br>• Storage Comparison 總表 |

---
## Phase 5｜Decoupling 與 Modern Compute（p.377–515）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 15 | [Integration & Messaging](<slides/Phase5 - Decoupling 與 Modern Compute/[Phase5] - [15 Integration & Messaging].pdf>) | 377–415 | • **SQS**（Standard / FIFO、Visibility Timeout、配合 ASG）<br>• **SNS**（Fan Out、FIFO、Message Filtering）<br>• **Kinesis Data Streams**<br>• Amazon Data Firehose<br>• SQS vs SNS vs Kinesis<br>• Amazon MQ |
| 16 | [Containers on AWS](<slides/Phase5 - Decoupling 與 Modern Compute/[Phase5] - [16 Containers on AWS].pdf>) | 416–440 | • Docker 基礎<br>• **ECS**（EC2 vs Fargate launch type、IAM Roles、LB 整合、EFS volumes、Service Auto Scaling、EventBridge 觸發）<br>• ECR<br>• EKS |
| 17 | [Serverless Overview](<slides/Phase5 - Decoupling 與 Modern Compute/[Phase5] - [17 Serverless Overview].pdf>) | 441–493 | • **Lambda**（Limits、Concurrency、Cold Start、Provisioned Concurrency、SnapStart、VPC 內的 Lambda、配 RDS Proxy）<br>• CloudFront Functions vs Lambda@Edge<br>• **DynamoDB**（Capacity Modes、DAX、Streams、Global Tables、TTL、Backups）<br>• **API Gateway**<br>• Step Functions<br>• **Cognito**（User Pools vs Identity Pools） |
| 18 | [Serverless Architectures](<slides/Phase5 - Decoupling 與 Modern Compute/[Phase5] - [18 Serverless Architectures].pdf>) | 494–515 | • Case studies：MyTodoList（mobile app）<br>• MyBlog.com（serverless website）<br>• Microservices<br>• Software updates offloading |

---
## Phase 6｜Data、Analytics、ML（p.516–577）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 19 | [Databases in AWS](<slides/Phase6 - Data、Analytics、ML/[Phase6] - [19 Databases in AWS].pdf>) | 516–529 | • **選 database 的判斷**（RDS / Aurora / ElastiCache / DynamoDB / S3 總結）<br>• DocumentDB<br>• Neptune<br>• Keyspaces（Cassandra）<br>• Timestream |
| 20 | [Data & Analytics](<slides/Phase6 - Data、Analytics、ML/[Phase6] - [20 Data & Analytics].pdf>) | 530–562 | • **Athena**（Federated Query）<br>• **Redshift**（Spectrum、Snapshots）<br>• OpenSearch<br>• EMR<br>• QuickSight<br>• **Glue**（Data Catalog）<br>• Lake Formation<br>• Managed Flink<br>• MSK（Kafka）vs Kinesis<br>• Big Data Ingestion Pipeline |
| 21 | [Machine Learning](<slides/Phase6 - Data、Analytics、ML/[Phase6] - [21 Machine Learning].pdf>) | 563–577 | • Rekognition<br>• Transcribe<br>• Polly<br>• Translate<br>• Lex & Connect<br>• Comprehend（Medical）<br>• SageMaker AI<br>• Kendra<br>• Personalize<br>• Textract<br>_只需知道每個 service 用在甚麼情境_ |

---
## Phase 7｜Operations、Identity、Security（p.578–699）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 22 | [Monitoring, Audit & Performance](<slides/Phase7 - Operations、Identity、Security/[Phase7] - [22 Monitoring, Audit & Performance].pdf>) | 578–621 | • **CloudWatch**（Metrics、Logs、Logs Insights、Subscriptions、Unified Agent、Alarms、Composite Alarms、各種 Insights）<br>• **EventBridge**<br>• **CloudTrail**（Events、Insights）<br>• **AWS Config**（Rules、Remediation）<br>• CloudWatch vs CloudTrail vs Config |
| 23 | [Advanced Identity](<slides/Phase7 - Operations、Identity、Security/[Phase7] - [23 Advanced Identity].pdf>) | 622–650 | • **AWS Organizations**（OU、**SCP**、Tag Policies）<br>• IAM Conditions<br>• Resource Policies vs IAM Roles<br>• Permission Boundaries<br>• **Policy Evaluation Logic**<br>• IAM Identity Center<br>• Directory Services（AD）<br>• Control Tower |
| 24 | [Security & Encryption](<slides/Phase7 - Operations、Identity、Security/[Phase7] - [24 Security & Encryption].pdf>) | 651–699 | • **KMS**（Key types、Key Policies、Multi-Region Keys、跨 region / account 複製 snapshot）<br>• SSM Parameter Store<br>• Secrets Manager<br>• ACM<br>• CloudHSM vs KMS<br>• **WAF / Shield / Firewall Manager**<br>• DDoS best practices<br>• GuardDuty<br>• Inspector<br>• Macie |

---
## Phase 8｜Networking（p.700–777）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 25 | [Amazon VPC](<slides/Phase8 - Networking/[Phase8] - [25 Amazon VPC].pdf>) | 700–777 | • CIDR<br>• Subnets<br>• Internet Gateway<br>• Route Tables<br>• Bastion Host<br>• **NAT Instance vs NAT Gateway**<br>• **NACL vs Security Group**（Ephemeral Ports）<br>• **VPC Peering**<br>• **VPC Endpoints**（Gateway vs Interface / PrivateLink）<br>• Flow Logs<br>• **Site-to-Site VPN**<br>• VPN CloudHub<br>• **Direct Connect**<br>• **Transit Gateway**<br>• Traffic Mirroring<br>• IPv6 與 Egress-only IGW<br>• Networking Costs<br>• Network Firewall |

> [!note] 前面埋下的伏筆
> VPC 是最大的單一 section，共 78 頁。在 <u>Section 3</u> 讀到的 Security Group、在 <u>Section 17</u> 讀到的「Lambda in VPC」，到這裡才會完整串起來。

---
## Phase 9｜架構整合與考試準備（p.778–877）

| # | Section | 頁碼 | 重點 topics |
|---|---|---|---|
| 26 | [Disaster Recovery & Migrations](<slides/Phase9 - 架構整合與考試準備/[Phase9] - [26 Disaster Recovery & Migrations].pdf>) | 778–804 | • **RPO / RTO**<br>• 4 種 DR 策略（Backup & Restore → Pilot Light → Warm Standby → Multi Site）<br>• Elastic Disaster Recovery<br>• **DMS** 與 SCT<br>• RDS / Aurora migration<br>• AWS Backup（Vault Lock）<br>• Application Discovery Service<br>• Application Migration Service（MGN）<br>• VMware Cloud on AWS |
| 27 | [More Solutions Architecture](<slides/Phase9 - 架構整合與考試準備/[Phase9] - [27 More Solutions Architecture].pdf>) | 805–826 | • Event processing patterns（Lambda / SNS / SQS / Fan Out / EventBridge）<br>• Caching Strategies<br>• **怎樣 block 一個 IP**（NACL / ALB / NLB / WAF / CloudFront）<br>• HPC<br>• Highly available EC2 instance |
| 28 | [Other Services](<slides/Phase9 - 架構整合與考試準備/[Phase9] - [28 Other Services].pdf>) | 827–854 | • CloudFormation<br>• SES<br>• Pinpoint<br>• **Systems Manager**（Session Manager / Run Command / Patch Manager）<br>• Cost Explorer<br>• Cost Anomaly Detection<br>• Outposts<br>• AWS Batch（vs Lambda）<br>• AppFlow<br>• Amplify<br>• Instance Scheduler |
| 29 | [White Papers & Architectures](<slides/Phase9 - 架構整合與考試準備/[Phase9] - [29 White Papers & Architectures].pdf>) | 855–861 | • **Well-Architected Framework**（6 pillars）<br>• Well-Architected Tool<br>• Trusted Advisor |
| 30 | [Exam Review & Tips](<slides/Phase9 - 架構整合與考試準備/[Phase9] - [30 Exam Review & Tips].pdf>) | 862–877 | • 刷 practice exam<br>• 用刪去法<br>• 讀 Whitepapers 與 service FAQ<br>• 考試形式<br>• 之後的 certification paths |

---
## 份量分配

| Section | 頁數 |
|---|---|
| <u>Section 25</u> Amazon VPC | 78 |
| <u>Section 10</u>–<u>Section 12</u> S3（三節合計） | 69 |
| <u>Section 17</u> Serverless Overview | 53 |
| <u>Section 22</u> Monitoring, Audit & Performance | 44 |
| <u>Section 6</u> High Availability & Scalability | 42 |
| <u>Section 8</u> Amazon Route 53 | 34 |
| <u>Section 20</u> Data & Analytics | 33 |
| <u>Section 7</u> RDS, Aurora & ElastiCache | 33 |

- 讀書時間大致按頁數比例分配就可以，VPC 要預留最多時間。

---
## 必做的比較表

這些都是從 slides 標題中的「vs」整理出來的，也是考題最常出現的二選一或三選一：

| 範疇 | 比較 |
|---|---|
| Storage | • EBS vs EFS<br>• Instance Store vs EBS<br>• FSx 四種<br>• Storage Gateway 三種 |
| Load Balancing | • ALB vs NLB vs GWLB |
| Database | • RDS Read Replica vs Multi-AZ<br>• DAX vs ElastiCache<br>• Redis vs Memcached |
| DNS / Edge | • CNAME vs Alias<br>• CloudFront vs Global Accelerator<br>• CloudFront Functions vs Lambda@Edge |
| Messaging | • SQS vs SNS vs Kinesis<br>• Kinesis Data Streams vs Firehose<br>• Kinesis vs MSK |
| Ops / Audit | • CloudWatch vs CloudTrail vs Config |
| Security | • KMS vs CloudHSM<br>• WAF vs Shield vs Firewall Manager<br>• IAM Roles vs Resource-Based Policies |
| Networking | • NAT Gateway vs NAT Instance<br>• Security Group vs NACL<br>• Gateway vs Interface Endpoint |
| Compute | • Batch vs Lambda<br>• ECS EC2 vs Fargate launch type |

