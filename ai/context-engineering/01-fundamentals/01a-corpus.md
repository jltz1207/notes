---
title: 語料（tokenizer 語料 vs 模型的訓練語料、公開語料資料集）
aliases: [corpus, 語料, tokenizer 語料, 訓練語料, Common Crawl]
tags: [context-engineering, tokenizer, corpus, dataset]
created: 2026-10-20
related:
  - "[[01-tokenization]]"
  - "[[01b-bpe]]"
---
# 語料（Corpus）

> [!summary] TL;DR
> - **語料（corpus）** 是拿來訓練或分析的一大批文字資料（<u>Section 1.1</u>）。
> - **做一個 LLM 有兩個 training，各吃各的語料**（<u>Section 1.2</u>）：
>     - tokenizer 語料用來編字典（merge rules + vocab）
>     - 模型的訓練語料用來訓練模型
>     - 字典一定先編好、固定下來，才開始訓練模型
> - **之後輸入的 prompt 不是語料**：tokenizer 只拿字典來切，打 100 萬次 `contextual` 也不會變成 1 個 token（<u>Section 1.2</u>）。
> - **字典裡常見 ≠ 模型學得好**：在 tokenizer 語料裡常見、在模型語料裡少見的 token，行為可能比較怪（**推論**；glitch token 例子未查證，<u>Section 1.3</u>）。
> - 公開語料大多以 Common Crawl 為原料，差別在怎麼清洗、留下什麼；GPT-4、Claude、Qwen 等商業模型的語料大多不公開（引自各資料集論文，未實測，<u>Section 2</u>）。

> [!info] 查證
> - 本篇**沒有實測**。<u>Section 2</u> 的資料集表查證日期 2026-10-20，引自各資料集的論文或官方頁面，來源列在 <u>Section 2.1</u> 最後。
> - Tokenizer、vocab 是什麼見 [01-tokenization.md](01-tokenization.md) <u>Section 1</u>；BPE 怎麼用語料學出 vocab 見 [01b-bpe.md](01b-bpe.md)。

---
## 1. 語料是什麼

### 1.1 語料是什麼？

>`語料（corpus）`就是拿來訓練或分析的一大批文字資料。
>
>- 單位：一份份文件或句子，例如網頁、書、維基百科、程式碼 repo、對話紀錄
>- 規模：LLM 的訓練語料是幾千億到幾兆 token；tokenizer 語料通常是其中的抽樣（見下方）
>- 用途：讓演算法從裡面「數」出統計規律

---
### 1.2 和模型的訓練語料一樣嗎？

**語料 = tokenizer 的所有餵食資料？** 大致是，但要分清楚哪個階段、餵給誰：

- **對：語料是 training 時用的文字**
    - 用來學 merge rules（[01b-bpe.md](01b-bpe.md) <u>Section 2.1</u>），只在編字典時用一次
    - 學完後 merge rules 就固定了
- **不對 ①：之後輸入的 prompt 不是語料**
    - Encoding 時送進去的文字只是**拿字典來切**，tokenizer 不會從中學新規則
    - 你打 100 萬次 `contextual`，它也不會變成 1 個 token
- **不對 ②：`tokenizer 語料和模型的訓練語料是兩回事`**
    - 做一個 LLM 有**兩個不同的 training**，各自吃各自的文字資料

<br/>

>**用字典的比喻看「兩回事」**
>> 語料只影響編字典，不影響查字典。
>
>① **先編字典**（訓練 tokenizer）
>
>- 拿一批文字，數出常見片段，產出 merge rules 和 vocab
>- 這批文字叫 **tokenizer 語料**
>- 產出的是**字典**：不理解意思，只負責切字
>
>② **再用字典讀書**（訓練模型）
>
>- 拿另一批（通常大很多的）文字，`先用字典切成 token ID`
>- 模型讀這些 ID，學「下一個 token 是什麼」
>- 這批文字叫**模型的訓練語料**
>- 產出的是**模型**：會理解、會生成
>
>>一個產出字典，一個產出模型：不同的步驟，也是不同的資料。

```mermaid
flowchart LR
    B["模型的訓練語料<br>幾千億到幾兆 token"]
    B -->|"抽一部分樣本（未查證）"| A["tokenizer 語料"]
    A -->|"① 編字典"| D["字典<br>merge rules + vocab<br>編好後固定"]
    B -->|"全部，用字典切成 token ID"| M["② 訓練模型"]
    D -->|"切字"| M
```

