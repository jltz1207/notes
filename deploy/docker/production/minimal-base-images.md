# Minimal production base images

## 縮小 Docker Image 作業系統底座

![][image108]

## Minimize attack surfaces

- 最小化攻擊表面積 

假設標準版 Linux 裡內建了 1000 個系統工具，其中 5 個有安全漏洞（CVE 漏洞）。駭客就能透過這 5 個漏洞打穿你的容器。 如果你改用 slim 或 Alpine，裡面只剩下 50 個最基礎的工具，漏洞數量直接歸零或只剩 1 個。**沒有那些工具，駭客連落腳發動攻擊的機率都找不到**。這就是企業雲端部署最看重的「防禦力」。 

[image108]: ../images/image108.png
