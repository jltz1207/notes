---
title: CLAUDE.md 01 — The Resolution Walk（目錄樹搜尋）
aliases: [walk-up, eager loading, lazy loading, CLAUDE.md loading order]
tags: [claude-code, claude-md, context]
created: 2026-08-05
related:
  - "[[02-scopes-and-locations]]"
  - "[[06-when-to-load]]"
source: https://code.claude.com/docs/en/memory
---

# 01 · The Resolution Walk（目錄樹搜尋）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `00-basic.md`

> [!summary] TL;DR
> - **Eager**：cwd 以上（含 cwd）每層的 `CLAUDE.md` / `CLAUDE.local.md` 啟動時全讀；walk-up 只走主幹，不橫移到旁支。`~/.claude/CLAUDE.md`、user rules、managed policy、`MEMORY.md` 是 fixed location，也在啟動時載入。
> - **Lazy**：cwd 以下子目錄的 `CLAUDE.md` 要等 Claude 讀到該目錄的檔案才載入；path-scoped rules、memory topic files、skills 也是 lazy。
> - **順序**：從 root 串接到 cwd，同一層 `CLAUDE.md` 在前、`CLAUDE.local.md` 在後。排在後面只是 soft weighting，不是 override；解衝突要刪掉矛盾，不是搬位置。
> - `settings.json`、hooks、agents、commands 不進 context，只有 user 與專案根兩個 scope，中間層不會被 traverse。
> - `--add-dir` 預設不載入該目錄的 CLAUDE.md，要設 `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1`；block-level HTML comment 注入前會被剝除，不耗 token。

**本篇地圖**（兩個機制，各自獨立回答不同問題）：
- **Part 1 · Loading Mode** — 啟動時到底要不要讀這個檔案？（Eager / Lazy）
- **Part 2 · Ordering** — 讀進來的檔案，要按什麼順序塞給 LLM？
- 另外兩個獨立小主題：`--add-dir` 載入範圍、HTML comment 剝除細節
- 結尾：Verify 動手驗證

---
## 總覽：兩大機制一覽表

| 機制 | 解決的問題 | 運作邏輯 |
| --- | --- | --- |
| **Loading Mode**<br>(Eager / Lazy) | **篩選（Filter）**<br>啟動時到底要讀取哪些檔案？ | • **cwd 以上（含 cwd）：** **Eager**，啟動當下全讀。<br>• **cwd 以下：** **Lazy**，摸到子目錄才讀。 |
| **Ordering**<br>(Root $\rightarrow$ cwd) | **排版（Sort）**<br>讀進來的檔案，要按什麼順序塞給 LLM？ | • **跨目錄：** 從最外層 (Root) 排到最內層 (cwd)。<br>• **同目錄：** Standard 排前，`.local` 排後。 |

---
## Part 1 · Loading Mode（兩種載入模式）

- Eager / Lazy 講的是**何時**載入。
- 至於**如何找到**檔案，有兩條獨立的路徑：<br>
walk-up（沿 cwd 往上爬）與 fixed location（寫死的位置）。兩者都是 eager。

---
### cwd 是什麼

* `cwd` (Current Working Directory) 就是你目前在 Terminal（終端機）打開並執行 Claude Code 的那一個資料夾。
```text
如果你在 VS Code 打開了 /Users/alex/projects/my-app 這個資料夾：
cwd 就會是： /Users/alex/projects/my-app
```

---
### Eager Loading（急切載入 / 啟動時就載入）

> #### `(A) Walk-up` —— 方向：往上走（祖先資料夾），包含 cwd 本身

* Session 啟動時，Claude Code 從 `cwd` 出發，逐層往上找。
* 每一層檢查 `CLAUDE.md` 與 `CLAUDE.local.md`，找到就在**啟動的瞬間完整讀取**進 context。
* 專案層也可放在 `./.claude/CLAUDE.md` 或 `.claude/rules/*.md`（無 `paths` frontmatter 者）。
* **順序**：所有檔案是「串接」而非互相覆蓋。由 filesystem root 往下排到 cwd，
  所以越接近啟動位置的指令排越後。同一層內 `CLAUDE.local.md` 排在 `CLAUDE.md` 之後。

##### 只走主幹，不會橫移到旁支

```text
/ (filesystem root)
└── Users/
    ├── bob/                    <-- 旁支（Side branch）！不在主幹上
    │   └── CLAUDE.md               ← 不會載入
    └── alex/                   <-- 你的帳號資料夾
        ├── CLAUDE.md               ← 會載入（在主幹上）
        └── projects/
            └── my-app/         <-- 【cwd】啟動位置
                └── CLAUDE.md       ← 會載入
```

