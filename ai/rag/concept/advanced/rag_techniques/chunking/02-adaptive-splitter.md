---
title: Adaptive Splitter（依內容路由的 chunking）
aliases: [adaptive splitter, routed splitting, content-aware chunking]
tags: [rag, chunking, cjk, markdown, good-practice]
created: 2026-08-17
related:
  - "[[01-cjk-basics]]"
  - "[[01-concept]]"
  - "[[01-cross-encoders-and-rerankers]]"
---
# Adaptive Splitter `[Good Practice]`

> [!summary] TL;DR
> - `RecursiveCharacterTextSplitter` 預設的分隔符是 `["\n\n", "\n", " ", ""]`（**實測**），隱含英文假設：中文沒有空白，最後會退化成按字元硬切，把「北京大学」切成兩半。
> - Markdown 要按標題結構切、Python 要按 `def` / `class` 切，否則 chunk 會失去「它在講什麼」。
> - Adaptive splitter 本質上是 **router**：偵測內容 → 選對應的切法。而且是**遞迴**的：格式在文件層級勝出（先按 Markdown 標題切），語言在段落層級勝出（每段再偵測中文 / Python）。
> - 實測陷阱：LangChain 的 `MarkdownHeaderTextSplitter` 會把每一行 `strip()`，**code 縮排會被吃掉**；要保留縮排改用 `ExperimentalMarkdownSyntaxTextSplitter`。
> - 取捨：多撈幾個 chunk 再 rerank，常常可以彌補切得不夠漂亮的 chunk（引自原筆記的經驗說法，未實測）；adaptive 最值得做在「中文 / 程式碼」這種對 naive splitting 特別不友善的語料。

> [!info] 查證
> - 查證日期：2026-10-16；Python 3.14.4、langchain-text-splitters 1.1.3。
> - 標「實測」的輸出來自下面的 code，在拋棄式 venv 執行。

---
## 1. 問題：一個 splitter 不夠用

### 1.1 為什麼要注意

`RecursiveCharacterTextSplitter` 依序嘗試分隔符：段落 → 換行 → 空白 → 單一字元。這套順序對英文很好，對其他內容會出事：

- **中文**：字詞間沒有空白，空白分隔符永遠不觸發，最後落到「按字元硬切」。句界是 `。` 而不是 `.`。而且字元數會低估 token 數（見 [01-cjk-basics.md](01-cjk-basics.md) §3）。
- **Markdown**：意義藏在結構裡。按字元數切，標題和內文會被拆開，留下一個寫著「參數是 X、Y、Z」卻不知道在講哪個 API 的 chunk；code fence 也可能被切一半。
- **Python**：意義單位是 function。從中間切開，函式本體就失去 signature；使用者搜「how do I authenticate」時對不上，因為 `authenticate` 這個字在另一個 chunk。

---
### 1.2 實測：中文被從詞中間切開

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

print(RecursiveCharacterTextSplitter(chunk_size=8)._separators)
t = "我今天去北京大学图书馆"
for n in (5, 6, 7):
    print(n, RecursiveCharacterTextSplitter(chunk_size=n, chunk_overlap=0).split_text(t))

text = "第一句话在这里结束。第二句话讲北京大学图书馆。第三句话很短。"
print(RecursiveCharacterTextSplitter(chunk_size=12, chunk_overlap=0).split_text(text))
```

```text
['\n\n', '\n', ' ', '']
5 ['我今天去北', '京大学图书', '馆']
6 ['我今天去北京', '大学图书馆']
7 ['我今天去北京大', '学图书馆']
['第一句话在这里结束。第二', '句话讲北京大学图书馆。第', '三句话很短。']
```

```mermaid
flowchart TD
    T["我今天去北京大学图书馆（11 字）<br>chunk_size=5"] --> S{"依序找分隔符<br>段落 → 換行 → 空白 → 逐字"}
    S -->|"中文沒有段落、換行、空白<br>只剩逐字切"| C["每滿 5 字切一刀"]
    C --> P1["我今天去北"]
    C --> P2["京大学图书"]
    C --> P3["馆"]
    P1 -.->|"北京被切開"| P2
    P2 -.->|"图书馆被切開"| P3
