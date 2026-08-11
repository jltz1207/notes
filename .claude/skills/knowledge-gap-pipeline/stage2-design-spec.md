# Stage 2 — 設計方案(Design Spec)

跨 stage 的硬性約束(note ownership boundary、placeholder 慣例、語言 register)定義在 `SKILL.md`,這裡不重複。

## 目的
為使用者的 `{{DOMAIN}}` 知識庫設計筆記結構,產出 Stage 3 生成筆記時要遵守的 source of truth。

## 輸入
只讀取 `{{VAULT_PATH}}/gap-analysis.md` 裡的 **P0/P1 優先級清單與 dependency 順序**。
**不可讀取或使用 Stage 1 步驟 A 的檔案盤點表**——那是 Stage 1 的內部產物,與本階段設計無關,混進來會讓設計方案受既有筆記結構牽制,而不是從目標領域的需要出發。

請產出設計規格,分兩部分。Part A 只定義一次,統管全部筆記。

## Part A — 全域慣例

1. **筆記分類法**:定義 3–5 種 note type。依 `{{DOMAIN}}` 的實際需要設計,不要套用通用模板。每種說明:用途、何時使用、必備 sections。
2. **檔案命名規則**:一條一致的規則,附 5 個實例。
3. **Frontmatter schema**:確切欄位、型別、允許值。最少包含:`type`、`status`、`prerequisites`、`related`、`last_reviewed`。
4. **連結規則**:何時該 link、何時該寫入內文;如何表達 prerequisite 關係,使整個 graph 保持可導航。
5. **原子性判準**:一個具體可執行的測試——何時該把一個概念拆成多篇。

每個選擇用一句話說明理由。凡是存在合理替代方案的決定,明確標出並說明 trade-off。

## Part B — 逐概念規劃

針對 P0 與 P1 清單中每個概念:
- 應拆成幾篇筆記,以及原因
- 每篇的:檔名、note type、一句話 scope、section 大綱、前置筆記、預估長度
- 明確列出該篇的**範圍外**內容(防止重疊)

## 關鍵約束
每個筆記模板都必須包含以下 sections,**留空**,由使用者自己填寫:
`{{REFLECTION_SECTIONS}}`

Claude 負責寫結構、定義與 references。判斷與推理由使用者來寫。不可為了「完整性」而刪除或代填這些 sections。

## 輸出邊界(硬性約束)
- 一份 markdown 規格,**在對話中呈現,不要建立任何檔案**。
- 這是一個 checkpoint:規格交給使用者確認、由使用者自行決定是否存檔(例如存成 `{{VAULT_PATH}}/note-design-spec.md`),確認之後才進入 Stage 3。不可自行把規格寫入檔案。

## 完成後
呈現規格後,等使用者確認方向沒問題、並指定 Stage 3 第一批要生成的檔名,再去讀 `stage3-generate-notes.md`。
