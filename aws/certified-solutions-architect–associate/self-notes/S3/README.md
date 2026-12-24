# S3 — Index

對應 slides [<u>Section 10</u> Amazon S3](<../../slides/Phase4 - S3 與 Content Delivery/[Phase4] - [10 Amazon S3].pdf>)、[<u>Section 11</u> S3 – Advanced](<../../slides/Phase4 - S3 與 Content Delivery/[Phase4] - [11 S3 – Advanced].pdf>)、[<u>Section 12</u> S3 – Security](<../../slides/Phase4 - S3 與 Content Delivery/[Phase4] - [12 S3 – Security].pdf>)。

檔名的數字是閱讀次序。只想看懂 AsistAI 的部署，看 01–03 就夠。

**部署會用到**

- [01-S3-Basics.md](01-S3-Basics.md) — Bucket / object / key、為什麼沒有資料夾、大小限制、durability、S3 vs EBS vs EFS、不同用途分開 bucket
- [02-Access-Control.md](02-Access-Control.md) — IAM policy vs bucket policy、怎樣分開不同的 IAM user、同帳號與跨帳號、Block Public Access、為什麼檔案不存在也回 403
- [03-Static-Website.md](03-Static-Website.md) — Static website hosting 是什麼、和 CloudFront + OAC 的比較、上傳 React build、403 排查、CORS

**保護資料和省錢**

- [04-Versioning-and-Replication.md](04-Versioning-and-Replication.md) — Delete marker、救回誤刪的檔案、MFA Delete、CRR / SRR、哪些不會複製
- [05-Storage-Classes.md](05-Storage-Classes.md) — 各 storage class 的比較和選擇、Glacier 取回時間、Intelligent-Tiering、lifecycle rules
- [06-Encryption.md](06-Encryption.md) — SSE-S3 / SSE-KMS / DSSE-KMS / SSE-C / client-side、KMS 上限、強制 HTTPS

**考試和進階**

- [07-Sharing-and-Protection.md](07-Sharing-and-Protection.md) — Pre-signed URL、Object Lock、Access Points、access logs
- [08-Events-and-Performance.md](08-Events-and-Performance.md) — Event notifications、multipart upload、Transfer Acceleration、每秒 request 上限、Batch Operations、Storage Lens、Requester Pays

待補（另開筆記）：slides <u>Section 14</u> Storage Extras（Snowball、FSx、Storage Gateway）
