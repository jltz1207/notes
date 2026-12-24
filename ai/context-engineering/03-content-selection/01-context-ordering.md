---
title: Context ordering（文件擺放位置、問題位置、文件格式與引用）
aliases: [context ordering, 文件順序, query placement, LongContextReorder, citation, quote grounding, lost in the middle reorder]
tags: [context-engineering, rag, prompt-structure, long-context, ollama]
created: 2026-10-21
related:
  - "[[04-long-context-quality]]"
  - "[[02-attention]]"
  - "[[02-latency]]"
  - "[[01-context-window-management]]"
---
# Context ordering

> [!summary] TL;DR
> - **問題放在文件前後各一次最好**：30 篇 wiki 條目、`qwen2.5:1.5b`，同一組 50 題：
>     - 問題只放結尾：25/50
>     - 只放開頭：19/50
>     - 前後各一次：**35/50**
>     - 前後各一次比只放結尾多答對 10 題（McNemar p=0.03）（實測，<u>Section 4</u>）
> - **這個模型沒有出現 U 形，而是越前面越好**：問題放結尾時，答案文件在第 1 篇 8/10，在第 23 篇 1/10，在緊貼問題的第 30 篇只有 4/10（實測，<u>Section 3</u>）。
> - **錯誤幾乎都是「挑到只對一半條件的文件」**：
>     - 問 Orion 的 billing，答成 Orion 的 search（同一個 project）
>     - 或答成 Cygnus 的 billing（同一個 component）
>     - 問題放結尾的 25 個錯誤裡，22 個是同一個 project（實測，<u>Section 3.3</u>）
> - ⚠️ **LangChain `LongContextReorder` 在文件數是偶數時，會把檢索第 1 名放到最後一篇**：30 篇時第 1 名在 position 30、第 2 名在 position 1（實測）。對這個模型，這比照原順序放第 1 篇差（**推論**，<u>Section 5</u>）。
> - **要求「先抄出原句再回答」：25/50 → 35/50**（p=0.006）。
>     - 抄出來的句子能逐字在文件裡找到的 27 題，**全部答對**
>     - 15 個錯誤全都附了一句文件裡**不存在**的「引文」（實測，<u>Section 7</u>）
> - **XML 格式沒有讓這個小模型答得更準**（plain 26、numbered 20、XML 20 / 50），但多了 40% tokens。編號（numbered / XML）的價值在**追查錯誤**：答錯時，引用的文件編號有 21–24/30 指向錯誤答案真正的來源（實測，<u>Section 6</u>）。
> - **問題放開頭會讓前綴 cache 失效**：同一批文件換一個問題，問題在結尾時 0.35 s，在開頭時 9.27 s，前後各一次 12.39 s（實測，<u>Section 4.5</u>）。

> [!info] 查證
> - 查證日期：2026-10-21。
> - 環境：Ollama 0.32.4 + `qwen2.5:1.5b`（Q4_K_M），CPU only，`temperature 0`、`seed 0`、`num_ctx 8192`、`num_predict 40`（引用 60、quote 120），每次 request 的 `prompt_eval_count` 都是完整長度（2,334–3,254 tokens），沒有被截斷。
> - 套件：Python 3.14.6、tokenizers 0.23.3、langchain-community 0.4.2、langchain-core 1.6.12，在 scratchpad 的拋棄式 venv 執行。
> - 每格 10 題（10 組不同的 seed，每組文件的順序與 owner 都不同），5 個位置，所以每種設定 50 題；每題都和其他設定**同一個 seed、同一個位置**，可以做成對比較（McNemar exact test）。
> - 只測了一個 1.5B 小模型、約 2.4k tokens 的 context；結論是「這個模型在這個設定下」的行為，不能外推到 Claude。Claude 官方文件的建議引自原文，未實測（沒有 API key）。
> - 長 context 品質的基本概念（lost-in-the-middle、NIAH）見 [04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md)；本篇沿用它的 Ollama 呼叫方式和「先看判錯的原始輸出」的評分方法。

---
## 0. 同一批文件，排法不同，答案就不同

### 0.1 先看題目，還是先讀文章？

把一次 RAG 呼叫想成**閱讀測驗**：

