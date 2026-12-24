---
title: AsistAI 的 AWS 部署詳解
aliases: [AWS deployment explained, AsistAI AWS 架構說明]
tags: [aws, cloudfront, ec2, rds, deployment]
created: 2026-12-21
related: ["[[frontend-and-aws-deployment-20261220]]"]
---

# AsistAI 的 AWS 部署詳解

> [!note] 查證日期：2026-12-21
> - 這篇解釋[部署計劃](frontend-and-aws-deployment-20261220.md)的 Phase 2 和 Phase 3：每個元件為什麼存在、怎麼接在一起。
> - 標 **[文件]** 的說法對照過 AWS 官方文件，來源見 <u>Section 9</u>。其他是推論或一般做法。
> - 全部還沒在 AWS 上實測。網域 `app.example.com` 是示意。

---
## TL;DR

- **CloudFront 是唯一入口**：網頁走 S3，`/api/*` 走 EC2。同一個網域，所以不用設 CORS。
- **只用一台 EC2**，因為 Chroma、檔案、ingestion worker 都綁在同一台機器上。
- **最容易踩的坑**：
  - 用 custom error response 處理 SPA 路由，會弄壞 API 的 403 / 404。
  - Agent 安靜超過 30 秒，CloudFront 會切斷 SSE。
- **CloudFront 怎麼連 EC2 還沒決定**，兩個方案的比較在 <u>Section 4</u>。

---
## 1. 為什麼只用一台 EC2

如果開兩台，同一個使用者的 request 可能落在不同機器：

```mermaid
flowchart LR
    U["使用者"] -->|"1. 上傳 report.pdf"| A["EC2-A"]
    A --> CA["A 的 Chroma：有 report.pdf"]
    U -->|"2. 問 report.pdf 的內容"| B["EC2-B"]
    B --> CB["B 的 Chroma：空的，查不到"]
```

有三樣東西綁在機器上：
- Chroma 是本機目錄。
- 上傳的檔案在本機磁碟。
- Ingestion worker 和 API 是同一個 process。

> 先把這三樣搬走（計劃的 Phase 4），才能換成 ECS 多開。

---
## 2. 一個 request 怎麼走

```mermaid
flowchart LR
    B["瀏覽器：app.example.com"] -->|"GET /"| CF["CloudFront"]
    B -->|"POST /api/v1/chats/chat"| CF
    CF -->|"/*（可 cache）"| S3["S3：index.html, JS, CSS"]
    CF -->|"/api/*（不 cache）"| EC2["EC2：FastAPI"]
    EC2 --> RDS["RDS：使用者, 對話"]
    EC2 --> EBS["EBS：Chroma, 檔案"]
    EC2 --> LLM["Gemini / Groq / Tavily"]
```

CloudFront 的基本概念見 [01-CloudFront-Basics.md](../../certified-solutions-architect–associate/self-notes/CloudFront/01-CloudFront-Basics.md)。

CloudFront 用 **behavior**（路徑規則）決定 request 送去哪個 **origin**（來源）。

| Behavior | Origin | Cache | 設定重點 |
|---|---|---|---|
| `/*` | S3 | 開 | OAC、CloudFront Function |
| `/api/*` | EC2 | 關 | 轉發 `Authorization` 和 query string、允許 POST |

**`/api/*` 為什麼要另外設定**：
- **轉發 `Authorization`**：CloudFront 預設會把它拿掉 **[文件]**，後端收不到 JWT，每次都回 401。
  - 用 managed origin request policy `AllViewerExceptHostHeader`，會轉發 `Authorization` **[文件]**。
- **關掉 cache**：用 managed cache policy `CachingDisabled`。
  - 如果轉發了 `Authorization` 又開 cache，A 的回應可能送給 B **[文件]**。

---
## 3. 前端：S3 + CloudFront

### 3.1 S3 bucket 不公開

**OAC**（Origin Access Control）讓 CloudFront 用自己的身分讀 bucket。Bucket policy 只允許你的 distribution，所以沒有人能繞過 CloudFront 直接讀 S3。

---
### 3.2 重新整理 `/kb/123` 會壞掉

`/kb/123` 是 React Router 的路徑，S3 裡沒有這個檔案，所以重新整理時 S3 會回錯誤。

常見解法是設 custom error response，把 403 / 404 換成 `index.html`。**這裡不能用**，因為它套用到整個 distribution **[文件]**：

```mermaid
flowchart LR
    subgraph BAD["custom error response"]
        R1["GET /api/v1/knowledgeBases/999"] --> E1["FastAPI 回 404 JSON"]
        E1 -->|"被換掉"| H1["前端收到 200 + index.html"]
    end
    subgraph GOOD["CloudFront Function，只掛 /*"]
        R2["GET /kb/123"] -->|"改寫路徑"| H2["S3 回 index.html"]
        R3["GET /api/v1/knowledgeBases/999"] -->|"不經過 Function"| E3["前端收到 404 JSON"]
    end
```

