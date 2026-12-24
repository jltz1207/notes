---
title: Claude Code — Plan Mode 的 prompt 寫法
aliases: [plan mode prompting]
tags: [claude-code, workflow, plan-mode, prompt]
created: 2026-08-04
related: ["[[claude-code/8_plan-mode/00-concept]]", "[[01-prompt-engineering-fundamentals]]"]
---

# Plan Mode Prompting

> [!summary] TL;DR
> - 大型重構先用 plan mode：讓變更在架構上一致，並把開發者留在決策環節（human-in-the-loop）。
> - plan mode 產出的 PRD 可以存成 `PRD.md`，當作跨 session 的持久 context。
> - Boris Cherny 約 80% 的 session 會先用 plan mode；超過單一檔案的任務建議「先計畫，後建構」。

---
## 1. 為什麼要用 Plan Mode

- 涉及數十個檔案的大型重構，plan mode 能確保變更在架構上統一，而不是全面崩壞。
- plan mode 把開發者保留在決策環節中（human-in-the-loop），讓自主權可控。
- plan mode 產出的 PRD（產品需求文件）可以存在 `PRD.md`。
    - 當作跨 session 的持久 context
    - 讓後續的 Claude agent 能快速理解目前的開發目標

> **專業建議**：根據 Claude Code 負責人 Boris Cherny 的經驗，他約在 **80% 的 session** 中都會先用 plan mode。
> 任何超過單一檔案修改的任務，建議始終採取「先計畫，後建構」的節奏。

---
## 2. 例子：AI Hook Lab 的 prompt

```text
我要做一个真实可用的AI文案网页App,叫AI Hook Lab。

功能:用户输入一个主题,选择平台和内容类型,AI一次生成10个不同风格的爆款开头hook。每个结果包含:
hook文案、风格标签、点击欲评分、推荐理由。

技术要求:
- Next.js + TypeScript + Tailwind CSS
-用 API route 调用大模型
-API key 放在.env.local,不能暴露到前端
-不做登录,不做数据库
-历史记录保存到 localStorage

页面功能:
1.输入主题
2.选择平台:小红、抖音、B站、YouTube、X
3.选择内容类型:视频、图文、产品广告、教程、观点帖
4.生成10个hook
5.支持复制、收藏、查看历史
6.没有API key时显示清楚错误提示
7.UI要现代、高级、桌面和手机都好看

请先使用 Superpowers的brainstorming流程,只做产品和技术方案梳理,不要写代码,不要创建文件
```

- 最後一行是關鍵：明確要求「只做方案梳理，不要寫程式碼、不要建立檔案」，等於手動把 Claude 留在規劃階段。
