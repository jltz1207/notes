---
title: KV Cache（記憶體估算、MHA / GQA / MQA、PagedAttention）
aliases: [KV cache, key-value cache, GQA, MQA, grouped-query attention, PagedAttention]
tags: [context-engineering, transformer, kv-cache, inference]
created: 2026-10-19
related:
  - "[[02-attention]]"
  - "[[01-radix-tries-and-caching]]"
  - "[[04-long-context-quality]]"
---
# KV Cache

> [!summary] TL;DR
> - **KV cache** 存的是每一層、每個已處理 token 的 K 和 V。因為 causal mask 讓舊 token 的計算結果不受新 token 影響（[02-attention.md](02-attention.md) Section 2），生成下一個 token 時只要餵 **1 個新 token**，不必重算整段。實測 SmolLM2-135M：用 cache 只餵 1 個 token，和重算全部 7 個 token 的 logits 最大差 2.19e-05，選出的 token 相同。
> - **速度**：SmolLM2 生成 64 個 token，prompt 180 tokens 時有 cache 1.68 s、沒 cache 8.59 s（5.1 倍）；prompt 720 tokens 時 2.10 s vs 35.63 s（17 倍）。沒有 cache 時，prompt 越長、差距越大（實測，CPU）。
> - **每 token 記憶體 = 2（K、V）× 層數 × KV head 數 × head_dim × 每個數值的 bytes**。Llama-3-8B（fp16）= 2 × 32 × 8 × 128 × 2 = **128 KiB/token**：8k context 1 GiB、32k context 4 GiB，而且是**每個 request** 各一份（依官方 config.json 計算）。
> - **GQA / MQA** 讓多個 query head 共用一組 K/V，KV head 越少 cache 越小：Llama-2-7B（MHA，32 組 KV）512 KiB/token → Llama-3-8B（GQA，8 組）128 KiB → Falcon-7B（MQA，1 組）8 KiB。
> - **PagedAttention** 把 cache 切成固定大小的 block 按需配置，不必替每個 request 預留到最大長度。模擬 8 個 request：預留到 2048 tokens 浪費 61.0%，16-token block 只浪費 1.1%；同樣 8 GiB 能同時服務 32 → 81 個 request。

> [!info] 查證
> - 查證日期：2026-10-19；Python 3.14.6、torch 2.14.1+cpu、transformers 5.20.1、huggingface_hub 2.2.0，在 scratchpad 的拋棄式 venv 執行，CPU only。
> - Section 2 的模型參數直接讀各 repo 的 `config.json`（Llama 系列用公開鏡像 `NousResearch/`）。記憶體是**依公式計算**，只有 SmolLM2 的 cache 大小是從實際 tensor 量出來的（Section 2.3）。
> - Section 4 是 Python **模擬**，驗證的是「預留 vs 分頁」的算術，不是真實 inference engine 的行為；沒有在 GPU server 上實測。
> - 前綴重用（prompt caching）怎麼用 block 索引已寫在 [01-radix-tries-and-caching.md](../../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md)，本篇不重複，只講 cache 本身的大小與配置。

---
## 0. KV cache 是什麼

### 0.1 生成下一個字，要從頭再讀一次嗎？

把生成文字想成**邊讀書邊寫心得**，每寫一個字都要參考前面讀過的內容：

- **沒有筆記**：每寫一個新字，都把整本書從第一頁重讀一次
- **有筆記**：讀過的每一頁都記下標籤（K）和重點（V），寫新字時只翻筆記
- 筆記寫下後永遠不用改：causal mask 讓舊 token 不受新 token 影響（[02-attention.md](02-attention.md) Section 2）

> KV cache = 把每個舊 token 的 K、V 存起來，下一步只算新 token。

---
### 0.2 一步一步看：產生 `Claude reads the prompt` 的下一個 token

SmolLM2-135M 實測（Section 1.3）：

