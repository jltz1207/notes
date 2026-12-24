---
title: Claude Code — 單人用 Skill vs 跨團隊分發需要 Plugin 包裝
aliases: [skill vs plugin]
tags: [claude-code, skills, plugins, decision]
created: 2026-08-07
type: decision
status: draft
prerequisites: [5_plugins/00-concept, decisions/02-skill-vs-claude-md]
related:
  - "[[02-skill-vs-claude-md]]"
  - "[[01-plugin-essentials]]"
  - "[[06-marketplace-and-lifecycle]]"
last_reviewed: 2026-08-06
checked_against_version: null
---

# 單人用 Skill vs 跨團隊分發需要 Plugin 包裝

> [!summary] TL;DR
> - 只有自己用 → 直接放 `.claude/skills/` 或 `~/.claude/skills/`，不需要 plugin。
> - 要出現在不受你控制的其他人機器上、而且會持續更新 → 包成 plugin，透過 marketplace 分發。
> - 團隊共用同一個 repo 時，直接把 skill commit 進 repo 就好，git 本身就是分發機制。

---
## 兩者各自解決什麼問題

單人使用一個 skill,只需要把 `SKILL.md` 放進 `.claude/skills/`(見 `4_skills/01-skill-md-frontmatter.md`)——檔案本身就是完整的單位,你自己的 Claude Code 會直接掃描到它,不需要任何額外的打包、發布、安裝步驟。

跨團隊分發解決的是不同問題:**如何讓其他人的機器上也出現這個 skill**,而且未來你更新它時,其他人也能拿到更新,而不是每個人各自維護一份複製貼上的檔案。這就是 `5_plugins/00-concept.md` 打包機制與 `5_plugins/02-install-step-by-step.md`、`5_plugins/03-auto-update.md` 的安裝/版本管理存在的理由——它們解決的是「分發」跟「同步更新」,不是「這個 skill 能不能用」。

---
## 決策測試

問一句:**這個 skill 只有我自己用,還是需要在你不會親自去改的其他人機器上出現?**

- 只有自己用 → 直接放 `.claude/skills/` 或 `~/.claude/skills/`,不需要 plugin。多包一層 manifest、marketplace 定址只是白費工。
- 需要在別人機器上出現、且未來會持續更新 → 包成 plugin,透過 marketplace 分發,讓「更新一次、大家都拿到」成立。

**結構性原因**:單一 `.claude/skills/` 檔案沒有版本號、沒有安裝來源的概念——它就是你 repo 或 home 目錄裡的一個檔案,git 怎麼同步就怎麼同步(或完全不同步)。Plugin 之所以需要存在,正是因為它補上了 skill 本身沒有的東西:版本化、可安裝、可從外部來源取得——這些對單人使用毫無意義,但對「我要讓不受我控制的其他人機器保持同步」是必要的。

---
## 邊界案例

**團隊共用同一個 repo、透過 git 同步 `.claude/skills/`**:這種情況不需要 plugin——直接把 skill 檔案 commit 進 repo,團隊 clone/pull 就拿到,git 本身就是分發機制,plugin 的 marketplace 定址反而是多餘的間接層。Plugin 真正必要的情境,是分發對象**不是同一個 repo 的協作者**,而是跨 repo、跨團隊、甚至公開分享給不特定對象。

**只是想要版本控制、但分發對象仍是同一個 repo 的人**:同樣傾向直接 commit,而非包成 plugin——版本控制可以用 git 本身的 commit history 達成,不需要 plugin 的版本 pin 機制。

---
## References
- `5_plugins/00-concept.md`、`5_plugins/02-install-step-by-step.md`、`5_plugins/03-auto-update.md`
- `decisions/02-skill-vs-claude-md.md`(同一系列的「這個機制解決什麼問題」比較邏輯)
