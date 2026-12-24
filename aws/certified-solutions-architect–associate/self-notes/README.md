# AWS Certified Solutions Architect – Associate (SAA-C03) — Index

> 由單一的 `AWS Certified Solutions Architect – Associate_.md` 自學筆記拆分而成，按 topic 分資料夾。每個資料夾對應的 slides section 寫在各自的 README 開頭。

- [ROADMAP.md](../ROADMAP.md) — 依 slides 整理的 30 個 section、9 個學習 Phase 與頁碼

---
## Getting Started

- [Getting-Started/Global-Infrastructure.md](Getting-Started/Global-Infrastructure.md) — Regions、怎樣選 Region、Availability Zones、High Availability

---
## IAM

- [IAM/README.md](IAM/README.md) — Users / Groups、Policy 結構與例子、IAM Roles、MFA、Access Keys

---
## EC2

- [EC2/README.md](EC2/README.md) — EC2 總 index，分成三個 subfolder：
  - [EC2/Basics/](EC2/Basics/README.md) — EC2 配置、User Data、Stop vs Terminate、Instance Types、Security Groups、SSH、Purchasing Options
  - [EC2/Associate/](EC2/Associate/README.md) — Private / Public / Elastic IP、Placement Groups、ENI、Hibernate
  - [EC2/Instance-Storage/](EC2/Instance-Storage/README.md) — EBS、Snapshot、EBS Encryption、Instance Store、AMI、EFS

---
## S3

- [S3/README.md](S3/README.md) — Bucket / object / key、存取控制（bucket policy、Block Public Access）、靜態網站與 CORS、versioning、storage classes、加密、pre-signed URL、事件通知與效能

---
## CloudFront

- [CloudFront/README.md](CloudFront/README.md) — CDN 與入口的概念、behavior 路由、cache 與 invalidation、origin 類型（S3 / custom / VPC）、安全防護（Shield、WAF）、signed URL、Global Accelerator

---
## Serverless

- [Serverless/Lambda-Concept.md](Serverless/Lambda-Concept.md) — Serverless 定義、你負責 vs AWS 負責、EC2 vs Lambda

---
## VPC

- [VPC/01-VPC-Basics.md](VPC/01-VPC-Basics.md) — VPC 概念與架構圖、CIDR（`/16`、`/24`）、Subnets、保留的 5 個 IP
- [VPC/02-Internet-Gateway.md](VPC/02-Internet-Gateway.md) — IGW 的作用
- [VPC/03-Route-Tables.md](VPC/03-Route-Tables.md) — Route table 的作用、public 和 private subnet 的規則
- [VPC/04-NAT-Gateway.md](VPC/04-NAT-Gateway.md) — NAT Gateway 詳解：用 AsistAI 部署方案 B 當例子、route table 設定、和 IGW 的分別、費用與限制
- [VPC/05-Security-Group-vs-NACL.md](VPC/05-Security-Group-vs-NACL.md) — 作用層級、stateful / stateless、Allow / Deny、規則評估方式