```text
步驟 1 prefill：輸入 6 個 token  Cl aud e reads the prompt
       → 30 層各算出 K、V，存進 cache（第 0 層 K 的 shape (1, 3, 6, 64)）
       → 預測下一個 token：,
步驟 2 decode（有 cache）：只輸入 1 個 token  ,
       → 算 , 的 Q、K、V，Q 和 cache 裡的舊 K、V 加上自己的做 attention
對照（沒有 cache）：輸入全部 7 個 token，從頭算
       → 和步驟 2 的 logits 最大差 2.19e-05，選出的 token 相同
```

- 2.19e-05 是浮點運算順序不同的誤差，不是邏輯差異。
- 有 cache 只算 1 個 token；沒 cache 要算 7 個，而且每多生成一個字就多算一個。

> 結果一樣，工作量少很多。

<br/>

> **「30 層各算出 K、V」存的是什麼**：
>
> SmolLM2 有 30 層 transformer layer，每層都有自己的 attention，所以每層各存一份 K、V（`layers: 30`，見 <u>Section 1.3</u>）。
> - **每層的權重不同**：各有自己的 `W_K`、`W_V`。
> - **每層的輸入不同**：第 l 層吃的是第 l−1 層的輸出（hidden state），不是原始 embedding。
>
> 第 l 層的計算順序（Llama 架構）：
>
> ```text
> h₀ = embedding lookup（每個 token 查表得到的向量）
>
> 第 l 層：
>   x   = RMSNorm(h_{l-1})        # 先 normalize
>   K_l = RoPE(x · W_K^l)         # 投影到 3 head × 64 維，再加位置旋轉
>   V_l = x · W_V^l               # V 不加 RoPE
>   h_l = h_{l-1} + attention(...) + MLP(...)   # 交給下一層
> ```
>
> 所以 cache 裡的 K 不是「`W_K` × lookup embedding」：
> - **第 0 層**：`RoPE(RMSNorm(embedding) · W_K)`，最接近 lookup embedding，但多了 normalize 和位置旋轉。
> - **第 1–29 層**：`h_{l-1}` 已經過前面幾層的 attention，所以第 5 層 `reads` 的 K 也帶有 `Cl aud e` 的資訊。
>
> 越深的層，K、V 越像「這個 token 在前文脈絡下的意思」，而不是「這個字本身」。


<br/>

> **cache 裡的 V 是 softmax 加權、加上 residual 之後的值嗎？**
>
> 不是。cache 存的 V 是這一層**做 attention 之前**的投影 `x · W_V`，沒經過 softmax，也沒加 residual。
>
> 以第 l 層、新 token `,` 為例：
>
> ```text
> h_{l-1}（上一層輸出）
>   │
>   ├─ x = RMSNorm(h_{l-1})
>   │    ├─ Q = RoPE(x · W_Q)
>   │    ├─ K = RoPE(x · W_K)  ──→ 寫進 cache   # 存的是這個
>   │    └─ V = x · W_V        ──→ 寫進 cache   # 存的是這個
>   │
>   ├─ attn = softmax(Q · [舊K; K] / √d) · [舊V; V]   # 從 cache 讀出 6 個舊 token 的 K、V
>   ├─ o    = attn · W_O
>   ├─ h'   = h_{l-1} + o                  # residual 1
>   └─ h_l  = h' + MLP(RMSNorm(h'))        # residual 2，交給第 l+1 層，不存
> ```
>
> - **K、V 是「原料」**：每個 token 在每一層各提供一份，給之後的 token 拿來做 attention，所以要留著。
> - **softmax 加權和是「成品」**：只屬於 `,` 在這一層的計算，算完就變成 `h_l` 往下傳；之後的 token 不會再讀它，所以不存。
>
> 但間接來說，V 確實來自 softmax + residual 的結果：第 l 層的 V 是從 `h_{l-1}` 投影出來的，而 `h_{l-1}` 就是第 l−1 層 softmax 加權、乘 `W_O`、加 residual、過 MLP 的輸出。
> 寫成式子是 `V_l = RMSNorm(h_{l-1}) · W_V^l`，其中 `h_{l-1}` = 第 l−1 層的輸入 + attention 輸出 `o_{l-1}` + MLP 輸出；加進去的是 `o`（V 經 softmax 加權、乘 `W_O` 後的結果），不是 V 本身。
>
> V = 「上一層的成品」 normalize 後乘上這一層的 `W_V`，不是這一層的成品。
>
> （**推論**：順序依 transformers 的 Llama 實作整理，未實測。）

