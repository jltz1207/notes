# Compose Operation (Details)

## 1\. docker compose up \-d

![][image98]

---

## 2\. docker compose down \-v

![][image99]

---

## 3\. (Horizontal Scaling) `docker compose up --scale web=3` 

在現實的分散式系統中，當流量暴增時（例如有很多用戶同時在呼叫你的 AI 智能體 API），單一一個應用程式容器的 CPU 和記憶體會被榨乾。這時候，我們會進行「水平擴展」 —— 也就是複製多個一模一樣的應用程式容器來共同分擔流量。 

![][image100]

Docker Compose 看到指令後，會非常聰明地保持 my-postgres-db（資料庫）依然只有 $1$ 個，但是會瞬間幫你複製並啟動 $3$ 個**完全平行且一模一樣的 ai-agent 容器**（通常會命名為 ai-agent-1、ai-agent-2、ai-agent-3）。 這 3 個智能體小弟會同時連上那唯一的同一個資料庫，幫你把運算能力直接翻了 3 倍！ 

| Port撞車問題  ![][image101] |
| :---- |

[image98]: ../images/image98.png
[image99]: ../images/image99.png
[image100]: ../images/image100.png
[image101]: ../images/image101.png
