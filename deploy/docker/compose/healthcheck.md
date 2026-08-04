# healthcheck

## healthcheck

- 解決「一個容器看起來還活著（Running），跟它實際上能不能正常工作（Ready），完全是兩回事。」 

| Without Healthcheck, Docker 評估一個容器只有兩種狀態  🟢 Running（運行中）： 只要容器內的 1 號進程（PID 1，例如 `python main.py`）還在記憶體裡，Docker 就判定它是活的。 🔴 Exited（已退出）： 進程當掉或結束了。 With Healthcheck, 引入第三種維度 ![][image88] `(starting)` 剛啟動： 容器剛開機，Docker 正在給它緩衝時間，此時不判定它是好是壞。 `(healthy)` 健康： 內部檢查指令成功回傳，代表服務正面臨完美的運作狀態。 `(unhealthy)` 不健康： 連續失敗次數達到上限（Retries）。這時候，外部的負載均衡器（Load Balancer）或守護程式就會知道，絕對不能把流量送給這個廢物容器。  |
| :---- |

### 底層邏輯 (Dockerfile)

![][image89]

![][image90]

### Deep Explanation to each param

![][image91]

---

### healthcheck之後 (unhealthy)

![][image92]

---

### 實戰1) Web Server

**server \- api**  
**![][image93]**

**server yml \- parameter**  
**![][image94]**

**frontend yml \- parameter (example)**  
**![][image95]**  
---

### 🔄 自我修復（Self-Healing）的完全體：

1. **配合 `restart: always`**：在單機環境下，一旦該容器連續 3 次健檢失敗，狀態會從 `healthy` 轉為 `unhealthy`。Docker 引擎會直接觸發重啟策略，**強行把這個卡死的容器掐死並重新開機**。  
2. **配合 Kubernetes / Swarm**：在現代雲端集群中，當負載均衡器（Load Balancer）發現某個容器標記為 `unhealthy`，它會**立刻停止將用戶流量導向該容器**，並在隔壁乾淨的伺服器上直接噴出一台全新健康的容器來無縫接軌！

**(A) 單機環境** 

**![][image96]**

**Weakness**

- **在 Docker 強行掐死容器到重新開機成功的那 3 到 5 秒鐘的「真空期」，如果有使用者剛好送出登入請求，他們的瀏覽器會直接看到 `502 Bad Gateway` 或連線失敗。這種修復方式會造成短暫的服務中斷。** 


**(B) 雲端集群的完全體（Kubernetes / Swarm \+ Load Balancer)**

**![][image97]**

[image88]: ../images/image88.png
[image89]: ../images/image89.png
[image90]: ../images/image90.png
[image91]: ../images/image91.png
[image92]: ../images/image92.png
[image93]: ../images/image93.png
[image94]: ../images/image94.png
[image95]: ../images/image95.png
[image96]: ../images/image96.png
[image97]: ../images/image97.png
