# Routing 決策層筆記建置進度

> 依據 `note-design-spec.md`(共規劃 16 篇)對應 `gap-analysis.md` 的 P0/P1 清單。此檔案持續更新,不算 note-type 系統內的一篇筆記,純追蹤用。

**狀態:16/16 篇筆記骨架已全數建立(2026-08-07)。** 規劃階段結束,進入資料填補階段——見下方「需要你親自填的資料」與「反思 sections」。

**2026-08-07 補充**:對每個資料夾內(≥2 個檔案)的檔名加上兩位數字前綴,標示閱讀/依賴順序(例如 `00-`、`01-`…)。單檔資料夾(`02-implementation`、`04-engineering`、`07-anti-patterns`)與各資料夾的 `README.md` 不加前綴。全庫的 Obsidian wikilink、相對路徑連結、錨點片段(`#anchor`)已同步更新,本檔案下方的路徑也已反映新檔名。

---
## 已完成

### Batch 1(2026-08-07)— 3.6、4.3+4.5
- [x] `09-decision-layer/00-baseline-router-audit-protocol.spec.md` — status: draft,協定與程式碼完整
- [x] `05-evaluation/01-eval-set-sample-size.model.md` — status: draft,公式與計算範例完整
- [x] `05-evaluation/02-eval-set-construction.spec.md` — status: draft,協定完整
- [x] `09-decision-layer/01-baseline-router-findings.log.md` — status: needs-data,骨架完成,**數據結果與誤判案例待你實際跑協定後填入**

---
### Batch 2(2026-08-07)— 3.1、3.4、2.3
- [x] `09-decision-layer/02-misclassification-cost-matrix.model.md` — status: draft,公式完整,權重為示範值未經業務校準
- [x] `09-decision-layer/03-route-vs-no-route-expected-cost.model.md` — status: draft,公式完整,範例數字為示範值
- [x] `09-decision-layer/04-route-vs-no-route-decision.log.md` — status: needs-data,**依賴上面兩個 log 填完真實資料才能計算**
- [x] `05-evaluation/03-cascade-router-eval.log.md` — status: needs-data,**數據結果與誤判案例待實際跑 cascade router 後填入**

---
### Batch 3(2026-08-07)— 3.3、4.1+4.2+4.6、2.6/6.1
- [x] `05-evaluation/04-embedding-router-threshold-curve.log.md` — status: needs-data,**依賴 `cascade-router-eval.log` 先有真實資料才能掃 threshold,目前是骨架**
- [x] `05-evaluation/05-router-eval-ci-pipeline.spec.md` — status: draft,pipeline 程式碼與 CI yaml 示意完整
- [x] `09-decision-layer/05-model-routing-integration.adr.md` — status: draft,**「決定」欄位刻意留成 [VERIFY],需要你依真實數據拍板,不是 Claude 代填**

---
### Batch 4(2026-08-07)— 5.3、5.4、3.5、3.2
- [x] `06-production/01-tenant-isolation-test-protocol.spec.md` — status: draft,pytest 協定與斷言邏輯完整
- [x] `06-production/02-router-fallback-chain.spec.md` — status: draft,降級鏈程式碼完整,timeout 數值為估計值待真實流量校準
- [x] `09-decision-layer/06-router-tier-cost-tradeoff.model.md` — status: draft,公式完整,範例數字為示範值
- [x] `09-decision-layer/07-refusal-cost-asymmetry-rule.model.md` — status: draft,公式完整,信心分數與真實機率的落差已標記 VERIFY

---
### Batch 5(2026-08-07)— 1.6(最後一批)
- [x] `09-decision-layer/08-no-retrieval-branch-integration.adr.md` — status: draft,**「決定」欄位刻意留成 [VERIFY],依賴 `route-vs-no-route-decision.log` 的真實數據**

---
## 待完成

規劃內的 16 篇筆記骨架已全數建立。剩下的不是「新筆記」,而是把骨架填成真的內容:

1. 補真實數據(見下一節)
2. 每篇填反思 sections,把 `status` 從 `draft`/`needs-data` 改成 `solid`
3. 兩篇 ADR(`05-model-routing-integration.adr.md`、`08-no-retrieval-branch-integration.adr.md`)的「決定」欄位待實際拍板
4. 解決「已知的設計層級待決問題」(見最下方)

