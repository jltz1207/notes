# CloudFront — Index

對應 slides §13 [CloudFront & Global Accelerator](<../../slides/Phase4 - S3 與 Content Delivery/[Phase4] - [13 CloudFront & Global Accelerator].pdf>)。

- [CloudFront-Basics.md](CloudFront-Basics.md) — CloudFront 是什麼、Distribution / Origin / Behavior、和 AWS 的關係
- [Behaviors.md](Behaviors.md) — Path pattern 怎麼比對、每個 behavior 可以設定什麼、為什麼 `/api/*` 不 cache
- [Caching.md](Caching.md) — Edge location、cache 在哪幾層、用真實網址看 `X-Cache`、什麼會被 cache、TTL、invalidation
- [Origins.md](Origins.md) — Origin 是什麼、S3 / custom / VPC origin 的分別、OAC 怎麼運作、應用程式不在 AWS 的情況、origin group

---

## 待補

對照 slides §13（共 15 頁，2026-12-22）後還沒寫的內容：

| Slides | 缺口 | 打算寫在 |
|---|---|---|
| p11–15 | Unicast vs Anycast IP、Global Accelerator、和 CloudFront 的比較 | 新檔 `Global-Accelerator.md` |
| p2 | DDoS 防護、Shield、WAF | 新檔 `Security.md` |
| p8 | 公開的 EC2 / ALB：security group 只准 edge location 的 IP（EC2 的做法目前只寫在[部署計劃](../../../plan/asistapp-aws-deployment/aws-deployment-explained.md) <u>Section 4</u>） | 新檔 `Security.md` |
| p9 | Geo Restriction | 新檔 `Security.md` |
| p3 | 經 CloudFront 上傳檔案到 S3 | [Origins.md](Origins.md) |
| p6 | CloudFront vs S3 Cross-Region Replication | [Caching.md](Caching.md) |
| p10 | Invalidation 的萬用字元：`/*`、`/images/*` | [Caching.md](Caching.md) |

不在 slides §13，但也想補：signed URL / signed cookies