- 文件 = 30 張便條，每張寫一個 service 由哪個 team 負責
- 問題 = 考題「Orion 的 billing 是哪個 team？」
- 模型只能**從頭到尾讀一次**，讀過的不能翻回去重讀

> 先看題目再讀便條，讀的時候就知道要找什麼；讀完才看題目，只能靠記憶。

這不只是比喻：

- Causal mask 讓每個 token 只能看**前面**的 token（[02-attention.md](../01-fundamentals/02-attention.md) <u>Section 2</u>）。
- 問題放在結尾時，模型在處理文件那段時還沒看到問題，只有最後的問題 token 能回頭看文件。
- 問題放在開頭時，處理文件時已經看過問題，但答題時離問題很遠。
- **推論**：前後各放一次，兩個好處都拿到。<u>Section 4</u> 的實測支持這點。

---
### 0.2 一步一步看：一題答錯、一題答對

實測（<u>Section 4</u>，seed 0）：30 篇 wiki 條目，答案在第 23 篇。和問題相關的條目：

```text
[ 2] The billing service of Project Draco  is owned by Team Petrel.   ← 同一個 component
[11] The search  service of Project Orion  is owned by Team Raven.    ← 同一個 project
[22] The auth    service of Project Orion  is owned by Team Linnet.   ← 同一個 project
[23] The billing service of Project Orion  is owned by Team Shrike.   ← 答案
問題：Which team owns the billing service of Project Orion?
```

三種問題擺法，文件順序完全相同：

```text
問題只放結尾       → Team Raven   ✗ （[11] Orion 的 search）
問題只放開頭       → Team Raven   ✗
問題前後各放一次   → Shrike       ✓
```

- 模型不是找不到東西，而是**挑了第一篇提到 Orion 的條目**，沒有檢查 component 對不對。
- 只改問題的位置，同一份文件就從答錯變答對。

> 擺放順序本身就是 context engineering 的一個旋鈕，而且免費。

---
### 0.3 這篇測的四個旋鈕

| 旋鈕 | 測什麼 | 結果（50 題） | 章節 |
| :-- | :-- | :-- | :-- |
| 答案文件放第幾篇 | 第 1、8、15、23、30 篇 | 越前面越好：8 → 1–4 / 10 | <u>Section 3</u> |
| 問題放哪裡 | 結尾 / 開頭 / 前後各一次 | 25 / 19 / **35** | <u>Section 4</u> |
| 檢索結果怎麼排 | 原順序 vs `LongContextReorder` | 偶數篇時第 1 名被放到最後（推論會變差） | <u>Section 5</u> |
| 文件格式、引用 | plain / numbered / XML；先抄原句 | 格式不影響準確率；先抄原句 25 → **35** | <u>Section 6</u>、<u>Section 7</u> |

---
## 1. Context ordering 在決定什麼

### 1.1 為什麼要注意

RAG 或 agent 把文件放進 prompt 時，至少有三個決定，通常沒人刻意做：

- **文件的順序**：照 retriever 分數由高到低？反過來？還是頭尾交錯？
- **問題的位置**：system prompt 裡先講任務、文件放後面？還是文件先、問題最後？
- **文件的包裝**：直接串接？加編號？加 XML tag 和 source？

> 這三個決定不增加任何 token 成本（XML 包裝例外，<u>Section 6.3</u>），但會改變答案。

---
### 1.2 和既有筆記的分工

- 長 context 品質下降的現象與論文：[04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md)，本篇只測「排法」。
- Lost in the Middle 簡述與 reranker 把 top 50 壓到 top 5：[03-when-to-use.md](../../rag/concept/advanced/rag_techniques/contextual-retrieval/03-when-to-use.md) <u>Section 4.6</u>。
- 動態組 prompt（midstream）：[01-context-window-management.md](../../rag/concept/advanced/rag_techniques/production-patterns/01-context-window-management.md) <u>Section 3</u>。
- 前綴重用與 TTFT：[02-latency.md](../02-api-cost-and-limits/02-latency.md) <u>Section 3</u>；本篇 <u>Section 4.5</u> 只補「問題位置」對 cache 的影響。

---
## 2. 實驗設計

### 2.1 圖解：一個 prompt 長什麼樣

