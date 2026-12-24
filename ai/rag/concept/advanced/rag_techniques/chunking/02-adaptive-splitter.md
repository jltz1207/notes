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

- **中文**：字詞間沒有空白，空白分隔符永遠不觸發，最後落到「按字元硬切」。句界是 `。` 而不是 `.`。而且字元數會低估 token 數（見 [01-cjk-basics.md](01-cjk-basics.md) <u>Section 3</u>）。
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

![Adaptive splitter 流程：Document → Content detector（CJK ratio、syntax、AST）→ English 句子 / Chinese CJK 標點 / Markdown 標題層級 / Python AST 邊界 → Chunks + metadata](images/adaptive-splitter-flow.png)

加上「遞迴」之後，用 <u>Section 3</u> 的範例文件（中文說明 + Python code block 的 Markdown）走一遍：

```mermaid
flowchart TD
    D["Markdown 文件<br>標題「認證模組」底下一段中文<br>子標題「範例」底下一個 python code block"] --> DET1{"detect()<br>有 # 標題 → markdown"}
    DET1 -->|"按標題切，標題寫進 metadata"| S1["Section 1<br>h1=認證模組<br>本模組負責使用者登入。…"]
    DET1 --> S2["Section 2<br>h1=認證模組、h2=範例、Code=python<br>def authenticate … def logout …"]
    S1 -->|"遞迴：重新偵測"| DET2{"detect()<br>CJK 比例大於 0.3 → chinese"}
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