改用 CloudFront Function，掛在 `/*` 的 viewer request（未實測）：

```javascript
function handler(event) {
  var request = event.request;
  // No file extension means it is a client-side route
  if (!request.uri.includes('.')) {
    request.uri = '/index.html';
  }
  return request;
}
```

---
## 4. CloudFront 怎麼連到 EC2（待決定）

使用者到 CloudFront 已經是 HTTPS。問題在下一段：如果 CloudFront 用 HTTP 連 EC2，密碼和 JWT 在這段沒有加密。

| | A. Public subnet + TLS | B. VPC origin + NAT |
|---|---|---|
| EC2 位置 | Public subnet，有 public IP | Private subnet，沒有 public IP |
| 加密 | EC2 自己裝憑證 | 走 AWS 私有連線；要端到端加密仍可再加 TLS |
| 擋掉其他人 | Prefix list + secret header | Security group 就夠 |
| 多出的月費 | Public IPv4 約 USD 3.65 | NAT Gateway 約 USD 33，另加流量費 |
| 主要麻煩 | 憑證要更新 | 多設 NAT 和 route table |

**A 的細節**：
- 憑證必須由公開 CA 簽發 **[文件]**，self-signed 不行。可用 Let's Encrypt。
  - Security group 只開給 CloudFront，所以 HTTP 驗證會失敗，要用 DNS 驗證（推論）。
- Security group 只允許 prefix list `com.amazonaws.global.cloudfront.origin-facing` **[文件]** 進 443。
- 這個 list 是**所有人**的 CloudFront。別人可以建一個 distribution 指向你的 EC2。
  - 所以要讓 CloudFront 加一個 secret header，後端沒看到就回 403。

**B 的細節**：
- EC2 可以在 private subnet，但 VPC 仍要有 Internet Gateway **[文件]**，只是流量不經過它。
- Security group 允許 `CloudFront-VPCOrigins-Service-SG` 進來。它要等 VPC origin 建好才存在 **[文件]**。
- EC2 要主動呼叫 Gemini / Groq / Tavily，所以需要 NAT。原理見 [04-NAT-Gateway.md](../../certified-solutions-architect–associate/self-notes/VPC/04-NAT-Gateway.md)。

<br/>

> **月費怎麼算**（一個月以 730 小時計）：
> - NAT：0.045 × 730 = USD 32.85。單價是文件裡 Ohio region 的例子，其他 region 可能不同；流量每 GB 另收 0.045。
> - Public IPv4：0.005 × 730 = USD 3.65。

---
## 5. 網路和資料庫

VPC、subnet、NAT 的基本概念見 [01-VPC-Basics.md](../../certified-solutions-architect–associate/self-notes/VPC/01-VPC-Basics.md)。

**Security group 一層只信任上一層**：

```mermaid
flowchart LR
    I["網際網路"] -->|"443"| CF["CloudFront"]
    CF -->|"443，只允許 CloudFront"| EC2["EC2 security group"]
    EC2 -->|"5432，只允許 EC2 的 SG"| RDS["RDS security group"]
    I -.->|"擋掉"| EC2
    I -.->|"擋掉"| RDS
```

- 圖中 EC2 用 443 是方案 A；方案 B 的 port 看後端怎麼設。
- RDS 的來源填 **EC2 的 security group**，不要填 IP。換 EC2 時規則不用改。

**RDS**：
- DB subnet group 至少要跨兩個 AZ **[文件]**，就算只開一台 DB。所以 private subnet 要建兩個。
- 開自動備份，可以還原到某個時間點。

**登入 EC2 用 SSM Session Manager，不開 22**：
- EC2 的 agent 主動連出去，所以 inbound 不用開 port。
- 不用管 SSH key，權限由 IAM 控制。

---
## 6. EC2 上的資料和權限

### 6.1 EBS：container 可以丟，資料不能丟

- 每次部署都會換掉 container，所以 `chroma_data` 和 `storages` 要放在 EBS。
- **用獨立的 data volume，不要放 root volume**：root volume 預設會跟著 instance 一起刪除。
- EBS 綁定一個 AZ，新 EC2 要開在同一個 AZ 才能掛上。
- DLM 每日做 snapshot。概念見 [01-EBS.md](../../certified-solutions-architect–associate/self-notes/EC2/Instance-Storage/01-EBS.md)。

> [!warning] RDS 和 EBS 的備份時間點不同
> 只還原其中一邊，資料會對不上：例如 RDS 有文件紀錄，Chroma 卻沒有它的 chunks（推論）。還原後要檢查，必要時重新 ingest。