```mermaid
flowchart TD
    subgraph P["一個 prompt：30 篇 wiki 條目，約 2,430 tokens"]
        D1["[1] The reporting service of Project Cygnus<br>is owned by Team Kestrel. ⋯"]
        D11["[11] search / Orion → Team Raven<br>⚠️ 同 project 的干擾"]
        D23["[23] billing / Orion → Team Shrike<br>✓ 答案（位置 1、8、15、23、30 輪流）"]
        D30["[30] ⋯"]
        Q["Question: Which team owns the billing service<br>of Project Orion? Answer with the team name only."]
        D1 --- D11 --- D23 --- D30 --- Q
    end
    classDef gold fill:#e8f5e9,stroke:#43a047
    classDef bad fill:#ffebee,stroke:#e53935
    class D23 gold
    class D11 bad
```

- 30 篇 = 6 個 project（Orion、Vega、Lyra、Draco、Cygnus、Hydra）× 5 個 component（billing、search、auth、notifications、reporting），每篇一個 team，team 名不重複。
- 和答案只差一個條件的干擾有 9 篇：4 篇是 Orion 的其他 component，5 篇是其他 project 的 billing。
- 這模擬 RAG 裡「檢索回來的 chunk 都很像」的情況，和 [04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) <u>Section 2</u> 的困難版 NIAH 同一個想法。

---
### 2.2 Code

```python
def make_docs(seed):
    rng = random.Random(seed)
    teams = rng.sample(TEAMS, 30)                       # unique owner per doc
    docs = []
    for (p, c), t in zip([(p, c) for p in PROJECTS for c in COMPONENTS], teams):
        text = (f"The {c} service of Project {p} is owned by Team {t}. "
                f"It runs in {rng.choice(REGIONS)}, was last deployed on 2026-{rng.randint(1, 9):02d}-{rng.randint(10, 28)}, "
                f"and pages the on-call engineer through #{p.lower()}-{c}-alerts. "
                f"Its p95 latency target is {rng.choice([120, 150, 200, 250, 300])} ms "
                f"and its monthly error budget is {rng.choice([0.1, 0.2, 0.5])}%.")
        docs.append({"project": p, "component": c, "team": t, "text": text})
    gold = next(d for d in docs if (d["project"], d["component"]) == ("Orion", "billing"))
    others = [d for d in docs if d is not gold]
    rng.shuffle(others)
    return gold, others

def place(gold, others, pos):                           # pos: 1-based position of the gold doc
    docs = others[:]
    docs.insert(pos - 1, gold)
    return docs

def build(docs, fmt, query_at):
    body = render(docs, fmt)                            # plain / numbered / xml, Section 6
    q = f"Question: {QUESTION} Answer with the team name only."
    if query_at == "end":
        return f"Below are internal wiki entries.\n\n{body}\n\n{q}"
    if query_at == "start":
        return f"{q}\n\nBelow are internal wiki entries.\n\n{body}"
    if query_at == "both":
        return f"{q}\n\nBelow are internal wiki entries.\n\n{body}\n\n{q}"

def grade(ans, gold, docs):
    t = first_team(ans)                                 # first team name that appears in the answer
    if t == gold["team"]:
        return "ok"
    src = next(d for d in docs if d["team"] == t)       # where did the wrong team come from?
    return "wrong:same-project" if src["project"] == "Orion" else \
           "wrong:same-component" if src["component"] == "billing" else "wrong:other"
```

- `ask()` 和 [04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) <u>Section 2.2</u> 相同，只是 `num_ctx` 設 8192、`num_predict` 設 40。
- `num_predict 40` 是記取 [04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) <u>Section 2.4</u> 的教訓：輸出上限太小，完整句子的回答會被截斷、誤判成錯。<u>Section 3</u>、<u>Section 4</u> 的 150 題，最長的回答是 73 個字元（一句完整句子），沒有一題被截斷。
- 評分抓答案裡**第一個出現的 team 名**，再回查它來自哪篇文件，所以能分出錯誤類型。

---
## 3. 實測：答案文件放第幾篇

### 3.1 結果

問題放結尾、numbered 格式，每格答對次數 / 10：

