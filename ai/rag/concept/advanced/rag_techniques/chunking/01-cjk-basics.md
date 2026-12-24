---
title: CJK 文字處理基礎（Unicode、UTF-8、script 偵測）
aliases: [CJK basics, Unicode vs UTF-8, CJK script detection]
tags: [rag, chunking, cjk, unicode, tokenizer]
created: 2026-08-17
related:
  - "[[02-adaptive-splitter]]"
---
# CJK 文字處理基礎

> [!summary] TL;DR
> - **Unicode** 是「字元 → 編號（code point）」的對照表；**UTF-8** 是「編號 → bytes」的編碼規則。兩者是不同層。
> - UTF-8 是變長編碼：ASCII 1 byte、拉丁擴充 / 希臘 / 西里爾 / 阿拉伯 / 希伯來 2 bytes、BMP 內的 CJK（含假名、諺文）3 bytes、emoji 與 CJK 擴充 B 區 4 bytes（**實測**）。
> - CJK 和英文對 RAG 最大的差異：**沒有空白分詞**、**句號是全形 `。`**、**每個字的 token 數比英文高很多**。
> - 實測 tokens/字：中文在 `cl100k_base` 約 1.13、`o200k_base` 約 0.72；英文約 0.17（每個 token 約 6 個字元）。
> - Script 偵測靠 Unicode 區段：漢字 `U+4E00–U+9FFF`、平假名 `U+3040–U+309F`、片假名 `U+30A0–U+30FF`、諺文音節 `U+AC00–U+D7A3`。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、tiktoken 0.14.0。
> - 標「實測」的輸出都來自下面的 code，在拋棄式 venv 執行。

---
## 1. Unicode vs UTF-8

### 1.1 為什麼要分清楚

切 chunk、算長度、做語言偵測時，會同時碰到「字元」「code point」「byte」「token」四種單位。把它們混在一起，就會出現「chunk_size=1000 但實際 token 數差很多」這類問題（見 <u>Section 3</u>）。

---
### 1.2 圖解：三個字從字元變成 bytes

用 <u>Section 1.3</u> 實測的三個字對照，同樣兩步，bytes 數不同：

```mermaid
flowchart LR
    subgraph SA["A：ASCII"]
        A1["字元 A"] -->|"Unicode 查表"| A2["U+0041"] -->|"UTF-8"| A3["41<br>1 byte"]
    end
    subgraph SZ["中：BMP 內的 CJK"]
        Z1["字元 中"] -->|"Unicode 查表"| Z2["U+4E2D"] -->|"UTF-8"| Z3["E4 B8 AD<br>3 bytes"]
    end
    subgraph SE["😀：BMP 之外"]
        E1["字元 😀"] -->|"Unicode 查表"| E2["U+1F600"] -->|"UTF-8"| E3["F0 9F 98 80<br>4 bytes"]
    end
```

- 第一步（查表）只給編號，和儲存無關；第二步（UTF-8）才決定佔幾個 byte。
- 之後 tokenizer（BPE）再把 bytes 合併成 token，一個字可能是 1 個或多個 token，見 <u>Section 3</u>。

- **Unicode**：國際通用的字元目錄，給每個字元一個永久編號（code point）。它只是清單，不規定怎麼存成 0/1。
- **UTF-8**：把 code point 轉成 bytes 的規則，變長編碼，ASCII 範圍和舊的 ASCII 完全相容。
- **ASCII**：只有 128 個字元的舊標準，沒有 CJK。

---
### 1.3 實測：code point 和 UTF-8 bytes

```python
import unicodedata

for ch in ["A", "中", "一", "水", "é", "あ", "ア", "한", "😀", "𠀀"]:
    b = ch.encode("utf-8")
    print(f"{ch!r:6} U+{ord(ch):04X}  utf8={b.hex(' ').upper():12} bytes={len(b)}  {unicodedata.name(ch)}")
```

```text
'A'    U+0041  utf8=41           bytes=1  LATIN CAPITAL LETTER A
'中'    U+4E2D  utf8=E4 B8 AD     bytes=3  CJK UNIFIED IDEOGRAPH-4E2D
'一'    U+4E00  utf8=E4 B8 80     bytes=3  CJK UNIFIED IDEOGRAPH-4E00
'水'    U+6C34  utf8=E6 B0 B4     bytes=3  CJK UNIFIED IDEOGRAPH-6C34
'é'    U+00E9  utf8=C3 A9        bytes=2  LATIN SMALL LETTER E WITH ACUTE
'あ'    U+3042  utf8=E3 81 82     bytes=3  HIRAGANA LETTER A
'ア'    U+30A2  utf8=E3 82 A2     bytes=3  KATAKANA LETTER A
'한'    U+D55C  utf8=ED 95 9C     bytes=3  HANGUL SYLLABLE HAN
'😀'    U+1F600  utf8=F0 9F 98 80  bytes=4  GRINNING FACE
'𠀀'    U+20000  utf8=F0 A0 80 80  bytes=4  CJK UNIFIED IDEOGRAPH-20000
```