---
### 0.3 代價：省時間，花記憶體

- **省時間**（Section 1.4）：720 tokens 的 prompt 生成 64 tokens，有 cache 2.10 s、沒 cache 35.63 s
- **花記憶體**（Section 2）：筆記要一直放在記憶體裡
    - Llama-3-8B 每 token 128 KiB，32k context 就是 4 GiB
    - 而且是**每個 request 一份**
- 縮小筆記的兩種方法：
    - 多個 head 共用一份筆記（GQA，Section 3）
    - 用到多少才配置多少（PagedAttention，Section 4）

> KV cache 把「重算」換成「記住」：用記憶體換時間。

---
## 1. KV cache 是什麼

### 1.1 為什麼要注意

- **速度**：沒有 cache 時，產生第 k 個 token 要把前 k−1 個 token 全部重算一次。
- **記憶體**：cache 跟著 context 長度線性長大，而且每個同時進行的 request 各有一份。對 inference server 來說，能同時服務多少人、能開多長的 context，常常是 **KV cache 的記憶體**決定的，不是模型權重。
- **成本**：Prompt caching 就是把這份 cache 留到下一個 request 重用（[01-radix-tries-and-caching.md](../../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md)）。

---
### 1.2 圖解：產生 `Claude reads the prompt` 的下一個 token

SmolLM2 把這句切成 6 個 token（`Cl` `aud` `e` `Ġreads` `Ġthe` `Ġprompt`），下一個 token 是 `,`。接著要產生第 8 個 token：

```mermaid
flowchart LR
    subgraph NC["沒有 cache：每一步重算全部"]
        N1["輸入 7 個 token<br>Cl aud e reads the prompt ,"] --> N2["30 層 × 7 個 token<br>全部重算 Q、K、V"]
    end
    subgraph WC["有 cache：只算新 token"]
        C0["cache：30 層<br>前 6 個 token 的 K、V"] --> C2["新 token 的 Q<br>對 7 組 K、V 做 attention"]
        C1["輸入 1 個 token<br>,"] --> C2
        C2 -->|"新 token 的 K、V 寫回"| C0
    end
    classDef good fill:#e8f5e9,stroke:#43a047
    class C2 good
```

- 有 cache 時，每一步只算 1 個 token 的投影；舊 token 的 K、V 直接從 cache 讀。
- 但新 token 的 Q 仍要和**所有**舊 K 做內積：讀 cache 的量和 context 長度成正比，所以 context 越長，每一步 decode 越慢（[02-attention.md](02-attention.md) Section 4.5）。

---
### 1.3 實測：cache 的 shape，以及結果是否一樣

```python
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

repo = "HuggingFaceTB/SmolLM2-135M"
tok = AutoTokenizer.from_pretrained(repo)
model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.float32).eval()
ids = tok("Claude reads the prompt", return_tensors="pt").input_ids
with torch.no_grad():
    out = model(ids, use_cache=True)              # prefill: 6 tokens
cache = out.past_key_values
k0, v0 = cache.layers[0].keys, cache.layers[0].values

nxt = out.logits[:, -1:].argmax(-1)               # next token: ","
with torch.no_grad():
    a = model(nxt, past_key_values=cache, use_cache=True).logits[:, -1]   # feed 1 token
    b = model(torch.cat([ids, nxt], 1), use_cache=False).logits[:, -1]    # feed all 7
print((a - b).abs().max().item(), bool(a.argmax() == b.argmax()))
```

```text
cache type: DynamicCache | has .layers: True
prompt tokens: 6 | layers: 30
layer 0 K shape (batch, kv_heads, seq, head_dim): (1, 3, 6, 64) V: (1, 3, 6, 64)
total cache bytes: 276480  = 45.0 KiB/token in fp32
next token: ',' | max |Δlogit| = 2.193450927734375e-05 | same argmax: True
```