| 答案在第幾篇 | 1 | 8 | 15 | 23 | 30（緊貼問題） | 合計 |
| :-- | --: | --: | --: | --: | --: | --: |
| 答對 | **8** | 5 | 7 | **1** | 4 | 25/50 |

- **不是 U 形**：Lost in the Middle 預期最後一篇（緊貼問題）也會很好，這裡第 30 篇只有 4/10。
- **大致是越前面越好**，第 23 篇最差。每格只有 10 題，第 8 篇（5）和第 15 篇（7）的差異在雜訊範圍內。

> [!note] 和論文的差異
> Lost in the Middle（Liu et al., 2023）：「performance is often highest when relevant information occurs at the beginning or end of the input context」（引自原文，未實測）。
> - 這次實測只看到「開頭」那一半：第 1 篇最好。
> - 「結尾」那一半沒有出現：第 30 篇 4/10，比第 1 篇差。
> - 可能的原因（未驗證）：模型太小、context 只有 2.4k、干擾和答案太像；論文用的是 GPT-3.5、Claude 1.3 等較大的模型，與 10–30 篇 Wikipedia 文件（引自原文）。

---
### 3.2 圖解：答錯時答了什麼

```mermaid
flowchart LR
    W["問題放結尾<br>25 個錯誤"] -->|"22 個"| SP["同一個 project<br>例：Orion search → Team Raven"]
    W -->|"2 個"| SC["同一個 component<br>例：Cygnus billing → Team Dunlin"]
    W -->|"1 個"| O["都不相同<br>Cygnus auth → Team Warbler"]
    W -.->|"依位置分"| B["17 / 25 的錯誤答案<br>來自排在答案文件前面的條目"]
    classDef bad fill:#ffebee,stroke:#e53935
    class SP bad
```

- 沒有一題是編造的 team 名：錯誤答案全部是 prompt 裡真的存在的另一篇。
- 模型最常犯的錯是「看到 Orion 就停」：只比對了 project，沒比對 component。

---
### 3.3 怎麼讀

- **推論**（依 3.1、3.2）：對這個模型，答案前面每多一篇「看起來對」的干擾，就多一次被搶先的機會。答案越後面，前面的干擾越多，所以越後面越差。
- 這也解釋了第 30 篇為什麼不好：緊貼問題沒有幫助，前面 29 篇裡的 9 篇干擾都已經出現過了。
- 對 RAG 的含義：**最有把握的 chunk 放第一篇**；放進 context 的干擾越少越好（reranker 把 top 50 壓到 top 5 的理由，見 <u>Section 1.2</u>）。

---
## 4. 實測：問題放哪裡

### 4.1 為什麼要注意

常見的 prompt 有兩種寫法：

- **任務先講**：「請回答以下問題：⋯」→ 文件
- **文件先放**：文件 → 「根據以上內容，⋯」

> 兩種寫法的差別，在 causal mask 下不是風格問題（<u>Section 0.1</u>）。

---
### 4.2 結果

同一批文件、同一個答案位置，只改問題的位置。每格答對次數 / 10：

| 問題位置 | 1 | 8 | 15 | 23 | 30 | 合計 |
| :-- | --: | --: | --: | --: | --: | --: |
| 只放結尾（`end`） | 8 | 5 | 7 | 1 | 4 | 25/50 |
| 只放開頭（`start`） | 7 | 5 | 4 | 2 | 1 | 19/50 |
| 前後各一次（`both`） | **9** | 5 | **8** | **5** | **8** | **35/50** |

```mermaid
xychart-beta
    title "答對次數 / 10（qwen2.5:1.5b，30 篇）"
    x-axis "答案在第幾篇" [1, 8, 15, 23, 30]
    y-axis "答對" 0 --> 10
    line [8, 5, 7, 1, 4]
    line [7, 5, 4, 2, 1]
    line [9, 5, 8, 5, 8]
```

- 三條線由上到下（在第 30 篇的位置）：`both` 8、`end` 4、`start` 1。
- `both` 在第 23、30 篇的優勢最大：`end` 在這兩格只有 1、4，`both` 是 5、8。
- `start` 的形狀是「離問題越遠越差」：問題在開頭，答案在第 30 篇時只有 1/10。