```

- `chunk_size=5` 和 `7` 都把「北京大学」切斷；`6` 只是剛好切在詞界。
- 句子層級也一樣：chunk 邊界落在「第二 | 句话」中間，完全不看 `。`。

---
## 2. 解法：router + 遞迴

### 2.1 圖解

原筆記的圖（legacy 圖檔）：

![Adaptive splitter 流程：Document → Content detector（CJK ratio、syntax、AST）→ English 句子 / Chinese CJK 標點 / Markdown 標題層級 / Python AST 邊界 → Chunks + metadata](data:image/png;base64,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)

加上「遞迴」之後，用 §3 的範例文件（中文說明 + Python code block 的 Markdown）走一遍：

```mermaid
flowchart TD
    D["Markdown 文件<br>標題「認證模組」底下一段中文<br>子標題「範例」底下一個 python code block"] --> DET1{"detect()<br>有 # 標題 → markdown"}
    DET1 -->|"按標題切，標題寫進 metadata"| S1["Section 1<br>h1=認證模組<br>本模組負責使用者登入。…"]
    DET1 --> S2["Section 2<br>h1=認證模組、h2=範例、Code=python<br>def authenticate … def logout …"]
    S1 -->|"遞迴：重新偵測"| DET2{"detect()<br>CJK 比例 > 0.3 → chinese"}
    S2 -->|"遞迴：重新偵測"| DET3{"detect()<br>Code=python → python"}
    DET2 -->|"按 。！？， 切"| O1["chinese chunk ×1<br>本模組負責使用者登入。…401 錯誤。"]
    DET3 -->|"按 class / def 切"| O2["python chunk<br>def authenticate …"]
    DET3 --> O3["python chunk<br>def logout …"]
```

- 第一層 `detect()` 只看格式（有標題 → markdown）；每個 section 再進第二層 `detect()`，這時才看語言。
- 範例沒走到的路線：純英文段落 → 按段落 / 句子切。

> [!tip] 遞迴是最常被忽略的部分
> 一份含中文說明和 Python code block 的 Markdown 不會只拿到一個標籤。Markdown 策略先做結構切分，每個 leaf section 再被重新偵測，交給中文或 Python 策略。**格式在文件層級勝出，語言在段落層級勝出。**

---
## 3. 實測：最小可跑的 adaptive splitter

### 3.1 code

````python
import re
from langchain_text_splitters import (RecursiveCharacterTextSplitter,
                                      ExperimentalMarkdownSyntaxTextSplitter, Language)

CJK = re.compile(r"[一-鿿぀-ヿ가-힣]")

def detect(text: str, meta: dict) -> str:
    if re.search(r"^#{1,6} ", text, re.M):
        return "markdown"
    if meta.get("Code") == "python" or re.search(r"^(def|class) \w+", text, re.M):
        return "python"
    ratio = len(CJK.findall(text)) / max(len(text.strip()), 1)
    return "chinese" if ratio > 0.3 else "english"

splitters = {
    "chinese": RecursiveCharacterTextSplitter(
        chunk_size=40, chunk_overlap=0,
        separators=["\n\n", "\n", "。", "！", "？", "，", ""], keep_separator="end"),
    "python": RecursiveCharacterTextSplitter.from_language(Language.PYTHON, chunk_size=100, chunk_overlap=0),
    "english": RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=0),
}
md = ExperimentalMarkdownSyntaxTextSplitter(headers_to_split_on=[("#", "h1"), ("##", "h2")])

def split(text: str, meta: dict | None = None) -> list[tuple[str, dict, str]]:
    meta = meta or {}
    kind = detect(text, meta)
    if kind == "markdown":
        out = []
        for sec in md.split_text(text):                      # 文件層級：格式勝出
            out += split(sec.page_content, {**meta, **sec.metadata})  # 段落層級：語言勝出
        return out
    if kind == "python":
        text = re.sub(r"^```\w*\n|\n?```\s*$", "", text)  # 拿掉 fence 那兩行
    return [(kind, meta, c) for c in splitters[kind].split_text(text)]

doc = """# 認證模組
本模組負責使用者登入。所有請求都必須先通過驗證，否則會回傳 401 錯誤。

## 範例
```python
def authenticate(user, password):
    token = issue_token(user)
    return token

def logout(user):
    revoke(user)
```
"""
for kind, meta, chunk in split(doc):
    print(f"[{kind}] {meta}\n{chunk}\n")
````

---
### 3.2 輸出

```text
[chinese] {'h1': '認證模組'}
本模組負責使用者登入。所有請求都必須先通過驗證，否則會回傳 401 錯誤。

[python] {'Code': 'python', 'h1': '認證模組', 'h2': '範例'}
def authenticate(user, password):
    token = issue_token(user)
    return token

[python] {'Code': 'python', 'h1': '認證模組', 'h2': '範例'}
def logout(user):
    revoke(user)
