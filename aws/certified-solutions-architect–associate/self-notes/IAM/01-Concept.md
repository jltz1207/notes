---
title: IAM 核心概念
aliases: [IAM, IAM policy, IAM role]
tags: [aws, iam, security]
created: 2026-10-17
related: ["[[02-Hands-On]]", "[[03-IAM-Role-for-EC2]]"]
---

# IAM 核心概念

對應 slides <u>Section 2</u> [IAM](<../../slides/Phase1 - 基礎/[Phase1] - [02 IAM].pdf>)（完整版 p.24–40 = split 檔第 1–17 頁）。

IAM (Identity and Access Management) 是 AWS 的核心安全服務，屬於 **Global service**，不局限於特定 Region。

---
## Users 與 Groups

- **Root account**：建立 AWS 帳戶時預設產生。權限最高，最佳實踐是不日常使用、不與他人分享，只用於帳戶初始設置。
- **Users**：代表組織內的具體人員，遵循 **One physical user = One AWS user**。
- **Groups**：集合相同職能的 Users，例如 **Developers** 或 **Audit Team**。
  - Group 內只能包含 Users，**不能包含其他 Groups**。
  - User 不一定要屬於 Group，也可以同時屬於多個 Groups。

---
## Permissions 與 Policies

- **Policies**：用 **JSON documents** 撰寫，定義 Users 或 Groups 的權限。可以 attach 到 user，也可以 attach 到 group。
- **Least privilege principle**：AWS 安全的核心理念——不要給超過用戶所需的權限。

---
### Policy 結構

| 欄位 | 說明 |
|---|---|
| **Version** | 策略語言版本，通常為 `"2012-10-17"` |
| **Statement** | 一個或多個權限陳述，每個包含以下欄位 |
| └ **Effect** | `Allow` 或 `Deny` |
| └ **Action** | 允許或拒絕的 API 調用列表，例如 `s3:GetObject` |
| └ **Resource** | 操作所應用的資源列表 |
| └ **Condition** | 策略生效的特定條件 |

實際的 policy 例子見 [02-Hands-On.md](02-Hands-On.md)。

---
## IAM Roles

有些 AWS services 需要代表你執行操作。這時把權限分配給 **IAM Role**，再由該 service 扮演 (assume) 這個 role。常見的有 **EC2 Instance Roles**、**Lambda Function Roles**。

EC2 實作例子見 [03-IAM-Role-for-EC2.md](03-IAM-Role-for-EC2.md)。

---
## Security Tools 與認證

| 工具 | 層級 | 用途 |
|---|---|---|
| **MFA (Multi Factor Authentication)** | User | 密碼 + 安全裝置；即使密碼被盜，帳戶也不會輕易受損 |
| **IAM Credentials Report** | Account-level | 列出帳戶內所有 users 及其各項憑證的狀態 |
| **IAM Access Advisor** | User-level | 顯示授予用戶的服務權限及最後存取時間，用來審計並落實 Least privilege |

MFA 裝置選項：

- **Virtual MFA device**：Google Authenticator、Authy
- **U2F Security Key**
- **Hardware Key Fob**

---
## 存取 AWS 的方式

| 方式 | 保護方式 |
|---|---|
| **AWS Management Console** | 瀏覽器登入，受密碼 + MFA 保護 |
| **AWS CLI**（Command Line Interface） | **Access Keys** |
| **AWS SDK**（Software Developer Kit） | **Access Keys** |

- Access Keys = **Access Key ID** + **Secret Access Key**。
- 絕對不要分享你的 Access Keys。

---
## Password Policy

可以設置 Password policy 提升安全性，例如：

- 最小長度
- 要求特定字符類型
- **Password expiration**
- 防止重複使用舊密碼

Console 設定畫面見 [02-Hands-On.md](02-Hands-On.md)。