---
### 4.3 差異是真的嗎：成對比較

每一題在三種設定下用的是同一份文件、同一個位置，所以可以逐題比較（McNemar exact test）：

| 比較 | 只有前者答對 | 只有後者答對 | p 值 |
| :-- | --: | --: | :-- |
| `both` vs `end` | 14 | 4 | **0.031** |
| `both` vs `start` | 17 | 1 | **0.0001** |
| `end` vs `start` | 13 | 7 | 0.26 |

- `both` 比另外兩種好，在 50 題的樣本下是顯著的。
- `end` 比 `start` 多 6 題，方向和 Claude 官方建議一致，但**不顯著**：這 50 題不足以下結論。

錯誤的類型（50 題中的錯誤數）：

| 問題位置 | 同一個 project | 同一個 component | 其他 / 沒有 team 名 | 錯誤來自答案文件前面 |
| :-- | --: | --: | --: | :-- |
| `end` | 22 | 2 | 1 | 17/25 |
| `start` | 18 | **11** | 2（答成 `Team Orion`、`Project Orion`） | 23/29 |
| `both` | 10 | 5 | 0 | 6/15 |

- `start` 多了很多「同一個 component」的錯誤：答案離問題遠時，模型連 project 都比對錯。
- `both` 的錯誤比較少「被前面的干擾搶先」（6/15）。

---
### 4.4 怎麼讀

- **推論**（依 4.2、4.3 與 causal mask）：
    - 問題在開頭：處理每篇文件時已經知道要找什麼，所以第 1 篇最好；但答題時離問題遠，越後面越差。
    - 問題在結尾：答題時問題就在旁邊；但處理文件時不知道要找什麼。
    - 前後各一次：兩者都有，只多 19–27 tokens。
- 這是「重複關鍵指令」的特例。代價是問題要寫兩次；問題很長（例如整段任務說明）時，第二次可以只放問題本身。

---
### 4.5 和前綴 cache 的關係

同一批文件，先問 Q1（Orion billing），再問 Q2（Vega search），再問一次 Q1（實測，每種擺法用一組新的文件，避免互相共用前綴）：

| 問題位置 | Q1 第一次 | Q2（同一批文件） | Q1 再一次 |
| :-- | --: | --: | --: |
| `end` | 8.47 s | **0.35 s** | 0.40 s |
| `start` | 9.37 s | **9.27 s** | 0.29 s |
| `both` | 12.18 s | **12.39 s** | 0.38 s |

- 時間是 client 端 wall-clock，`num_predict 8`，幾乎都是 prefill（Q2 那欄，Ollama 回報的 `prompt_eval_duration` 分別是 0.11、8.99、12.03 s）。
- **`end`**：Q2 和 Q1 共用「說明 + 30 篇文件」這段前綴，只要算最後的問題，0.35 s。
- **`start`、`both`**：prompt 的第一句就是問題，換問題 = 從第一個 token 就對不上，整段重算。這和 [02-latency.md](../02-api-cost-and-limits/02-latency.md) <u>Section 3</u> 的「最前面多 1 個字元就不能重用」是同一件事。
- `Q1 再一次` 三種都很快：Ollama 在 Q2 之後還留著 Q1 的前綴。**推論**：這台機器的 Ollama 至少同時保留 2 份前綴 cache（[02-latency.md](../02-api-cost-and-limits/02-latency.md) <u>Section 3.5</u> 的待確認項目，這裡只確認了「至少 2 份」）。
- `both` 第一次比 `end` 慢 3.7 s，prompt 只多 27 tokens，原因未查明。可能是 CPU 負載波動，這組只跑了一次。
- 第一次跑這個實驗時，三種擺法用了**同一批文件**，`both` 第一次只要 0.39 s：它的開頭（問題 + 文件）和剛跑過的 `start` 完全一樣，命中了 `start` 留下的 cache。所以後來改成每種擺法用新的文件重跑，上表是重跑的結果。

> 品質和 cache 的取捨：`both` 品質最好，但同一批文件換問題時不能重用 cache；`end` 能重用，品質次之。文件固定、問題常換（例如對同一份長文件連續問答）時，這個取捨最明顯。

---
## 5. 檢索結果怎麼排：`LongContextReorder`

