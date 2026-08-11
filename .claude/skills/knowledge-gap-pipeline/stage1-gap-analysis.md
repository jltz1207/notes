# Stage 1 — 缺口分析(Gap Analysis)

跨 stage 的硬性約束(note ownership boundary、placeholder 慣例、語言 register)定義在 `SKILL.md`,這裡不重複。

## 目的
審視使用者在 `{{VAULT_PATH}}` 的個人筆記庫,找出 `{{DOMAIN}}` 這個領域裡缺失或不夠深的概念。

## 步驟 A — 盤點現況
遞迴掃描 `{{VAULT_PATH}}`。每個檔案記錄:
- 檔案路徑、標題、大約字數
- 實際涵蓋的概念(要讀內文,不可只憑檔名推斷)
- 深度等級:
  - STUB —— 只有定義,或少於 100 字
  - SHALLOW —— 只講 what,無 why 或 how
  - SOLID —— 符合此判準:`{{DEPTH_SOLID_CRITERIA}}`
- 指向不存在筆記的 outbound links

以表格輸出。不可略過任何檔案。

## 步驟 B — 建立參照座標
**完全獨立於使用者的既有筆記**,列出一個達到 `{{GOAL}}` 水平的人必須掌握的 canonical 概念圖譜。

先決定拆解軸。常見的軸有:
- 流程軸(依處理階段,如 pipeline、製程、訴訟程序)
- 抽象層軸(由底層到應用層)
- 子領域軸(依學科內部分支)
- 利害關係人軸(依參與方,如產業分析)
- 生命週期軸(依時間演進)
- 論點—證據軸(依主張與其支持證據,適合有爭議的領域)

**先提出 2 個候選軸,說明各自會突顯什麼、遮蔽什麼,然後推薦一個並說明理由,等使用者確認後再繼續。**
這是一個 checkpoint——使用者回覆確認之前,不可展開完整圖譜。

確認後,依該軸展開完整概念圖譜。要求具體:寫「cross-encoder reranking」,不可寫「reranking 基礎」;寫「HBM 供給對 DRAM 定價的傳導路徑」,不可寫「記憶體產業基本面」。

## 步驟 C — 比對
將 B 與 A 比對,把每個參照概念歸類為:
- COVERED_SOLID
- COVERED_SHALLOW —— 有筆記但不夠深,明確指出缺了什麼
- MENTIONED_ONLY —— 散落在其他筆記內,沒有獨立的家
- MISSING

## 步驟 D — 排優先次序
每個缺口(所有非 COVERED_SOLID 的項目)標註:
- 優先級:
  - P0 = 現正阻塞 `{{ACTIVE_DELIVERABLE}}`
  - P1 = 三個月內需要
  - P2 = 值得知道
- 前置條件:必須先理解哪些其他概念
- 理由:一句話,必須扣連 `{{ACTIVE_DELIVERABLE}}` 或 `{{CURRENT_CONTEXT}}`

最後產出一條涵蓋所有 P0 與 P1、按 dependency 排序的學習路徑。

## 輸出邊界(硬性約束)
- 只能寫入 `{{VAULT_PATH}}/gap-analysis.md`。
- 不可建立或修改任何其他檔案。
- 本階段**不可**撰寫任何筆記內容——只做分析。

## 完成後
寫入 `gap-analysis.md` 後,提醒使用者:下一步是 Stage 2(design spec),需要的輸入只是本檔案裡的 P0/P1 清單與 dependency 順序,**不是**步驟 A 的檔案盤點表。等使用者確認要往下走,再去讀 `stage2-design-spec.md`。