- K、V 的 shape 是 `(batch, kv_heads, seq, head_dim)`：`seq` 這一維隨 context 長大，其他固定。
- 兩種算法的 logits 差 2.19e-05，是浮點運算順序不同造成的誤差，不是邏輯差異；選出的 token 相同。

---
### 1.4 實測：速度

同一個模型、同樣生成 64 個 token，只切換 `use_cache`，兩種 prompt 長度各跑 2 次取較快的一次：

```python
import time

for reps in [20, 80]:
    prompt = ("Context engineering decides what goes into the prompt. " * reps).strip()
    pid = tok(prompt, return_tensors="pt").input_ids
    for use_cache in [True, False]:
        best = float("inf")
        for _ in range(2):
            t = time.perf_counter()
            with torch.no_grad():
                g = model.generate(pid, max_new_tokens=64, min_new_tokens=64, do_sample=False,
                                   use_cache=use_cache, pad_token_id=tok.eos_token_id)
            best = min(best, time.perf_counter() - t)
```

```text
prompt  180 tokens  use_cache=True :   1.68 s for 64 new tokens
prompt  180 tokens  use_cache=False:   8.59 s for 64 new tokens
prompt  720 tokens  use_cache=True :   2.10 s for 64 new tokens
prompt  720 tokens  use_cache=False:  35.63 s for 64 new tokens
```

| Prompt | 有 cache | 沒 cache | 倍數 |
| --: | --: | --: | --: |
| 180 tokens | 1.68 s | 8.59 s | 5.1× |
| 720 tokens | 2.10 s | 35.63 s | 17× |

- **有 cache 時，prompt 變 4 倍只多 0.42 s**：prompt 只在 prefill 算一次，之後 64 步每步只算 1 個新 token。
- **沒 cache 時，prompt 變 4 倍多了 27 s**：64 步裡的每一步都要把整段 prompt 加上已生成的 token 全部重算，成本約是「prompt 長度 × 輸出長度」。
- 這些數字是在 CPU 空閒時量的。第一次量時背景正在跑 Ollama，同一段 code 量到 `use_cache=False` 52.94 s 和 84.96 s 兩個差很多的值，所以重量了一次。

---
## 2. 記憶體估算

### 2.1 為什麼要注意

估 cache 大小才能回答：這張 GPU 開得了多長的 context？同時能服務幾個 request？Context engineering 少放 1,000 個 token，在 server 上就是少佔 1,000 × 每 token 大小的記憶體。

---
### 2.2 圖解：Llama-3-8B 的 128 KiB 怎麼來

```mermaid
flowchart LR
    A["K 和 V<br>× 2"] --> B["32 層<br>× 32"]
    B --> C["8 個 KV head<br>× 8"]
    C --> D["head_dim 128<br>× 128"]
    D --> E["fp16 每個數 2 bytes<br>× 2"]
    E --> F["131,072 bytes<br>= 128 KiB / token"]
    F -->|"× 8,192 tokens"| G["1 GiB / request"]
    F -->|"× 32,768 tokens"| H["4 GiB / request"]
    classDef bad fill:#ffebee,stroke:#e53935
    class H bad
```

- 每一項都是乘法，任何一項減半，cache 就減半：少一半 KV head（GQA，Section 3）、改用 8-bit（2 → 1 byte）、或少一半 context。
- 4 GiB 是**一個** 32k request；同時 10 個就是 40 GiB，已經超過一張 24 GB 顯卡（**推論**）。

---
### 2.3 實測：從 config.json 算，並對照真實 tensor

```python
import json
from huggingface_hub import hf_hub_download

for r in ["NousResearch/Llama-2-7b-hf", "NousResearch/Meta-Llama-3-8B", "tiiuae/falcon-7b",
          "Qwen/Qwen2.5-1.5B-Instruct", "HuggingFaceTB/SmolLM2-135M"]:
    c = json.load(open(hf_hub_download(r, "config.json")))
    L = c.get("num_hidden_layers") or c.get("n_layer")
    H = c.get("num_attention_heads") or c.get("n_head")
    kv = c.get("num_key_value_heads") or (1 if c.get("multi_query") else H)
    hd = c.get("head_dim") or c["hidden_size"] // H
    per_tok = 2 * L * kv * hd * 2                 # K and V, fp16
```