### 5.1 這個工具在做什麼

LangChain 的 `LongContextReorder` 是針對 Lost in the Middle 設計的：

- 輸入：retriever 回傳的文件，**最相關的在最前面**
- 輸出：把最相關的放在頭尾，最不相關的放在中間

原始碼（langchain-community 0.4.2，實測讀出）：

```python
def _litm_reordering(documents: List[Document]) -> List[Document]:
    documents.reverse()
    reordered_result = []
    for i, value in enumerate(documents):
        if i % 2 == 1:
            reordered_result.append(value)
        else:
            reordered_result.insert(0, value)
    return reordered_result
```

- 先反轉（最不相關的變成第一個）。
- 依序處理：偶數 index 插到最前面，奇數 index 接到最後面。

---
### 5.2 實測：第 1 名被放到哪裡

```python
from langchain_core.documents import Document
from langchain_community.document_transformers import LongContextReorder

for n in [5, 10, 30]:
    ranked = [Document(page_content=f"rank{r}") for r in range(1, n + 1)]
    out = LongContextReorder().transform_documents(ranked)
    order = [int(d.page_content[4:]) for d in out]
```

```text
n=5  order by position: [1, 3, 5, 4, 2]
     position of rank 1..5: [1, 5, 2, 4, 3]
n=10 order by position: [2, 4, 6, 8, 10, 9, 7, 5, 3, 1]
     position of rank 1..5: [10, 1, 9, 2, 8]
n=30 order by position: [2, 4, 6, ..., 28, 30, 29, 27, ..., 3, 1]
     position of rank 1..5: [30, 1, 29, 2, 28]
```

- **文件數是奇數**（5）：第 1 名在**最前面**。
- **文件數是偶數**（10、30）：第 1 名在**最後面**，第 2 名才在最前面。
- 文件數的奇偶由 retriever 的 `k` 決定，例如 `k=4`、`k=10` 都是偶數，第 1 名都會被放到最後。

---
### 5.3 圖解：同一份檢索結果，兩種排法

```mermaid
flowchart LR
    R["retriever 回傳 30 篇<br>第 1 名 = Orion billing（答案）"] -->|"照原順序"| A["答案在第 1 篇<br>Section 3 實測：8/10"]
    R -->|"LongContextReorder"| B["答案在第 30 篇<br>Section 3 實測：4/10"]
    classDef good fill:#e8f5e9,stroke:#43a047
    classDef bad fill:#ffebee,stroke:#e53935
    class A good
    class B bad
```

- **推論**（依 <u>Section 3.1</u> 的位置曲線，沒有直接跑 `LongContextReorder` + 模型）：如果 retriever 的第 1 名就是答案，對這個模型，`LongContextReorder` 會讓正確率從 8/10 掉到 4/10。
- `LongContextReorder` 的前提是模型有 U 形曲線，結尾也很好。<u>Section 3</u> 的模型沒有這個性質，前提就不成立。

> [!warning] 套用 reorder 之前先量自己的模型
> `LongContextReorder` 不會報錯，也不會說它把第 1 名放到哪裡。模型的位置曲線不是 U 形時（例如 <u>Section 3</u> 的「越前面越好」），它可能把最好的文件放到最差的位置。先用自己的模型跑一次 <u>Section 3</u> 的位置實驗，再決定要不要 reorder。

---
## 6. 文件格式與引用

### 6.1 三種格式

同一份文件（seed 0，答案在第 15 篇）的三種包裝：

```text
plain：      The billing service of Project Draco is owned by Team Petrel. It runs in ...

numbered：   [2] The billing service of Project Draco is owned by Team Petrel. It runs in ...

xml：        <document index="2">
             <source>wiki/draco/billing.md</source>
             <document_content>
             The billing service of Project Draco is owned by Team Petrel. It runs in ...
             </document_content>
             </document>
```

- XML 格式照 Claude 官方文件的範例結構（<u>Section 6.4</u>）。
- 問題改成要求引用：`Answer with the team name, then the number of the document you used, like: Team X (document N).`

---
### 6.2 結果

問題放結尾，每格答對次數 / 10，加上引用的正確率：