* 只沿著 my-app → projects → alex → Users → / 直線往上爬。
* 爬到 `/Users` 時不會「平行橫移」去掃描旁邊的 `bob/`。
* 註：一般行為是往上爬到（但不含）filesystem root `/` 本身。

> #### `(B) Fixed location` —— 不靠 walk-up，位置寫死

無論 cwd 在哪，這些都會在啟動時載入：

| 路徑 | Scope |
|---|---|
| `~/.claude/CLAUDE.md` | User instructions（個人偏好，跨所有專案） |
| `~/.claude/rules/*.md` | User rules，排在 project rules 之前 |
| Managed policy CLAUDE.md（如 `C:\Program Files\ClaudeCode\CLAUDE.md`） | 組織層，無法被個人設定排除 |
| auto memory `MEMORY.md` | 首 200 行或 25KB，以先到者為準 |

> ⚠️ 注意 `~/.claude/` **不在** walk-up 的主幹上（它是 `alex/` 的子目錄，不是 root）。
> 它會載入純粹因為官方定義它是 user scope 的固定位置。
>
> - 個人 global config 應該放 `~/.claude/CLAUDE.md`, <br> **不要**放 `/Users/alex/CLAUDE.md`。
> 後者雖然也會載入（因為多數專案都在 home 之下，被 walk-up 掃到），但那是「不小心
> 滲進每個 session」而非設計意圖 —— 在 `/context` 裡看到來路不明的 memory file 通常就是它。

**載入順序（由寬到窄）**：Managed policy → User → Project → Local

##### `~` 展開成什麼

`~` 是 shell/OS 慣例的「home directory」簡寫，不是 Claude Code 自己定義的東西。

| 平台 | `~` 展開成 | 決定它的來源 |
|---|---|---|
| Windows | `C:\Users\jthlee` | `%USERPROFILE%` 環境變數 |
| macOS | `/Users/jthlee` | `$HOME` |
| Linux / WSL | `/home/jthlee` | `$HOME` |

---
### Lazy Loading（延遲載入 / 用到才載入）

* **方向：往下走（子資料夾），或條件觸發**
* 放在 `cwd` 底下子資料夾的 `CLAUDE.md` / `CLAUDE.local.md`，啟動時**不會**主動讀取。
* 只有當 Claude Code 後續**真正讀取該子資料夾裡的檔案時**，才順帶載入該目錄的 `CLAUDE.md`。
* 同屬 lazy 的還有：
  * 帶 `paths` frontmatter 的 path-scoped rules（讀到符合 glob 的檔案時才觸發）
  * auto memory 的 topic files（`debugging.md` 等），Claude 需要時才自行讀取
  * Skills（被呼叫或 Claude 判斷相關時才載入）

* ⚠️ `/compact` 之後：專案根目錄的 `CLAUDE.md` 會重新注入，但巢狀子目錄的**不會**，
  要等下次讀到該目錄的檔案才重新載入。

---
### 不屬於這兩種模式

`settings.json`、hooks、agents、commands 不是「載入 context」，而是啟動時 merge 的
**設定**，由 client 執行、不消耗 token。它們只有 user (`~/.claude/`) 與專案根目錄
(`./.claude/`) 兩個 scope，中間各層的 `.claude/settings.json` **不會**被 traverse。
（monorepo 常見伏位。）

---
## Part 2 · Ordering（排序邏輯）

### 兩條規則

**1. 跨目錄 — 跨目錄「由上往下」（從 Root 到 cwd）** <br>
內容順序是從 filesystem root 一路排到你的 working directory。**越靠近啟動位置的檔案，越晚
被讀到。**

**2. 同一目錄內 — 同一層裏，(1) CLAUDE.md → (2) CLAUDE.local.md** <br>
`.local` 排最後。

---
### 實例演練

從 `foo/bar/` 啟動，兩層都有檔案：

```text
foo/
├── CLAUDE.md            ← 第 1
├── CLAUDE.local.md      ← 第 2
└── bar/
    ├── CLAUDE.md        ← 第 3
    └── CLAUDE.local.md  ← 第 4（你在這裡啟動）
```

Context 內的順序即為：`foo/CLAUDE.md`、`foo/CLAUDE.local.md`、`foo/bar/CLAUDE.md`、
`foo/bar/CLAUDE.local.md`。

**現在改從 `foo/` 啟動。**`bar/` 位於 cwd 之下，所以它那兩個檔案**在 launch 時完全不會載入**，
要等 Claude 讀到 `bar/` 裡面的東西才會進來。同一個 repo、同一批檔案，啟動 context 卻完全不同。

