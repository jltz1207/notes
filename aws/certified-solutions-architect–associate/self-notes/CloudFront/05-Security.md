---
title: CloudFront 的安全防護
aliases: [CloudFront security, Shield, WAF, Geo Restriction, managed prefix list]
tags: [aws, cloudfront, security, waf, shield]
created: 2026-12-23
related: [04-Origins.md, 06-Signed-URLs.md, 07-Global-Accelerator.md, ../EC2/Basics/Security-Groups.md]
---

# CloudFront 的安全防護

> [!note] 查證日期：2026-12-23
> 標 **[文件]** 的說法對照過 AWS 官方文件，來源在文末。沒有在 AWS 上實測，例子來自 [AsistAI 部署計劃](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md)。

---

## TL;DR

- **Shield Standard**：擋常見的 DDoS，自動開啟、免費。
- **WAF**：看 HTTP request 的內容來擋，要自己開啟，另外收費。
- **Geo Restriction**：按國家擋，整個 distribution 一起生效。
- 這些都在 CloudFront 上。有人**直接連 EC2** 就全部繞過，所以 security group 也要限制。

---

## 1. 不同的壞 request，由誰擋？

```mermaid
flowchart LR
    A["SYN flood（大量假連線）"] -->|"擋"| SH["Shield"]
    B["POST /api/v1/chats/chat<br>內容有 SQL injection"] -->|"擋：403"| W["WAF"]
    C["來自封鎖國家的 GET /"] -->|"擋：403"| G["Geo Restriction"]
    D["直接連 EC2 的 public IP"] -->|"擋"| SG["EC2 的 security group"]
```

- 四種壞 request 由四個不同的元件擋，少設定一個就多一個缺口。
- 前三個都在 CloudFront 上；直接連 EC2 會繞過它們，只能靠 security group。

| | 看什麼 | 要自己設定嗎 |
|---|---|---|
| **Shield Standard** | 網路層和傳輸層（layer 3、4）的流量 | 不用 |
| **WAF** | HTTP request：IP、query string 等（layer 7） | 要 |
| **Geo Restriction** | 使用者在哪個國家 | 要 |
| **Security group** | 連線從哪個 IP 來 | 要 |

> **DDoS**（Distributed Denial of Service）：用很多台機器同時送流量，令網站癱瘓。

---

## 2. Shield：擋 DDoS

| | Shield Standard | Shield Advanced |
|---|---|---|
| 費用 | 免費，所有 AWS 客戶都有 **[文件]** | 每月 USD 3,000，另加流量費，要簽 1 年 **[文件]** |
| 擋什麼 | 常見的 layer 3、4 攻擊 **[文件]** | 更進階的攻擊，包括 layer 7 **[文件]** |
| 適合 | 一般網站 | 停一下就損失很大的服務 |

- Standard 保護所有 AWS 客戶，但用 CloudFront、Route 53 或 Global Accelerator 時，防護更全面 **[文件]**。
- AsistAI 用 Standard 就夠。

---

## 3. WAF：看 request 的內容

**WAF（Web Application Firewall）** 用一組規則檢查每個 HTTP request。這組規則叫 **web ACL**。

- **可以擋**：指定的 IP、常見漏洞攻擊（OWASP Top 10，例如 SQL injection）、同一個 IP 送太多 request（rate limiting）。
- 擋下的 request 預設回 403 **[文件]**。
- 在 CloudFront console 可以一鍵開啟，AWS 會建立一套建議的規則 **[文件]**。

**容易踩的坑**：
- 給 CloudFront 用的 web ACL，要在 **us-east-1** 建立 **[文件]**。
- WAF 可以掛在 CloudFront、ALB、API Gateway 等，但**不能直接掛在 EC2 或 NLB**：文件的支援清單裡沒有這兩個 **[文件]**。

> 對 AsistAI：EC2 前面沒有 ALB，要用 WAF 就掛在 CloudFront。

---

## 4. Geo Restriction：按國家擋

例子：影片只有香港的版權，所以 allowlist 只放香港。

| | 意思 |
|---|---|
| **Allowlist** | 只准名單上的國家 |
| **Denylist**（slides 叫 blocklist） | 不准名單上的國家 |

- 被擋的使用者收到 **403** **[文件]**。
- 國家由第三方 IP 資料庫判斷，準確度約 99.8% **[文件]**。
- **判斷不到國家時會放行** **[文件]**，所以不能當成嚴格的保安。
- **整個 distribution 一起生效** **[文件]**，不能只限制 `/videos/*`。要分開就建立另一個 distribution。

---

## 5. 不讓人繞過 CloudFront

EC2 有 public IP 時，任何人都可以直接連它，前面的 WAF 和 Geo Restriction 就沒有用。

```mermaid
flowchart LR
    U["使用者"] --> CF["CloudFront + WAF"]
    CF -->|"來自 prefix list：准許 443"| E["EC2：public subnet"]
    X["攻擊者"] -.->|"直接連 public IP：擋掉"| E
    Y["別人的 CloudFront distribution"] -->|"也在 prefix list：進得來"| E
```

**用 managed prefix list**：
- Prefix list 是一份 IP 清單。`com.amazonaws.global.cloudfront.origin-facing` 是 CloudFront 用來連 origin 的 IP，由 AWS 自動更新 **[文件]**。
- 在 EC2 的 security group 只准這個 list 進 443，其他 inbound rule 刪掉。
- Slides 的做法是自己抄 IP 清單，用 prefix list 就不用自己更新。

> [!warning] 只有 prefix list 還不夠
> 清單包括**所有人**的 CloudFront，別人可以建一個 distribution 指向你的 EC2。所以要再加 **secret header**：CloudFront 送出時加上，後端沒看到就回 403。

<br/>

> **為什麼加了 prefix list 就不能再加很多規則**：它佔 55 條，而一個 security group 預設上限是 60 條，只剩 5 條 **[文件]**。可以申請提高上限。

---

### 5.1 Origin 是 ALB 時

| | 誰要有 public IP | Security group |
|---|---|---|
| EC2 直接當 origin | EC2 | EC2：只准 CloudFront |
| 公開的 ALB 當 origin | 只有 ALB，EC2 可以 private | ALB：只准 CloudFront<br>EC2：只准 ALB 的 security group |
| 用 VPC origin | 都不用 | 見 [04-Origins.md](04-Origins.md) <u>Section 1</u> |

- ALB 可以自己檢查 secret header，不用改後端程式 **[文件]**。

> AsistAI 的兩個方案比較，見 [aws-deployment-explained.md](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md) <u>Section 4</u>。

<br/>

> **官方文件來源**：
> - [Shield Standard](https://docs.aws.amazon.com/waf/latest/developerguide/ddos-standard-summary.html)、[Shield 概覽](https://docs.aws.amazon.com/waf/latest/developerguide/ddos-overview.html)、[Shield 費用](https://aws.amazon.com/shield/pricing/)
> - [WAF 是什麼](https://docs.aws.amazon.com/waf/latest/developerguide/what-is-aws-waf.html)、[支援的資源](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html)、[CloudFront 用 WAF](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/distribution-web-awswaf.html)
> - [Geo Restriction](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/georestrictions.html)
> - [CloudFront 的 IP 和 prefix list](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/LocationsOfEdgeServers.html)、[prefix list weight](https://docs.aws.amazon.com/vpc/latest/userguide/working-with-aws-managed-prefix-lists.html)
> - [限制存取 ALB](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/restrict-access-to-load-balancer.html)