| 格式 | 1 | 8 | 15 | 23 | 30 | 答對 | 引用正確 | 答錯時能追到來源 |
| :-- | --: | --: | --: | --: | --: | --: | --: | --: |
| plain | 7 | 7 | 7 | 3 | 2 | **26/50** | 8/50 | 0/24 |
| numbered | 8 | 7 | 4 | 0 | 1 | 20/50 | 18/50 | **24/30** |
| xml | 9 | 8 | 2 | 0 | 1 | 20/50 | 18/50 | 21/30 |

- **引用正確**：引用的文件編號 = 答案文件的位置。plain 沒有編號，模型只能用猜的；8 次「猜對」全部是答案在第 1 篇時答 `document 1`。
- **答錯時能追到來源**：答錯時，引用的那篇文件確實寫著模型答的那個 team。numbered 30 個錯誤中有 24 個是這樣：看引用就知道它被哪篇干擾騙了。
- 和 <u>Section 4</u> 的 `end` 比：同樣是 numbered + 問題在結尾，只多了「要附引用」這句，答對從 25 降到 20。這組沒有做成對檢定，可能是雜訊。
- 答案在第 23、30 篇時，三種格式都很差，和 <u>Section 3</u> 的位置效應一致。

---
### 6.3 Token 成本

同一份文件（seed 0，答案在第 15 篇），用 Qwen2.5 tokenizer 計算（實測）：

| 格式 | Tokens | 比 plain 多 |
| :-- | --: | --: |
| plain | 2,299 | — |
| numbered | 2,410 | +111（+5%） |
| xml | 3,209 | +910（+40%） |

- XML 的 tag 和 `<source>` 路徑每篇多出約 30 tokens。
- 對這個小模型，多出的 40% 沒有換到準確率（20 vs 20）。

---
### 6.4 和官方文件的差異

> [!note] 和官方文件的差異
> Claude 官方文件（Long context prompting）建議三件事（引自原文，未實測）：
> 1. 「Place your long documents and inputs near the top of your prompt, above your query, instructions, and examples.」並註明「Queries at the end can improve response quality by up to 30 percent in tests, especially with complex, multidocument inputs.」
> 2. 「wrap each document in `<document>` tags with `<document_content>` and `<source>` (and other metadata) subtags for clarity.」
> 3. 「ask Claude to quote relevant parts of the documents first before carrying out its task.」
>
> 這次用 `qwen2.5:1.5b`、2.4k tokens 實測：
> - **1 方向一致但不顯著**：`end` 25 vs `start` 19（p=0.26）。而且官方沒提的「前後各一次」更好（35）。官方的建議是針對 **20k+ tokens** 和 Claude，這裡兩者都不符合。
> - **2 對準確率沒有幫助**（XML 20 vs plain 26），但編號讓錯誤可以追查（<u>Section 6.2</u>）。這可能是小模型的限制，不能推到 Claude。
> - **3 有效**，見 <u>Section 7</u>。

---
## 7. 先抄出原句，再回答

### 7.1 Prompt

問題放結尾、numbered 格式，最後一句改成：

```text
Question: Which team owns the billing service of Project Orion? First copy the one sentence that answers
the question inside <quote></quote> tags, then give the team name inside <answer></answer> tags.
```

評分只看 `<answer>` 裡的 team；另外檢查 `<quote>` 裡的句子能不能**逐字**在 30 篇文件裡找到。

---
### 7.2 結果

| 設定 | 1 | 8 | 15 | 23 | 30 | 合計 |
| :-- | --: | --: | --: | --: | --: | --: |
| 只問答案（<u>Section 4</u> 的 `end`） | 8 | 5 | 7 | 1 | 4 | 25/50 |
| 先抄原句再回答 | **10** | 6 | 7 | **6** | **6** | **35/50** |

- 成對比較：只有「先抄原句」答對 11 題，只有「只問答案」答對 1 題，McNemar **p=0.0063**。
- 最大的改善在第 23 篇：1 → 6。

---
### 7.3 圖解：錯誤的引文是編出來的

