---
title: IAM Console 實作
aliases: [root user, password policy, MFA]
tags: [aws, iam, hands-on]
created: 2026-10-17
related: ["[[aws/certified-solutions-architect–associate/self-notes/IAM/01-Concept]]", "[[03-IAM-Role-for-EC2]]"]
---

# IAM Console 實作

概念見 [01-Concept.md](01-Concept.md)。

---
## Root User vs IAM User

- **Root User**：建立帳戶時的初始 user。
- **IAM User**：在 root account 底下建立的 user。

![左：Root user 登入後的帳戶選單（Account ID 2196-3712-9727）；右：IAM user stephane 登入同一帳戶，選單顯示 IAM user 名稱](images/iam-root-vs-iam-user-login.png)

---
## Policy 例子

Policy 可以 attach 到 user，也可以 attach 到 group。

---
### 例子 1：Allow 所有 actions、所有 resources

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": "*",
            "Resource": "*"
        }
    ]
}
```

---
### 例子 2：IAMReadOnlyAccess

Console 顯示這個 policy 允許的 API calls：

![IAMReadOnlyAccess 的 Permissions 頁面：IAM 中 74 of 187 actions，Read 類 34 of 35，例如 GenerateCredentialReport、GetAccessKeyLastUsed 等，Resource 全部為 All resources](images/iam-read-only-access-policy.png)

JSON 內容——只允許以 `Get` 和 `List` 開頭的 API calls（加上幾個特定 actions）：

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "iam:GenerateCredentialReport",
                "iam:GenerateServiceLastAccessedDetails",
                "iam:Get*",
                "iam:List*",
                "iam:SimulateCustomPolicy",
                "iam:SimulatePrincipalPolicy"
            ],
            "Resource": "*"
        }
    ]
}
```

- `iam:Get*`、`iam:List*` 用 wildcard 一次涵蓋所有讀取類 API，所以 Console 顯示 Read 34 of 35。

---
## Password Policy

可以選 IAM default 或 Custom：

![Edit password policy 畫面：Custom 模式下可設最小長度（6–128，預設 8）、大小寫字母、數字、特殊字元、密碼過期、過期需管理員重設、允許用戶自改密碼、防止重用](images/iam-password-policy.png)

---
## MFA

在 Security credentials 頁面為 user 設定 MFA（例如用手機等實體裝置）：

![Root user 的 My security credentials 頁面，顯示「MFA not activated for root user」警告及 Assign MFA 按鈕](images/iam-root-mfa.png)

---
## 建立 Access Key

![IAM user 的 Security credentials 分頁：Console sign-in、MFA (0)、Access keys (0)，紅圈標示 Create access key 按鈕](images/iam-user-security-credentials.png)