```

- 中文段落和 code block 被分到不同策略；標題進了 metadata，所以 `logout` 那個 chunk 仍然知道自己屬於「認證模組 > 範例」。
- `Language.PYTHON` 的分隔符開頭是 `['\nclass ', '\ndef ', '\n\tdef ', '\n\n']`（**實測**），所以會優先在 function 邊界切。
- 調參過程的負面結果：`chunk_size=80` 時 `authenticate`（85 字元）放不下，`return token` 被切到下一個 chunk。**AST 邊界只是「優先」切點，chunk_size 太小一樣會切進函式裡。**

---
### 3.3 限制：`MarkdownHeaderTextSplitter` 會吃掉縮排

> [!warning] code 縮排會靜默消失
> 一開始用 `MarkdownHeaderTextSplitter`，輸出的 code 變成：
> ```text
> def authenticate(user, password):
> token = issue_token(user)
> return token
> ```
> 原因是它的原始碼對每一行做 `stripped_line = line.strip()`（`langchain_text_splitters/markdown.py`），連 code fence 裡的行也一樣。對 Python 來說縮排就是語法，這等於破壞了 code。改用 `ExperimentalMarkdownSyntaxTextSplitter` 後縮排保留，而且會多一個 `Code: python` 的 metadata，可以直接拿來路由。

---
## 4. 取捨與判斷

### 4.1 什麼時候值得做

```mermaid
flowchart TD
    Q{"語料對 naive splitting 不友善？<br>（中文、程式碼、結構化 Markdown）"} -->|"否"| S["固定大小 + overlap 就好"]
    Q -->|"是"| B{"檢索預算緊？<br>（只能取很少 chunk）"}
    B -->|"否"| R["先試：多撈 chunk + rerank"]
    B -->|"是"| A["做 adaptive splitter"]
    R -->|"量測後仍不夠"| A
```

以下三點來自原筆記，是經驗判斷，**未實測**：

1. **報酬遞減**：撈 30 個普通 chunk 再 rerank，效果常和撈 5 個切得完美的 chunk 差不多，工程成本低很多。精緻 chunking 最有用的時候，是檢索預算很緊、或文件本身對 naive splitting 很不友善（中文、程式碼正是這種）。
2. **Semantic chunking 被高估**：用 embedding 偵測主題轉換聽起來比結構切分聰明，但原筆記提到公開比較的增益相對成本不大。建議把它當成結構切分**之上**的可選層，不是替代品：先做好語法策略，量測後再決定要不要加。
3. **和 ChatGPT 比較時要看對層級**：直接貼文字進 ChatGPT / Claude 時沒有 chunking，內容直接進 context window。只有在「上傳檔案 → 建索引 → 每次 query 撈片段」的 retrieval 層才有 chunking。通用產品收到的是履歷、法律 PDF、CSV、小說、程式碼混在一起，所以用大致固定的 token window + overlap，目標是「永遠不會太差」而非「對你最好」。Adaptive 是**你了解自己語料時**才能做的事；原筆記提到 Cursor、Copilot 這類 code 工具用 AST-aware chunking（**未查證**）。

---
## Self-Test

1. `RecursiveCharacterTextSplitter` 的預設分隔符是什麼？為什麼對中文無效？
2. 「格式在文件層級勝出，語言在段落層級勝出」具體是指什麼流程？
3. 為什麼 Markdown 標題要寫進 metadata，而不是丟掉？
4. 用 LangChain 切含 Python code 的 Markdown 時，哪個 splitter 會破壞縮排？該換成哪個？
5. `Language.PYTHON` 的 splitter 能保證不切進函式裡嗎？

<details>
<summary>答案</summary>

1. `["\n\n", "\n", " ", ""]`。中文沒有空白，最後落到 `""`（按字元硬切），會切斷詞語，也不看 `。`。
2. 先用 Markdown 策略按標題切成 sections，再對每個 leaf section 重新偵測語言 / 格式，交給中文、Python 或英文策略。
3. 切開後的 chunk 才知道自己屬於哪個主題（例如「認證模組 > 範例」），否則像「參數是 X、Y、Z」這種 chunk 會失去上下文。
4. `MarkdownHeaderTextSplitter` 會對每行 `strip()`；換成 `ExperimentalMarkdownSyntaxTextSplitter`。
5. 不能。`class` / `def` 只是優先切點；chunk_size 比函式小時一樣會切進去（實測 `chunk_size=80` 時 `return token` 被切走）。

</details>