```mermaid
flowchart TD
    A["50 題都附了 quote"] -->|"quote 逐字出現在文件裡"| V["27 題<br>✓ 27 題全部答對"]
    A -->|"quote 不在任何文件裡"| N["23 題"]
    N -->|"改寫了句型"| N1["8 題答對<br>例：The team that owns the billing service<br>of Project Orion is Team Shrike."]
    N -->|"把干擾的 team 拼進答案的句子"| N2["15 題答錯<br>例：The billing service of Project Orion<br>is owned by Team Merlin.<br>⚠️ Merlin 其實是 Orion search 的 owner"]
    classDef good fill:#e8f5e9,stroke:#43a047
    classDef bad fill:#ffebee,stroke:#e53935
    class V good
    class N2 bad
```

- **15 個錯誤全部附了一句文件裡不存在的「引文」**：句型和答案文件一模一樣，只是 team 換成干擾文件的 team。模型不是抄錯篇，而是把兩篇**拼成一句**。
- 8 個答對但不逐字的 quote，全部在答案位於第 1 篇時出現，都是改寫成 `The team that owns ... is Team X.`。
- **推論**：「quote 必須逐字出現在文件裡」可以當成一個便宜的程式檢查。
    - 通過的 27 題全對。
    - 被擋下的 23 題裡有 8 題其實是對的，要重問或交給人看。

> 要求引文的價值有兩層：讓模型答得更準（25 → 35），以及讓錯誤可以用字串比對抓出來。

---
## 8. 判斷流程：文件怎麼排

```mermaid
flowchart TD
    S["要把檢索到的文件放進 prompt"] --> Q1{"同一批文件<br>會連續問不同問題嗎？"}
    Q1 -->|"會：例如對同一份手冊連續問答"| E["文件在前、問題只放結尾<br>Q2 只要 0.35 s（Section 4.5）"]
    Q1 -->|"不會：每次檢索結果都不同"| B["問題前後各放一次<br>25 → 35 / 50（Section 4）"]
    E --> O{"文件之間很像嗎？<br>例：Orion search vs Orion billing"}
    B --> O
    O -->|"很像"| QT["要求先抄原句，再檢查是否逐字出現<br>25 → 35 / 50（Section 7）"]
    O -->|"不像"| R{"要用 LongContextReorder 嗎？"}
    QT --> R
    R -->|"先量自己模型的位置曲線"| C{"曲線是 U 形嗎？"}
    C -->|"是"| RE["可以 reorder<br>⚠️ 注意 k 是偶數時第 1 名在最後"]
    C -->|"不是：例如越前面越好"| D["照 retriever 分數由高到低<br>第 1 名放第 1 篇"]
    classDef warn fill:#fff8e1,stroke:#f9a825
    class RE warn
```

- 本篇所有數字來自一個 1.5B 模型；換成 Claude 或其他大模型時，**位置曲線要重量**，流程圖的問題順序可以沿用。
- 需要追查錯誤時（例如 production 的 RAG），用 numbered 或 XML 加上引用，比 plain 多 5–40% tokens（<u>Section 6.3</u>）。

---
## 9. 限制

- **只有一個 1.5B、4-bit 量化的模型**、約 2.4k tokens。論文與 Claude 官方建議針對的是更大的模型與更長的 context（20k+），結論不能直接外推。
- **每格只有 10 題**：<u>Section 4.3</u> 的 `both` 優勢與 <u>Section 7.2</u> 的 quote 優勢是顯著的；位置曲線上相鄰兩格的差異（例如第 8 篇 5 vs 第 15 篇 7）不顯著。
- **合成文件、單一事實問題**：每篇只有一個 owner，問題只有一種句型；真實文件更長、更雜，多跳問題沒測。
- **干擾的位置沒有控制**：干擾文件在哪一篇由 seed 決定，不同位置的格子裡，答案前面的干擾數不同。這正是 <u>Section 3.3</u> 推論的來源，但也代表「位置效應」和「前面有幾篇干擾」混在一起。
- **<u>Section 5</u> 是推論**：沒有直接跑 `LongContextReorder` + 模型，而是用 <u>Section 3</u> 的位置曲線推算。
- **`temperature 0` 不保證可重現**（[04-long-context-quality.md](../01-fundamentals/04-long-context-quality.md) <u>Section 2.4</u>）；這次沒有重跑同一題來量翻轉率。