- Tokenizer 語料通常是模型語料的抽樣，兩者重疊但大小不同；各家怎麼抽、抽多少大多沒有公開（未查證）。
- 字典一定**先**編好、固定下來，才開始訓練模型；訓練期間字典不會改。

---
### 1.3 為什麼要分清楚

- **字典裡常見 ≠ 模型學得好**：某個片段在 tokenizer 語料裡常見而變成 token，但如果它在模型語料裡很少出現，模型就很少練習到這個 token。
    - **推論**：這類 token 的行為可能比較怪。社群稱為 glitch token，常見例子是 GPT-2 / GPT-3 tokenizer 裡的 `SolidGoldMagikarp`（引自社群報告，未查證）。
- **比例不一定一樣**：Qwen2.5 的中文 token 少（[01-tokenization.md](01-tokenization.md) <u>Section 2.3</u>），只代表它的 **tokenizer 語料**中文比例高（**推論**）；模型語料通常相近，但不保證一樣。

---
## 2. 公開的大型語料資料集

### 2.1 有哪些資料集

以下都是可以下載或有論文描述的公開語料（查證日期 2026-10-20，引自各資料集的論文或官方頁面，未實測）：

| 資料集 | 內容 | 規模 | 用在 |
| :-- | :-- | :-- | :-- |
| **Common Crawl** | 定期爬取的整個網路快照，未清洗 | — | 下面 C4、RefinedWeb、FineWeb、RedPajama 都從它取材 |
| **C4**（Colossal Clean Crawled Corpus） | 2019 年 4 月 Common Crawl 快照，清洗後只留英文網頁 | 超過 1,560 億 token | Google T5 |
| **WebText** | Reddit 上至少 3 karma 的貼文所連到的網頁，移除了 Wikipedia | 約 40 GB 文字，**未公開** | OpenAI GPT-2 |
| **The Pile** | EleutherAI 混合 22 個子資料集（網頁、論文、書、程式碼…） | 825 GiB 英文文字 | EleutherAI 的 GPT-Neo、Pythia（未查證） |
| **The Stack** | GitHub 上開源授權（permissive license）的程式碼，作者可要求移除 | v1.2 為 6.4 TB | BigCode StarCoder |
| **RefinedWeb** | 嚴格過濾、去重的 Common Crawl | 約 5 兆 token，公開其中 6,000 億 | Falcon |
| **RedPajama-V1** | 照 LLaMA 論文描述重建的語料（CommonCrawl、C4、GitHub、arXiv、書、Wikipedia、StackExchange） | 約 1.2 兆 token | 重建 LLaMA 的開源模型 |
| **FineWeb** | Hugging Face 清洗、去重的 96 個 Common Crawl 快照 | 約 15 兆 token（後續版本更大） | 開源模型的預訓練 |
| **Dolma** | AI2 混合網頁、論文、程式碼、公版書、社群媒體、百科 | 約 3 兆 token | AI2 OLMo |

- 規模的單位各家不同（token、GB、GiB），直接照原文寫，不互相換算。
- 很多資料集都以 Common Crawl 為原料，差別在**怎麼清洗、留下什麼**：留下越多某類文字，tokenizer 就越可能把那類文字切得省（**推論**，依 [01-tokenization.md](01-tokenization.md) <u>Section 2.4</u>）。
- GPT-4、Claude、Qwen 等商業模型的語料**大多不公開**，所以 [01-tokenization.md](01-tokenization.md) <u>Section 2.3</u> 只能從切出來的結果反推。
- 社群曾重建 WebText，稱為 OpenWebText（未查證）。

> 公開語料讓人看得到「餵了什麼」；商業模型通常只能從 tokenizer 留下的痕跡反推。

來源：[C4 / T5 論文](https://arxiv.org/pdf/1910.10683)、[C4 documentation（Dodge et al.）](https://arxiv.org/pdf/2104.08758)、[GPT-2 model card](https://huggingface.co/openai-community/gpt2)、[The Pile](https://arxiv.org/abs/2101.00027v1)、[The Stack / StarCoder 案例](https://book.the-turing-way.org/project-design/data-governance/bigcode-casestudy)、[RefinedWeb](https://proceedings.neurips.cc/paper_files/paper/2023/hash/fa3ed726cc5073b9c31e3e49a807789c-Abstract.html)、[RedPajama](https://arxiv.org/pdf/2411.12372)、[FineWeb](https://huggingfacefw-blogpost-fineweb-v1.static.hf.space/)、[Dolma](https://arxiv.org/abs/2402.00159v1)。
