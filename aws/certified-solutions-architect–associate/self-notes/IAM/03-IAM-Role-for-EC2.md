---
title: 用 IAM Role 授權 EC2 存取 AWS
aliases: [EC2 IAM role, instance profile]
tags: [aws, iam, ec2]
created: 2026-10-17
related: ["[[aws/certified-solutions-architect–associate/self-notes/IAM/01-Concept]]", "[[02-Hands-On]]"]
---

# 用 IAM Role 授權 EC2 存取 AWS

概念見 [01-Concept.md](01-Concept.md) <u>Section IAM Roles</u>。

---
## 為什麼要用 IAM Role

在 EC2 上執行 AWS CLI，需要憑證。有兩種做法：

| 做法 | 問題 |
|---|---|
| ❌ 在 VM 內執行 `aws configure`，輸入 IAM Access Key | Access Key 會留在 VM 上，其他能登入這台 VM 的用戶都看得到 |
| ✅ 為 EC2 attach 一個 **IAM Role** | VM 上不存放任何長期憑證，由 EC2 扮演 role 取得權限 |

---
## 實作

① 為 EC2 的 IAM Role attach `IAMReadOnlyAccess` policy：

![IAM Role 的 permissions 已勾選 IAMReadOnlyAccess policy](images/iam-role-permissions.png)

② 在 EC2 內直接執行 `aws iam list-users`，沒有設定任何 Access Key 也能成功：

```text
[ec2-user@ip-172-31-2-132 ~]$ aws iam list-users
{
    "Users": [
        {
            "Path": "/",
            "UserName": "Anthony",
            "UserId": "AIDAXDSKVYV6MQ6W7ZNJO",
            "Arn": "arn:aws:iam::488709145980:user/Anthony",
            "CreateDate": "2025-12-19T09:38:35+00:00",
            "PasswordLastUsed": "2025-12-21T12:46:44+00:00"
        }
    ]
}
```

- 這個 call 成功，是因為 role 帶有 `iam:List*`（見 [02-Hands-On.md](02-Hands-On.md) <u>Section 例子 2</u>）。
- 如果 role 沒有 attach 這個 policy，同一個指令會被拒絕。