---
### 6.2 IAM role：機器上不放 access key

EC2 掛一個 role，自動拿到短期憑證。原理見 [03-IAM-Role-for-EC2.md](../../certified-solutions-architect–associate/self-notes/IAM/03-IAM-Role-for-EC2.md)。

| 要做的事 | 權限 |
|---|---|
| 讓 Session Manager 和 Run Command 連進來 | `AmazonSSMManagedInstanceCore` |
| 拉 image | `AmazonEC2ContainerRegistryReadOnly` |
| 讀 `.env.prod` 的內容 | `ssm:GetParametersByPath`，只限 `/asistai/prod/*` |
| 寫 log | `CloudWatchAgentServerPolicy` |

金鑰用 Parameter Store 的 `SecureString` 存。

---
## 7. SSE 和 30 秒 timeout

CloudFront 等 origin 的時間預設是 30 秒。它算的是**兩次收到資料之間的間隔** **[文件]**，不是整個回答的長度：

```mermaid
sequenceDiagram
    participant B as 瀏覽器
    participant C as CloudFront
    participant E as FastAPI
    B->>C: POST /api/v1/chats/chat
    C->>E: 轉發
    E-->>B: status：正在檢索
    Note over E: 工具跑 35 秒，沒送任何 byte
    C--xB: 第 30 秒切斷
```

- 回答串流 3 分鐘沒問題，因為 `token` 一直在送。
- 工具安靜 35 秒就會斷（35 秒是示意）。

**解法**：後端每 15 秒送一行 `: keepalive`。`:` 開頭在 SSE 是註解，前端 parser 要略過它。

> 調高 timeout 只是把上限往後移。Keepalive 不管工具跑多久都有效。
> 不要另外設 response completion timeout：它限制的是整個回應的時間 **[文件]**。

---
## 8. 部署：push 之後發生什麼

```mermaid
sequenceDiagram
    participant G as GitHub Actions
    participant A as AWS
    participant E as EC2
    G->>G: 跑 test，build image
    G->>A: 用 OIDC 換短期憑證
    G->>A: push asistai-api:3cd80ac 到 ECR
    G->>E: SSM Run Command
    E->>A: 讀 Parameter Store，產生 .env.prod
    E->>A: pull asistai-api:3cd80ac
    E->>E: 換 container，跑 alembic upgrade head
```

- **OIDC**：GitHub 不存 AWS key。Trust policy 要限定這個 repo 和 branch，否則別的 repo 也可能 assume 這個 role。
- **Tag 用 git SHA，不用 `latest`**：看 tag 就知道線上跑哪個 commit。
- **每次都重新產生 `.env.prod`**：換了金鑰，重新部署就生效。

**限制**：
- 只有一個 container，換的時候會中斷一下，進行中的聊天會斷。
- Rollback 是換回舊 SHA，但 **DB migration 不會跟著退回**。所以 migration 要讓舊版程式也能跑，例如先加欄位，下一版才刪舊欄位。

---
## 9. 建置順序和驗證

每一步先驗證再往下，出錯時只需要查剛加的那一層。

| 步驟 | 怎麼確認 |
|---|---|
| 1. MFA、Budget alarm | 收到 budget 的確認 email |
| 2. VPC、security group | — |
| 3. EC2 + IAM role | Session Manager 登得進去 |
| 4. RDS | 從 EC2 用 `psql` 連得到；從自己電腦連不到 |
| 5. ECR + container | 在 EC2 上 `curl` `/api/v1/healthcheck` 回 200 |
| 6. S3 + CloudFront | 重新整理 `/kb/123` 正常；不存在的 KB 回 404 JSON |
| 7. 網域 + ACM | `https://app.example.com` 沒有憑證警告 |
| 8. 整個流程 | 註冊 → 上傳 → INDEXED → 聊天逐字出現 |

- CloudFront 用的 ACM 憑證必須在 `us-east-1` **[文件]**，其他資源可以在別的 region。
- **上線前要先 rotate 進過 git 的金鑰**，見計劃的 Phase 0。

> **官方文件來源**：
> - [Origin 設定和 timeout](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistValuesOrigin.html)
> - [VPC origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.html)
> - [Custom error responses](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/GeneratingCustomErrorResponses.html)
> - [CloudFront prefix list](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/LocationsOfEdgeServers.html)
> - [Origin custom headers 和 `Authorization`](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/add-origin-custom-headers.html)
> - [Managed origin request policies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-origin-request-policies.html)
> - [憑證要求](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cnames-and-https-requirements.html)
> - [RDS in a VPC](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html)
> - [VPC pricing](https://aws.amazon.com/vpc/pricing/)