```text
NousResearch/Llama-2-7b-hf       layers=32 q_heads=32 kv_heads=32 head_dim=128 ->   512.0 KiB/token, 8k ctx   4.00 GiB, 32k ctx  16.00 GiB
NousResearch/Meta-Llama-3-8B     layers=32 q_heads=32 kv_heads= 8 head_dim=128 ->   128.0 KiB/token, 8k ctx   1.00 GiB, 32k ctx   4.00 GiB
tiiuae/falcon-7b                 layers=32 q_heads=71 kv_heads= 1 head_dim= 64 ->     8.0 KiB/token, 8k ctx   0.06 GiB, 32k ctx   0.25 GiB
Qwen/Qwen2.5-1.5B-Instruct       layers=28 q_heads=12 kv_heads= 2 head_dim=128 ->    28.0 KiB/token, 8k ctx   0.22 GiB, 32k ctx   0.88 GiB
HuggingFaceTB/SmolLM2-135M       layers=30 q_heads= 9 kv_heads= 3 head_dim= 64 ->    22.5 KiB/token, 8k ctx   0.18 GiB, 32k ctx   0.70 GiB
```

**對照真實 tensor**：SmolLM2 用 fp32（4 bytes）時，公式是 2 × 30 × 3 × 64 × 4 = 46,080 bytes = 45 KiB/token；Section 1.3 實際量到 6 個 token 的 cache 共 276,480 bytes = 45 KiB × 6，**完全吻合**。fp16 則減半成 22.5 KiB（上表）。

---
### 2.4 細節

- **先前討論的「Llama-3-8B 每 token 約 128 KB」**：現在用官方 config 驗證過，是 128 KiB（131,072 bytes）。
- **權重另外算**：8B 參數 × 2 bytes ≈ 16 GB（**推論**）。權重是所有 request 共用一份；KV cache 是每個 request 一份。
- **Falcon-7B 特別小有兩個原因**：只有 1 組 KV（MQA），而且 `head_dim` 只有 64。
- **8-bit / 4-bit KV cache quantization** 可以再砍一半或四分之三，代價是精度（引自 vLLM 等 engine 的文件，未實測）。

---
## 3. MHA / GQA / MQA

### 3.1 為什麼要注意

Section 2.2 的公式裡，**KV head 數**是唯一可以靠架構設計大幅縮小、又不必縮短 context 的項目。三種設計的差別只在「幾個 query head 共用一組 K/V」：

| 設計 | Query head 與 KV head | 例子（Section 2.3） | KV cache / token（fp16） |
| :-- | :-- | :-- | --: |
| **MHA**（Multi-Head Attention） | 每個 query head 各有一組 K/V | Llama-2-7B：32 Q / 32 KV | 512 KiB |
| **GQA**（Grouped-Query Attention） | 每組 query head 共用一組 K/V | Llama-3-8B：32 Q / 8 KV（4 個共用 1 組） | 128 KiB |
| **MQA**（Multi-Query Attention） | 所有 query head 共用 1 組 K/V | Falcon-7B：71 Q / 1 KV | 8 KiB |

---
### 3.2 圖解

```mermaid
flowchart TB
    subgraph MHA["MHA：Llama-2-7B，512 KiB/token"]
        MQ["32 個 Q head"] --> MK["32 組 K/V"]
    end
    subgraph GQA["GQA：Llama-3-8B，128 KiB/token"]
        GQ["32 個 Q head<br>每 4 個一組"] --> GK["8 組 K/V"]
    end
    subgraph MQA["MQA：Falcon-7B，8 KiB/token"]
        FQ["71 個 Q head"] --> FK["1 組 K/V"]
    end
    MHA -->|"KV head 32 → 8：cache ÷4"| GQA
    GQA -->|"KV head 8 → 1、head_dim 128 → 64：cache ÷16"| MQA
```

- Llama-2-7B 和 Llama-3-8B 層數、head_dim 都一樣，cache 差 4 倍**完全**來自 KV head 32 → 8。
- Query head 數不影響 cache 大小：Q 用完就丟，不必存。

