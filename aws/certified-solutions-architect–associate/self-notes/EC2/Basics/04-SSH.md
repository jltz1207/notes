---
title: SSH 與連線到 EC2
aliases: [SSH, EC2 Instance Connect, key pair]
tags: [aws, ec2, ssh]
created: 2026-10-17
related: ["[[03-IAM-Role-for-EC2]]", "[[05-Purchasing-Options]]", "[[03-Security-Groups]]"]
---

# SSH 與連線到 EC2

## SSH 是什麼

**SSH (Secure Shell)** 是一種加密網絡協定，讓你透過不安全的網絡（例如 Internet）安全地連線並管理遠端電腦或 server。

- 和 HTTP / HTTPS 用不同的 port
- 同樣基於 TCP
- 傳輸全程加密

| Protocol | Default Port | Secure Version | Secure Port |
|---|---|---|---|
| SSH | 22 | SSH（本身已加密） | 22 |
| HTTP | 80 | HTTPS（HTTP + TLS） | 443 |
| SFTP | （經 SSH） | SFTP（經 SSH） | （經 SSH） |
| FTP | 21 | FTPS / FTPES | 989 / 990 |

---
## 運作方式

SSH 採用 **Client-Server 架構**：

- **SSH Client**：你實際使用、發起連線的電腦。
- **SSH Server**：你要存取和控制的遠端電腦或 server。

```mermaid
sequenceDiagram
    participant C as SSH Client（你的電腦）
    participant S as SSH Server（EC2 3.250.26.200）
    Note over C,S: ① Authentication & Key Exchange
    C->>S: 發起連線（port 22）
    S->>C: 出示 host key（ECDSA fingerprint）
    C->>C: 首次連線：用戶手動確認 yes（TOFU）
    C->>S: 協商出 symmetric key，之後全部加密
    Note over C,S: ② User Authentication（Key-Based）
    S->>C: 用 server 上的 public key 發出 challenge
    C->>S: 用 EC2Tutorial.pem（private key）證明身份
    S->>C: 登入成功：ec2-user@ip-172-31-33-135
```

1. **Authentication & Key Exchange**：client 和 server 建立加密連線。Server 向 client 證明自己的身份，雙方協商出一把 symmetric key，用來加密之後的所有通訊。
2. **User Authentication**：加密通道建立後，client 要證明自己有權限存取。兩種方法：
   - **Password Authentication**：輸入遠端帳戶的密碼。
   - **Key-Based Authentication（最安全）**：產生一對 key——**public key** 存在 server，**private key** 安全保存在 client。Server 用 public key 發出 challenge，client 用 private key 證明擁有權，private key 從不經網絡傳送。

基本指令（Linux / macOS terminal 或 Windows command line）：

```bash
ssh username@remote_host_ip
```

---
## SSH vs HTTPS

- **SSH**：為**遠端管理**而設。給特定 user 一個安全的 command-line 介面，執行指令、管理配置、在遠端 server 上搬移檔案。
- **HTTPS**：為**公開網頁瀏覽**而設。保護瀏覽器（client）和網站（server）之間的通訊，讓用戶安全傳送密碼、信用卡、個人資料。

| 特性 | SSH | HTTPS |
|---|---|---|
| **協定** | SSH | HTTP over TLS/SSL |
| **預設 Port** | 22 | 443 |
| **主要介面** | Command Line Interface（Terminal） | Graphical User Interface（Web Browser） |
| **信任驗證** | **TOFU**（Trust On First Use：首次登入時用戶手動接受 host key） | **CA Hierarchy**（預裝的受信任 Certificate Authorities 自動驗證） |
| **對象** | System administrators、developers、DevOps | 一般網民、瀏覽器 |
| **傳輸內容** | Terminal 指令、server 配置、scripts | 網頁（HTML/CSS/JS）、API payloads、表單資料 |

---
## 連線到 EC2 Linux VM

> [!warning] 不要把 IAM Access Key 放進 VM
> 在 VM 內輸入 IAM Access Key，其他能登入這台 VM 的用戶都會看到。要讓 EC2 存取 AWS，應該用 IAM Role，見 [../../IAM/03-IAM-Role-for-EC2.md](../../IAM/03-IAM-Role-for-EC2.md)。

---
### 方法 A：用 SSH client（PowerShell）

1. 從 AWS EC2 下載 private key 檔（`.pem`）。
2. 在 PowerShell 用 `ssh -i` 指定 key 檔連線：

```text
PS C:\Users\stephanemaarek\Desktop> ssh -i .\EC2Tutorial.pem ec2-user@3.250.26.200
The authenticity of host '3.250.26.200 (3.250.26.200)' can't be established.
ECDSA key fingerprint is SHA256:….
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
Warning: Permanently added '3.250.26.200' (ECDSA) to the list of known hosts.

       __|  __|_  )
       _|  (     /   Amazon Linux 2 AMI
      ___|\___|___|

[ec2-user@ip-172-31-33-135 ~]$
```

- `-i .\EC2Tutorial.pem`：指定 private key 檔。
- `ec2-user`：Amazon Linux AMI 的預設用戶名。
- 第一次連線時問 `yes/no` 那一步就是 **TOFU**：確認後 host key 寫入 known hosts，之後不會再問。

---
### 方法 B：EC2 Instance Connect

- 在瀏覽器內開 terminal，類似雲端上的 CLI，不需要自己保管 `.pem`。
- 條件：Security Group 必須允許 SSH（port 22）。

![EC2 Instance Connect 畫面：選擇用 Public IPv4 連線，Username 預設 ec2-user](images/ec2-instance-connect.png)

![Security Group inbound rules：兩條 SSH TCP 22 規則，一條 Custom 0.0.0.0/0，一條 Anywhere](images/ssh-inbound-rules.png)
