# Data Persistence

- Containers are transient by nature  
- When a container is deleted (docker rm) or crashes, every single new file, database record, and log generated during its lifetime vanishes instantly.

## Data Persistence Strategy

## Strategies

- Volumes  
- Bind Mounts

---

## Volumes

![][image58]

![][image59]

### 利用 CLI 管理 Volumes

![][image60]

---

Bind Mounts

![][image61]

![][image62]

---

## 儲存什麽?

| 應儲存Code嗎？ Code（原始碼）： 應該直接被打包進 Image Layer（映像檔層） 的唯讀 Stack 裡，或者在開發時用 Bind Mount 對接。 Volume（卷）： 裡面只應該儲存 「程式執行期間所產生的動態數據（Data）」。  ![][image63] |
| :---- |

![][image64]

[image58]: ../images/image58.png
[image59]: ../images/image59.png
[image60]: ../images/image60.png
[image61]: ../images/image61.png
[image62]: ../images/image62.png
[image63]: ../images/image63.png
[image64]: ../images/image64.png