---
### 3.3 限制

- KV head 越少，模型表達力越受限。GQA 論文（Ainslie et al., 2023，*GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints*）的結論是 GQA 品質接近 MHA、速度接近 MQA（引自論文，未實測）。這也是近年主流模型多用 GQA 的原因（**推論**，依 Section 2.3 中 Llama-3、Qwen2.5、SmolLM2 都是 GQA）。
- 本篇只比較 cache 大小，沒有比較品質。

---
## 4. PagedAttention

### 4.1 為什麼要注意

Server 收到 request 時不知道它最後會生成多長。傳統做法是替每個 request **預留一段連續記憶體到最大長度**（例如 2048 tokens），結果大部分 request 用不完，預留的部分別人也不能用。**PagedAttention**（vLLM 提出）借用作業系統虛擬記憶體的分頁：cache 切成固定大小的 block，用到才配置，block 不必連續。

---
### 4.2 圖解：8 個 request，兩種配置

```mermaid
flowchart LR
    R["8 個 request<br>實際長度 162 到 1127 tokens<br>合計 6,393 tokens"]
    R --> C["連續預留：每個 2048<br>共 16,384 tokens = 2048 MiB<br>浪費 9,991 tokens（61.0%）"]
    R --> P["16-token block：用到才配<br>共 6,464 tokens = 808 MiB<br>浪費 71 tokens（1.1%）"]
    C -->|"8 GiB 能放"| C2["32 個 request"]
    P -->|"8 GiB 能放"| P2["81 個 request"]
    classDef bad fill:#ffebee,stroke:#e53935
    classDef good fill:#e8f5e9,stroke:#43a047
    class C,C2 bad
    class P,P2 good
```

- 分頁後唯一的浪費是每個 request 最後一個沒填滿的 block，最多 15 tokens；8 個 request 合計 71 tokens。
- 同樣的記憶體，同時服務的 request 數變成約 2.5 倍（32 → 81）。

---
### 4.3 模擬實測

```python
import math, random

random.seed(0)
MAX_LEN = 2048          # reserve for the max sequence length per request
BLOCK = 16              # tokens per page
KIB_PER_TOKEN = 128     # Llama-3-8B fp16 (Section 2.3)

lengths = [random.randint(80, 1200) for _ in range(8)]
used = sum(lengths)
contig = MAX_LEN * len(lengths)
paged = sum(math.ceil(n / BLOCK) * BLOCK for n in lengths)

budget_tok = 8 * 2**30 // (KIB_PER_TOKEN * 1024)            # 8 GiB of KV memory
avg = used / len(lengths)
print(budget_tok // MAX_LEN, int(budget_tok // (math.ceil(avg / BLOCK) * BLOCK)))
```

```text
actual lengths: [868, 941, 162, 610, 1127, 1075, 909, 701] sum 6393
contiguous max_len    : reserved  16384 tok =  2048.0 MiB, wasted   9991 tok (61.0%)
paged 16-token blocks : reserved   6464 tok =   808.0 MiB, wasted     71 tok ( 1.1%)

8 GiB KV budget = 65536 tokens
contiguous: 32 requests fit; paged (avg 799 tok, rounded up to blocks): 81 requests fit
```

---
### 4.4 細節

- **Block 大小**：vLLM 預設 16 tokens（引自 vLLM 文件，未實測）。Block 越大，最後一塊的浪費越多；越小，索引管理的開銷越大。
- **分頁讓前綴共用變簡單**：兩個 request 的前綴相同時，可以指向同一批 block，不必複製。Prompt caching 就建立在這上面，block 怎麼用 hash / radix trie 索引見 [01-radix-tries-and-caching.md](../../rag/concept/advanced/rag_techniques/prompt-caching/01-radix-tries-and-caching.md) Section 3–4。
- **模擬的簡化**：假設每個 request 一開始就知道最終長度；真實 engine 是邊生成邊配置 block，記憶體不夠時要排隊或把 request 暫停、換出（preemption）（引自 vLLM 論文 Kwon et al., 2023，未實測）。
