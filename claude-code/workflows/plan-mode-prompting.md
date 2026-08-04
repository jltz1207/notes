# Plan Mode Prompting

## Prompt for Plan Mode

### Importance of Plan Mode

- 對於涉及數十個檔案的大型重構，計畫模式能確保變更在架構上是統一的，而非全域性崩潰
- 計畫模式將開發者保留在決策環節中（Human-in-the-loop），確保自主權是可控的
- 計畫模式產出的 PRD（產品需求文件）可以存放在 `PRD.md` 中，作為跨會話的持久上下文，讓後續的 Claude 代理人能快速理解目前的開發目標

**專業建議**：根據 Claude Code 負責人 Boris Cherny 的經驗，他約在 **80% 的會話中**都會先使用計畫模式。對於任何超過單一檔案修改的任務，建議始終採取「先計畫，後構建」的節奏。

### Example Prompt: AI Hook Lab

```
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
