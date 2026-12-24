---
title: 以專案為單位的環境
aliases: [project environment, 專案環境]
tags: [python, environment]
created: 2026-08-03
related: ["[[02-uv-and-pip]]"]
---

# 以專案為單位的環境

## 規則：每個專案都要裝

就算電腦已經全域安裝某個 package（例如 `python-dotenv`），每個新專案還是要自己列入。

---
## 為什麼？

把 code 分享給朋友，或部署到 server（例如 Heroku、AWS）時，那台電腦沒有這個 package。

---
## 解法

把 package 列在專案的 **requirements.txt** 或 **pyproject.toml**。

> 這等於告訴下一個人（或 server）：「要執行這份 code，需要這個工具。」

---
## 「只裝一次」的危險

- **版本衝突**：Project A 需要 python-dotenv 1.0，Project B 需要 2.0。只有一個全域版本時，其中一個專案遲早會壞掉。
- **部署混亂**：要把 code 搬到 server 時，沒有記錄專案真正需要哪些 library。
