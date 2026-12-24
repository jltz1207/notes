---
title: Claude Code — Skill 例子：PDF 填表的完整流程
aliases: [skill example, pdf-form-filling]
tags: [claude-code, skills, example]
created: 2026-08-11
related: ["[[claude-code/4_skills/00-concept]]", "[[02-auto-invocation]]"]
---

# Skill 例子：PDF 填表的完整流程

> [!summary] TL;DR
> - `pdf-forms/` 只有 `SKILL.md` 和兩支 script：`analyze_form.py`（掃出欄位）、`fill_form.py`（填值）。
> - 使用者只說「幫我把這份租約 PDF 填好」，Claude 就：① 依 description 觸發 skill → ② 讀 workflow → ③ 自己跑 `analyze_form.py` → ④ 把資料對上欄位再跑 `fill_form.py`。
> - `analyze_form.py` 這個名字只存在於 `SKILL.md`，從頭到尾沒出現在對話裡，但已經被執行過了。

---
## Structure
```text
pdf-forms/
├── SKILL.md
└── scripts/
    ├── analyze_form.py    # 掃出 PDF 有哪些欄位
    └── fill_form.py       # 把值填進欄位
```

---
## SKILL.md
```markdown
---
name: pdf-form-filling
description: Fills PDF form fields from provided data. Use when the user
  wants to complete, fill in, or populate a PDF form, or mentions filling
  out a PDF.
---

# PDF Form Filling

## Workflow

Step 1: Analyze the form to discover its fields
  Run: python scripts/analyze_form.py input.pdf
  This outputs the list of fillable fields.

Step 2: Match the user's data to those fields, then fill
  Run: python scripts/fill_form.py input.pdf values.json output.pdf
```
注意:analyze_form.py 這個字串,只存在於 SKILL.md 裡,從頭到尾不會出現在你的對話中。

---
## Lifecycle
You Type: `幫我把這份租約 PDF 填好,承租人寫「陳大文」,月租 12000。`

---
###  Claude 背後自動發生的事

**① 觸發 Skill**
你的「填 PDF」意圖匹配到 description 裡的「fill a PDF form」→ 系統把 `SKILL.md` 讀進 context。(這一步你看不到。)

**② 讀到 workflow,發現第一步要先分析**
Claude 讀完 SKILL.md,看到 workflow 開頭寫著「Step 1: 先分析表單,Run: `python scripts/analyze_form.py`」。它理解到:要填欄位,得先知道有哪些欄位。

**③ 自己執行 analyze_form.py**
於是它主動跑:

```bash
python scripts/analyze_form.py 租約.pdf
```

拿到輸出,例如:

```json
{"tenant_name": {...}, "monthly_rent": {...}, "sign_date": {...}}
```

**④ 把你的資料對上欄位,再跑 fill_form.py**
Claude 看到欄位叫 `tenant_name` 和 `monthly_rent`,自動把「陳大文」對到 `tenant_name`、「12000」對到 `monthly_rent`,然後執行第二支腳本產出填好的 PDF。

---
### 你最後看到的畫面
Claude 回你:「已經幫你把租約填好了,承租人陳大文、月租 12000,這是填好的檔案。」

**你全程只講了填表需求,`analyze_form.py` 卻已經被跑過一次了。** 你不知道、也不需要知道它跑過——這正是重點。

---