> [!note] 和原筆記的差異
> 原筆記把「中」寫成 `U+4E00`、UTF-8 `E4 B8 80`。實測那是「一」；「中」是 `U+4E2D`、`E4 B8 AD`。原筆記也寫「CJK 和 emoji 用 3–4 bytes」，更精確的說法是：BMP 內的 CJK 一律 3 bytes，只有擴充區（如 `U+20000`）和 emoji 才是 4 bytes。

| 層 | 標準 | 角色 | `A` | `中` |
| :-- | :-- | :-- | :-- | :-- |
| 舊標準 | ASCII | 128 個字元的表 | `0x41` | 不支援 |
| 目錄 | Unicode | 通用編號系統 | `U+0041` | `U+4E2D` |
| 編碼 | UTF-8 | Unicode 的 byte 實作 | `41`（1 byte） | `E4 B8 AD`（3 bytes） |

---
## 2. 英文和 CJK 的結構差異

### 2.1 這些差異會在哪裡出事

| 特性 | 英文 | CJK | 對 RAG 的影響 |
| :-- | :-- | :-- | :-- |
| 分詞 | 空白分隔（`The quick brown fox`） | 沒有空白（`我喜欢学习人工智能`） | 以空白切的 splitter / BM25 tokenizer 會失效（見 [02-adaptive-splitter.md](02-adaptive-splitter.md)、[hybrid-search/01](../hybrid-search/01-dense-vs-sparse-bm25.md) <u>Section 4</u>） |
| 句尾 | 半形 `.` `!` `?` | 全形 `。` `！` `？` | 英文句子規則找不到句界 |
| 每字資訊量 | 低（字母組成單字） | 高（1–2 個字常常就是一個詞） | 同樣字數，CJK 的 token 數高很多（<u>Section 3</u>） |
| 字元集 | 約 26 個字母 + 重音 / 數字 | 中文常用字上萬；日文混用漢字 + 假名；韓文以諺文為主 | script 偵測要看多個 Unicode 區段（<u>Section 4</u>） |

---
## 3. 實測：tokens per character

### 3.1 為什麼要注意

`RecursiveCharacterTextSplitter` 預設用 `len()` 算長度，也就是**字元數**。但 LLM 的 context 上限和計價都是用 **token**。英文一個 token 約等於好幾個字元，CJK 卻接近一字一 token，所以同一個 `chunk_size` 在兩種語言下代表的 token 數差很多。

---
### 3.2 實測

```python
import tiktoken

zh = "我今天去北京大学图书馆借了三本关于人工智能和机器学习的书，准备下周的期末考试。" * 20
en = ("Today I went to the Peking University library and borrowed three books about artificial "
      "intelligence and machine learning to prepare for next week's final exam. ") * 20
for enc_name in ["cl100k_base", "o200k_base"]:
    enc = tiktoken.get_encoding(enc_name)
    for label, t in [("zh", zh), ("en", en)]:
        n = len(enc.encode(t))
        print(f"{enc_name:12} {label}: chars={len(t):5} tokens={n:5} tokens/char={n/len(t):.2f}")

zh1000 = ("我今天去北京大学图书馆借了三本关于人工智能和机器学习的书，准备下周的期末考试。" * 30)[:1000]
for e in ("cl100k_base", "o200k_base"):
    print(e, len(zh1000), "chars ->", len(tiktoken.get_encoding(e).encode(zh1000)), "tokens")
```

```text
cl100k_base  zh: chars=  780 tokens=  880 tokens/char=1.13
cl100k_base  en: chars= 3220 tokens=  561 tokens/char=0.17
o200k_base   zh: chars=  780 tokens=  561 tokens/char=0.72
o200k_base   en: chars= 3220 tokens=  541 tokens/char=0.17
cl100k_base 1000 chars -> 1127 tokens
o200k_base 1000 chars -> 718 tokens
```

- 同一段意思：中文 780 字、英文 3220 字元。在 `cl100k_base`（GPT-4 / GPT-3.5 的 tokenizer）中文反而比英文多 57% token；在 `o200k_base`（GPT-4o 系列）兩者幾乎一樣。
- 「1000 字的中文 chunk」在 `cl100k_base` 約 1127 tokens，在 `o200k_base` 約 718 tokens。

---
### 3.3 圖解：`chunk_size=1000` 實際是幾個 token