---
## 需要你親自填的資料(Claude 不可代填)

以下欄位是 evidence-log 型別筆記的核心,依規格要求必須是真實資料,目前全部是 TODO 佔位,且有先後依賴關係:

1. `01-baseline-router-findings.log.md` — 數據結果、至少 1 則真實誤判案例(無依賴,可先做)
2. `03-cascade-router-eval.log.md` — 數據結果、至少 1 則真實誤判案例(無依賴,可先做)
3. `04-embedding-router-threshold-curve.log.md` — 依賴 #2 先有真實資料
4. `04-route-vs-no-route-decision.log.md` — 依賴 #1(且需要 `misclassification-cost-matrix.model` 的權重先校準成真實業務代價,而非目前的示範權重)
5. `05-model-routing-integration.adr.md` 的「決定」— 依賴 #4
6. `08-no-retrieval-branch-integration.adr.md` 的「決定」— 依賴 #4

以及**已建立的 16 篇筆記,每篇底部 3 個反思 section 全部留空**,由你填寫後才能把 `status` 改成 `solid`。

---
## 累積 VERIFY 標記清單

**Batch 1**
1. `00-baseline-router-audit-protocol.spec.md` — collection 命名規則 `user_<id>` 待核對
2. `00-baseline-router-audit-protocol.spec.md` — `chromadb` client API 簽名待核對版本
3. `00-baseline-router-audit-protocol.spec.md` — AsistAi 是否已有 query log 保留機制待確認
4. `01-eval-set-sample-size.model.md` — Wilson CI 範例數字未實際跑程式驗證
5. `02-eval-set-construction.spec.md` — 假設沿用既有 golden set JSONL 欄位格式,待核對是否已有其他 eval harness 用不同命名

**Batch 2**
6. `02-misclassification-cost-matrix.model.md` — 示範用成本權重(10/20/5/1)未經 AsistAi 實際業務代價校準
7. `03-route-vs-no-route-expected-cost.model.md` — 示範用 `baseline_fail_rate` 是理論推導的猜測值,非實測數字,decision.log 必須用真實數字重跑

**Batch 3**
8. `05-router-eval-ci-pipeline.spec.md` — `max_drop=0.03` 門檻未經 `eval-set-sample-size.model` 的信賴區間驗證,eval set 規模小時可能落在雜訊範圍
9. `05-router-eval-ci-pipeline.spec.md` — CI workflow yaml 為示意結構,實際 CI 系統/腳本路徑待核對
10. `05-model-routing-integration.adr.md` — 「決定」欄位需要真實成本數據支持,目前無法拍板,標記為待你決定而非待查證,但一併記錄在此提醒尚未定案

**Batch 4**
11. `01-tenant-isolation-test-protocol.spec.md` — `app.ainvoke(state)` 假設可直接注入 `filters` 做測試,需核對實際 graph 介面或是否需走完整 HTTP 入口測試
12. `02-router-fallback-chain.spec.md` — timeout 數值(0.8s/0.1s/0.05s)為依延遲預算反推的估計值,未經真實 p99 分佈驗證
13. `02-router-fallback-chain.spec.md` — `except Exception` 廣義捕捉例外並降級,需核對是否會掩蓋真正的程式邏輯錯誤
14. `06-router-tier-cost-tradeoff.model.md` — 範例中的 `delta_accuracy=0.09` 與 `avg_misroute_cost=5` 為示範數字,結論對 `delta_accuracy` 高度敏感
15. `07-refusal-cost-asymmetry-rule.model.md` — 把「模型信心分數」當成「P(真的是 OUT_OF_SCOPE)」的代理,兩者未必等價,需用真實 threshold curve 校準

**Batch 5**
16. `08-no-retrieval-branch-integration.adr.md` — 「決定」欄位需要 `route-vs-no-route-decision.log` 的真實數據,目前無法拍板,標記待你決定

---
## 已知的設計層級待決問題

- `00-baseline-router-audit-protocol.spec.md` 的 `AuditQuery` 與 `02-eval-set-construction.spec.md` 的 JSONL schema 高度重複,尚未決定兩者是否該共用同一份 eval set,或刻意保持獨立(見 Batch 1 生成報告)
