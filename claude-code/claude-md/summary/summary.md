# Precedence

```
┌─────────────────────────────────────────────┐
│  第 1 層 —— Client 強制執行(確定性)          │
│  permissions.deny → hooks → settings         │
│  Claude 怎麼想完全不影響結果                  │
└─────────────────────────────────────────────┘
                    ▲
                    │  下層無論如何都跨不過來
                    │
┌─────────────────────────────────────────────┐
│  第 2 層 —— Context(機率性)                  │
│  CLAUDE.md、rules、skills、memory            │
│  Claude 讀了之後自己決定                      │
└─────────────────────────────────────────────┘
```

### 第 1 層內部:**deny 先於 ask 與 allow 判斷**,而且任何 scope 的 deny 都生效。

### 第 2 層內部:scope 順序

這層全部串接進 context,由寬到窄排列。排後面的通常較占優勢 —— 但這是傾向不是規則,兩條直接矛盾時 Claude 可能任選一條。

| 順序 | 項目 | 備註 |
|---|---|---|
| 1 | Managed policy CLAUDE.md | 連 `claudeMdExcludes` 都排除不掉 |
| 2 | `~/.claude/CLAUDE.md` | User scope |
| 3 | `~/.claude/rules/*.md` | User rules 排在 project rules 之前 |
| 4 | 祖先目錄 `CLAUDE.md`(walk-up,root → cwd) | |
| 5 | 專案 `./CLAUDE.md` 或 `.claude/CLAUDE.md` | |
| 6 | 專案 `.claude/rules/*.md`(無 `paths`) | 與 `.claude/CLAUDE.md` 同優先權 |
| 7 | `CLAUDE.local.md` | 各層都排在該層 CLAUDE.md 之後 |
| — | auto memory `MEMORY.md` | 每個 session 載入,但不屬於這個串接序列 |
| — | Path-scoped rules、skills、topic files | 這是**時機**問題,不是位階 |