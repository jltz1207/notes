---
title: "[CLS] 與 [SEP] token"
aliases: [CLS token, SEP token]
tags: [rag, reranking, transformer, token]
created: 2026-10-17
related: ["[[02-walkthrough]]"]
---

兩個都是 tokenizer 自動加進序列的 **special token**，不是原文裡的字，是 BERT 系列模型的格式約定。

---
## `[CLS]`（classification）

- 固定放在**序列最前面**。
- 本身沒有語意，但經過多層 self-attention 後，它的 hidden state 會彙整整個序列的資訊。
- 訓練時，分類任務的 head 就接在它上面，所以模型會學著把「整體判斷」需要的資訊集中到這個位置。
- 在 cross-encoder 裡，相關度分數就是從 `[CLS]` 的向量算出來的。

---
## `[SEP]`（separator）

- 用來**分隔兩段文字**，也標記序列結尾。
- 搭配 token type embedding（segment A / B），讓模型知道哪段是 query、哪段是 doc。

---
## 實際看一下

```python
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("bert-base-uncased")
enc = tok("what is rag", "rag combines retrieval and generation")
print(tok.convert_ids_to_tokens(enc["input_ids"]))
# ['[CLS]', 'what', 'is', 'rag', '[SEP]', 'rag', 'combines', 'retrieval', 'and', 'generation', '[SEP]']
print(enc["token_type_ids"])
# [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1]   ← 0 = query 段，1 = doc 段
```

（以上 output 是依 BERT tokenizer 的規則寫出的預期結果，未實際執行。）

不同模型家族的名稱不同，但作用一樣。例如 RoBERTa / XLM-R（bge-reranker 的 base）用 `<s>` 對應 `[CLS]`，用 `</s>` 對應 `[SEP]`。tokenizer 會自動加上這些 token，不需要手動拼。