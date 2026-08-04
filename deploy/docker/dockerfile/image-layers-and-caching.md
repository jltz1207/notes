# Image Layer Mechanics & Optimization

## Image Layer

- Image 裡面是一層又一層的Layer

![][image44]

---

## Stack Structure

- 由下往上堆疊   
- 每一層 Layer 只紀錄「與下一層的差異 (Diff)」  
- 它是絕對的「唯讀（Immutable Stack）」, Read only  
* build 起后， 不能改  
- 

![][image45]  
---

## Docker Cache 

| \- Second build  \-\> 已經成功打包過一次 Image 後，你在本機修改了幾行程式碼，再次執行 docker build 的這個動作    ![][image46] |
| :---- |

![][image47]  
---

## Dockerfile 結構優化 ( X Cache Break)

- Cache Break (雪崩效應)

只要中間任何一層快取失效（指紋變了），它**之後所有的後續步驟，快取通通連帶當場作廢**

![][image48]

| 壞結構 ![][image49] 根據雪崩效應，第 2 步的 RUN pip install 快取直接連帶陣亡。Docker 每次都要逼你重新連上網、重新下載幾百 MB 的套件。  好結構 ![][image50] 第 1 步：requirements.txt 沒變 ➔ Using cache\! (0.0 秒) 第 2 步：上一層過關，且指令沒變 ➔ Using cache\! (0.0 秒，直接跳過漫長的安裝) 第 3 步：main.py 變了 ➔ 快取在這裡才失效，現場重新複製檔案 (0.1 秒) |
| :---- |

---

## docker history

- print entire stack (Image Layer)

| The Image Layer will change if a “Cache Miss” |
| :---- |

![][image51]

---

[image44]: ../images/image44.png
[image45]: ../images/image45.png
[image46]: ../images/image46.png
[image47]: ../images/image47.png
[image48]: ../images/image48.png
[image49]: ../images/image49.png
[image50]: ../images/image50.png
[image51]: ../images/image51.png