#### 範例：啟動時逐層檢查資料夾

Session 啟動時，它會依序檢查以下每一個資料夾裡有沒有 `CLAUDE.md` 或 `CLAUDE.local.md`：

1. `/` *(filesystem root)*
2. `/Users`
3. `/Users/alex` *(通常是你的 User Home Directory)*
4. `/Users/alex/Desktop`
5. `/Users/alex/Desktop/my-project` *(專案 Root)*
6. `/Users/alex/Desktop/my-project/app` *(你的 cwd)*

---
### Soft Weighting 陷阱

```text
很多人會直覺認為：「如果上層寫了 Indent = 2，但我子目錄想要 Indent = 4，那我只要在子目錄的 CLAUDE.md 寫 Indent = 4 排在後面，LLM 就會聽子目錄的了。」
```

很容易把這個順序讀成 precedence：把重要規則放最後就會贏。**請抗拒這個想法。** 依 `00`，所有
檔案都是 concatenate 進去的，「最後讀到」只是 soft weighting。兩個後果：

- 靠位置取勝的規則設計非常脆弱 — 別人換個目錄啟動就失效。
- 解衝突的穩健做法是**把矛盾刪掉**，而不是把它搬家。

#### 什麼是 Soft Weighting

LLM 不是硬性的程式編譯器，它處理文字使用的是 注意力機制（Attention System）。

- `寫在越後面的文字，對 LLM 來說只是「**注意力權重稍微高一點**（Soft Weighting）」。`
- 它並沒有把前面的設定刪除。 兩個矛盾的指令（Indent = 2 和 Indent = 4）依然同時存在於 Context 裡面。
- 當 LLM 看到前後互相矛盾的指令時，它可能會困惑、隨機抽樣，或者偶爾聽前者的、偶爾聽後者的。

---
## 從目錄樹之外載入

`--add-dir` 可以讓 Claude 存取 working directory 以外的目錄，但**預設不會**載入那些目錄的
CLAUDE.md。要一併載入：

```bash
CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1 claude --add-dir ../shared-config
```

這會從該額外目錄載入 `CLAUDE.md`、`.claude/CLAUDE.md`、`.claude/rules/*.md` 與
`CLAUDE.local.md`。若你在 `--setting-sources` 中排除了 `local`，則 `CLAUDE.local.md` 會被略過。

---
## 一個值得知道的細節：HTML 註解會被剝除

CLAUDE.md 裡的 **block-level HTML comment** 會在**注入前被剝除**：

```markdown
<!-- maintainer note: this section is owned by the platform team -->
```

- **不消耗任何 context token。** Code block 內的註解則會保留；用 Read tool 直接開檔時全部可見
- 拿來寫給「人類維護者」看、而非寫給 Claude 看的備註很好用

---
## Verify（動手驗證）

建一棵拋棄式目錄樹 — 這是**整個資料夾共用的實驗場**，`03`、`04`、`06` 都會沿用。

```bash
mkdir -p /tmp/walk-lab/mid/leaf && cd /tmp/walk-lab
echo '# ROOT: prefer tabs'            > CLAUDE.md
echo '# ROOT-LOCAL: my sandbox URL'   > CLAUDE.local.md
echo '# MID: prefer 4 spaces'         > mid/CLAUDE.md
echo '# LEAF: prefer 2 spaces'        > mid/leaf/CLAUDE.md
```
- see usage diff in memory context

- - ![/context 的輸出：共用 35.8k / 967k tokens（4%），箭頭標示 Memory files 有 2 個檔案、共 2.7k tokens](images/1785917663903.png)

- get loaded claude.md

- - ![問 Claude「which claude.md did you load?」，回答載入了兩個：user 層的 ~/.claude/CLAUDE.md 和專案根目錄的 notes/CLAUDE.md](images/1785917642162.png)

接著開三個 session，每次都記錄 `/context` → **Memory files**：

| 啟動位置 | Memory files 應出現 |
| --- | --- |
| `/tmp/walk-lab` | 只有 ROOT + ROOT-LOCAL |
| `/tmp/walk-lab/mid` | ROOT、ROOT-LOCAL、MID |
| `/tmp/walk-lab/mid/leaf` | 四個全部 |

然後在 `/tmp/walk-lab` 下，請 Claude 讀 `mid/leaf/some-file.py`，再跑一次 `/context`。看著
LEAF 在 session 中途冒出來 — 這就是親眼看到 eager / lazy 的分界。
