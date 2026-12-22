# CloudFront — Index

對應 slides §13 [CloudFront & Global Accelerator](<../../slides/Phase4 - S3 與 Content Delivery/[Phase4] - [13 CloudFront & Global Accelerator].pdf>)。

- [CloudFront-Basics.md](CloudFront-Basics.md) — CloudFront 是什麼、Distribution / Origin / Behavior、和 AWS 的關係
- [Behaviors.md](Behaviors.md) — Path pattern 怎麼比對、每個 behavior 可以設定什麼、為什麼 `/api/*` 不 cache
- [Caching.md](Caching.md) — Edge location、cache 在哪幾層、用真實網址看 `X-Cache`、什麼會被 cache、TTL、invalidation
- [Origins.md](Origins.md) — Origin 是什麼、S3 / custom / VPC origin 的分別、OAC、應用程式不在 AWS 的情況、origin group

待補：Global Accelerator、signed URL / signed cookies、Geo Restriction
