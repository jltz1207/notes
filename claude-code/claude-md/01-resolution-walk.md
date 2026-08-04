# 01 · The Resolution Walk（目錄樹搜尋）

> **Source:** https://code.claude.com/docs/en/memory
> **Checked:** 2026-08-04
> **Prereq:** `00-mental-model.md`

---

## 演算法

Session 啟動時，Claude Code 從你的 current working directory（cwd）**沿目錄樹往上走**，逐層
檢查每個目錄底下有沒有 `CLAUDE.md` 和 `CLAUDE.local.md`。找到的全部在 **launch 當下完整載入**。
至於 cwd **底下**子目錄裡的檔案則不同 — 要等 Claude 真的去讀那個子目錄裡的檔案時才載入。

所以 cwd 是分水嶺：**往上 eager（急切載入），往下 lazy（延遲載入）**。

---

## 順序（Ordering）

兩條排序規則，會互相疊加：

**1. 跨目錄 — 由 root 往下。**
內容順序是從 filesystem root 一路排到你的 working directory。**越靠近啟動位置的檔案，越晚
被讀到。**

**2. 同一目錄內 — `.local` 排最後。**
同一層的 `CLAUDE.local.md` 會接在 `CLAUDE.md` 之後，所以你的個人筆記是該層最後被讀到的東西。

### 實例演練

從 `foo/bar/` 啟動，兩層都有檔案：

```
foo/
├── CLAUDE.md            ← 第 1
├── CLAUDE.local.md      ← 第 2
└── bar/
    ├── CLAUDE.md        ← 第 3
    └── CLAUDE.local.md  ← 第 4（你在這裡啟動）
```

Context 內的順序即為：`foo/CLAUDE.md`、`foo/CLAUDE.local.md`、`foo/bar/CLAUDE.md`、
`foo/bar/CLAUDE.local.md`。

現在改從 `foo/` 啟動。`bar/` 位於 cwd 之下，所以它那兩個檔案**在 launch 時完全不會載入**，
要等 Claude 讀到 `bar/` 裡面的東西才會進來。同一個 repo、同一批檔案，啟動 context 卻完全不同。

> 這是整個 walk 機制最令人意外的後果：**你在哪個目錄下敲 `claude`，會改變 Claude 知道什麼。**
> 在 monorepo 裡，這個效應一點都不細微。

---

## 為什麼「越晚 = 越強」是個陷阱

很容易把這個順序讀成 precedence：把重要規則放最深就會贏。**請抗拒這個想法。** 依 `00`，所有
檔案都是 concatenate 進去的，「最後讀到」只是 soft weighting。兩個後果：

- 靠位置取勝的規則設計非常脆弱 — 別人換個目錄啟動就失效。
- 解衝突的穩健做法是**把矛盾刪掉**，而不是把它搬家。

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

## 一個值得知道的細節

CLAUDE.md 裡的 block-level HTML comment 會在**注入前被剝除**：

```markdown
<!-- maintainer note: this section is owned by the platform team -->
```

**不消耗任何 context token。** Code block 內的註解則會保留；用 Read tool 直接開檔時全部可見。
拿來寫給「人類維護者」看、而非寫給 Claude 看的備註很好用。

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

接著開三個 session，每次都記錄 `/context` → **Memory files**：

| 啟動位置 | Memory files 應出現 |
| --- | --- |
| `/tmp/walk-lab` | 只有 ROOT + ROOT-LOCAL |
| `/tmp/walk-lab/mid` | ROOT、ROOT-LOCAL、MID |
| `/tmp/walk-lab/mid/leaf` | 四個全部 |

然後在 `/tmp/walk-lab` 下，請 Claude 讀 `mid/leaf/some-file.py`，再跑一次 `/context`。看著
LEAF 在 session 中途冒出來 — 這就是親眼看到 eager / lazy 的分界。

**加碼實驗：** 這三個檔案的縮排規則是**故意互相矛盾**的。從不同 cwd 各請 Claude 寫一個
function，看結果。你要觀察的是**不穩定性**，而不是找出誰贏 — 這正好印證 `00`。

---

## Next

`02-scopes-and-locations.md` — 這個 walk 到底在找哪些位置。