```mermaid
flowchart LR
    C["同一個中文 chunk<br>len() = 1000 字"] -->|"cl100k_base<br>GPT-4 / GPT-3.5"| T1["1127 tokens<br>比 chunk_size 多 13%"]
    C -->|"o200k_base<br>GPT-4o 系列"| T2["718 tokens<br>比 chunk_size 少 28%"]
    E["同一段意思的英文<br>3220 字元"] -->|"cl100k_base"| T3["561 tokens"]
    Z["同一段意思的中文<br>780 字"] -->|"cl100k_base"| T4["880 tokens<br>比英文多 57%"]
```

- 上半：同一個 `chunk_size`，換 tokenizer 就差 400 多個 token。
- 下半：同一段意思，中文字數只有英文的四分之一，token 卻更多（`cl100k_base`）。

> [!note] 和原筆記的差異
> 原筆記寫「1000-character 的 chunk 可能悄悄變成 2000 tokens」。用這兩個 OpenAI tokenizer 實測都沒有到 2 倍（1.13 倍與 0.72 倍）。結論仍然成立：**用字元數控制 CJK chunk 大小不可靠，要用目標模型的 tokenizer 算**；但倍數取決於 tokenizer，不是固定 2 倍。其他廠商的 tokenizer（Claude、Llama、Qwen）這裡**未實測**。

---
## 4. 語言與 script 偵測

### 4.1 偵測的是 script，不只是語言

「這段是不是 CJK」其實是在問「字元落在哪些 Unicode 區段」：

```mermaid
flowchart TD
    T["一段文字"] --> H{"有平假名 / 片假名？<br>U+3040–U+30FF"}
    H -->|"是"| JA["日文<br>東京に行きます<br>日本語と中文（混合也算日文）"]
    H -->|"否"| K{"有諺文音節？<br>U+AC00–U+D7A3"}
    K -->|"是"| KO["韓文<br>서울에 갑니다"]
    K -->|"否"| Z{"漢字比例大於 0.3？<br>U+4E00–U+9FFF"}
    Z -->|"是"| ZH["中文<br>我今天去北京"]
    Z -->|"否"| EN["其他<br>Hello world"]
```

把這個流程寫成函式實測（**實測**）：

```python
import re

def detect(t: str) -> str:
    if re.search(r"[぀-ヿ]", t): return "日文"
    if re.search(r"[가-힣]", t): return "韓文"
    han = len(re.findall(r"[一-鿿]", t))
    return "中文" if han / max(len(t), 1) > 0.3 else "其他"

for s in ["東京に行きます", "서울에 갑니다", "我今天去北京", "Hello world", "日本語と中文"]:
    print(s, "->", detect(s))
```

```text
東京に行きます -> 日文
서울에 갑니다 -> 韓文
我今天去北京 -> 中文
Hello world -> 其他
日本語と中文 -> 日文
```

- 「日本語と中文」只有一個假名「と」，也被判成日文：**順序決定結果**，假名一出現就不再看漢字比例。

- **中文**：主要是 CJK Unified Ideographs `U+4E00–U+9FFF`（罕用字在擴充區，例如 `U+20000` 起的擴充 B 區）。
- **日文**：漢字（Kanji）混用兩套音節文字：平假名 `U+3040–U+309F`、片假名 `U+30A0–U+30FF`。所以日文要先看假名，否則會被誤判成中文。
- **韓文**：偶爾用漢字（Hanja），主要是諺文（Hangul）音節 `U+AC00–U+D7A3`。

這個判斷流程是**推論**出的簡化版；實務上的偵測器（例如 [02-adaptive-splitter.md](02-adaptive-splitter.md) <u>Section 3</u> 的 demo）通常用「CJK 字元比例 > 某個門檻」來決定路由。

---
## Self-Test

1. Unicode 和 UTF-8 各自負責哪一層？
2. 「中」的 code point 和 UTF-8 bytes 是什麼？為什麼 emoji 比它多 1 byte？
3. 為什麼用 `len()` 控制中文 chunk 大小不可靠？實測的倍數是多少？
4. 偵測日文時，為什麼要先看假名、再看漢字？

<details>
<summary>答案</summary>

1. Unicode 給每個字元一個編號（code point）；UTF-8 規定這個編號怎麼存成 bytes。
2. `U+4E2D`，`E4 B8 AD`（3 bytes）。emoji（如 `U+1F600`）在 BMP 之外，UTF-8 要用 4 bytes。
3. `len()` 算字元，模型限制和計價用 token；CJK 每字 token 數遠高於英文。實測中文 1000 字：`cl100k_base` 1127 tokens、`o200k_base` 718 tokens，倍數依 tokenizer 而不同。
4. 日文也用漢字，只看漢字會誤判成中文；假名是日文獨有的。

</details>
