# Bind Mounts

## Bind Mounts (即時同步) 

- never use Bind Mounts in a production environment   
- ONLY USE  in development

![][image142]

![][image143]

| `- /app/.venv/`  在容器內部插上一塊『請勿改動』的終極保護牌 專案賴以維生的套件庫（`.venv`）依然保持純潔的 Linux 版本，兩邊互不干涉  ![][image144] |
| :---- |

---

## Named Volume

- 平時的  
- 交給 Docker 引擎去硬碟底層挖一個祕密基地，名字叫做 loginapi-appdata，並把它對齊到容器的 /app 

![][image145]

[image142]: ../images/image142.png
[image143]: ../images/image143.png
[image144]: ../images/image144.png
[image145]: ../images/image145.png
