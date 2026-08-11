---
name: knowledge-gap-pipeline
description: Runs a three-stage, human-in-the-loop pipeline (gap analysis → design spec → batched note generation) that finds and systematically fills knowledge gaps in a personal notes vault for a given domain. Use when the user asks for a knowledge gap analysis, gap analysis (缺口分析), a dependency-ordered learning path (學習路徑) for a topic, a note-taking design spec (frontmatter schema, note types, naming rules), or wants notes generated/filled in batches for a notes vault (Obsidian or Markdown vault) — e.g. "find the gaps in my notes on X", "design a note structure for Y", "generate the next batch of notes", "fill notes vault".
---

# Knowledge Gap Pipeline

三階段的個人筆記庫「知識缺口分析 → 補筆記」流程。針對某個 {{DOMAIN}},找出使用者筆記庫裡缺失或不夠深的概念,設計筆記結構,再分批生成筆記內容。

這是 **human-in-the-loop** 流程,不是一鏈到底的自動化:每個階段結束都有一個 checkpoint,必須等使用者確認或提供下一階段的輸入,才能繼續。不可自行連續跑完三階段。

## Pipeline 總覽

| Stage | 檔案 | 輸入 | 輸出 | 寫入檔案? |
|---|---|---|---|---|
| 1. 缺口分析 | `stage1-gap-analysis.md` | CONFIG + {{VAULT_PATH}} 現有筆記 | `{{VAULT_PATH}}/gap-analysis.md`(P0/P1/P2 + 學習路徑) | 是,僅此一檔 |
| 2. 設計方案 | `stage2-design-spec.md` | gap-analysis.md 的 P0/P1 清單 | note types、命名規則、frontmatter schema、逐概念拆解 | 否,只在對話中呈現 |
| 3. 分批生成 | `stage3-generate-notes.md` | Stage 2 的 design spec + 使用者指定的一批檔名 | 該批筆記檔案 | 是,僅指定批次內的檔案 |

三階段依序執行,前一階段的輸出是下一階段的輸入。**跑到第幾階段,才讀對應的 `stageN-*.md` 檔**——不要一次把三個 stage 檔都載入,這是刻意的 progressive disclosure,避免不相關階段的規則互相干擾。

## Router:該從哪個 stage 開始?

開始前,檢查 `{{VAULT_PATH}}` 底下是否已有進度:

- 已存在 `{{VAULT_PATH}}/gap-analysis.md`,且看起來完整(有 P0/P1/P2 分類與學習路徑)→ 可能該從 Stage 2 開始。
- 已有 Stage 2 產出的 design spec(使用者存成檔案,例如 `{{VAULT_PATH}}/note-design-spec.md`,或直接貼在對話裡)→ 可能該從 Stage 3 開始。
- 兩者都沒有 → 從 Stage 1 開始。

**不要自行假設接續點。** 偵測到既有進度時,先跟使用者確認要從哪個 stage 續跑、還是要重新來過(例如 gap-analysis.md 是很久以前跑的,使用者可能想重新盤點)。

## Config 處理

流程開始前必須先取得填好的 CONFIG,它驅動三個 stage 的所有 `{{VARIABLE}}`。

1. 使用者可能在對話中直接貼上填好的 CONFIG,或指向一份既有的 `config.yaml`。
2. 都沒有的話,要求使用者填寫。指向兩個參考:
   - `config-template.yaml`——空白模板,逐欄位有說明。
   - `config-example/`——兩份填好的真實範例(`learn-claude.yaml`、`learn-rag-routes.yaml`),示範「填得夠具體」長什麼樣。
3. **`DEPTH_SOLID_CRITERIA` 與 `EVIDENCE_TYPE` 這兩欄對輸出品質影響最大**,是唯二用來擋掉空泛內容的判準(分別用在 Stage 1 判定 SOLID、Stage 3 判定內容是否夠具體)。如果使用者填得籠統(例如「有深度」「講清楚」這種循環定義),追問到位再往下走,不要將就。

拿到 CONFIG 後,{{DOMAIN}}、{{GOAL}}、{{ACTIVE_DELIVERABLE}}、{{CURRENT_CONTEXT}}、{{VAULT_PATH}}、{{NOTE_FORMAT}}、{{BATCH_SIZE}}、{{DEPTH_SOLID_CRITERIA}}、{{EVIDENCE_TYPE}}、{{REFLECTION_SECTIONS}} 這些變數在三個 stage 檔裡都會用到。

## 退役的 Stage(不在現行流程內)

原本 Stage 3 之後還有一個「自我檢測」(closed-book Q&A quiz)階段,已經退役,不是本 skill 的一部分。参考檔案留在來源資料夾 `prompt-library/review-finish-notes/deleted/4_自我檢測.md`(相對於這個 vault 的根目錄),**除非使用者明確要求 reinstate,否則不要主動執行它**。

## 跨全流程的硬性約束

以下規則三個 stage 都必須遵守,在此統一講一次,個別 stage 檔不重複:

### Note ownership boundary
Claude 只寫 structure、definitions、references。以下這類內容永遠是使用者自己的,**絕不代填**,即使被要求「補完整」也不填:
- 為什麼某個做法/論點勝出
- 實際踩過的坑、觀察到的反例
- 未解問題

這些對應 CONFIG 裡的 `{{REFLECTION_SECTIONS}}`。Stage 2 的每個筆記模板都要包含這些 sections 並留空;Stage 3 生成筆記時,這些 sections 只能放一行 `> TODO:` 提示,不可填入任何實質內容。

### Placeholder 慣例
- `{{UPPER_SNAKE_CASE}}`——由 CONFIG 代入的值。
- `[bracketed]`——每次執行由使用者當場提供的 freeform 文字(例如批次要生成的檔名清單)。

兩者意義不同,不可混用或抹平成同一種寫法。

### 語言 register
行文用繁體中文。技術詞——frontmatter、VAULT_PATH、STUB/SHALLOW/SOLID、note type 等——保留英文,不要翻譯。

## 三個 stage 檔

- [stage1-gap-analysis.md](stage1-gap-analysis.md)
- [stage2-design-spec.md](stage2-design-spec.md)
- [stage3-generate-notes.md](stage3-generate-notes.md)

## 參考檔案

- [config-template.yaml](config-template.yaml)——CONFIG 空白模板。
- [config-example/learn-claude.yaml](config-example/learn-claude.yaml)、[config-example/learn-rag-routes.yaml](config-example/learn-rag-routes.yaml)——填好的真實範例。
