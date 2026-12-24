# CloudFront — Index

對應 slides <u>Section 13</u> [CloudFront & Global Accelerator](<../../slides/Phase4 - S3 與 Content Delivery/[Phase4] - [13 CloudFront & Global Accelerator].pdf>)。

檔名的數字是閱讀次序。只想看懂 AsistAI 的部署，看 01–05 就夠。

- [01-CloudFront-Basics.md](01-CloudFront-Basics.md) — CloudFront 是什麼、Distribution / Origin / Behavior、和 AWS 的關係
- [02-Behaviors.md](02-Behaviors.md) — Path pattern 怎麼比對、每個 behavior 可以設定什麼、為什麼 `/api/*` 不 cache
- [03-Caching.md](03-Caching.md) — Edge location、cache 在哪幾層、用真實網址看 `X-Cache`、什麼會被 cache、TTL、invalidation 的路徑寫法、和 S3 Cross-Region Replication 的比較
- [04-Origins.md](04-Origins.md) — Origin 是什麼、S3 / custom / VPC origin 的分別、OAC 怎麼運作、經 CloudFront 上傳到 S3、應用程式不在 AWS 的情況、origin group
- [05-Security.md](05-Security.md) — Shield、WAF、Geo Restriction、怎麼不讓人繞過 CloudFront 直接連 EC2 / ALB
- [06-Signed-URLs.md](06-Signed-URLs.md) — 限制哪些使用者可以看、signed URL vs signed cookies、和 S3 pre-signed URL 的分別（slides <u>Section 13</u> 沒有）
- [07-Global-Accelerator.md](07-Global-Accelerator.md) — Unicast vs Anycast IP、固定 IP、跨 region failover、和 CloudFront 的比較
