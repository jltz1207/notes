---
title: 在其他裝置存取 vault 的方法
aliases: [remote access methods, Obsidian Git]
tags:
  - obsidian
  - workflow
created: 2026-11-28
related: ["[[claude-code/11_remote-control/concept]]"]
---
## TL;DR

- 臨時看一篇（remote control 中）：叫 Claude 用 **SendUserFile** 傳檔，或發佈成 **Artifact**。
- 長期在手機看 render 好的筆記：**Obsidian Sync**（付費，最穩），或 **Obsidian Git plugin**（免費）。
- Obsidian Sync 監看 vault 資料夾：Claude Code 改的檔案也會同步，但**筆電的 Obsidian 要開著**，而且 `.git` 不同步（見 <u>Section 3.1</u>）。
- **OneDrive / Google Drive**：電腦端同步方便，但手機 Obsidian 讀不到（Android 要第三方 app，iOS 不行），而且會連 `.git` 一起同步。Drive 筆電端接近即時上傳，延遲在手機端（見 <u>Section 4.1</u>）。

> [!note] 查證
> 全篇為對話整理，**未實測**；價格與限制依 Claude 所知，以官網為準。

---
## 1. 臨時存取（Remote Control 中）

| 方法 | 怎麼做 | 適合 |
|---|---|---|
| SendUserFile | 叫 Claude「把 X 檔傳給我」 | 看單一檔案 |
| 貼在對話 | 叫 Claude 貼某個 Section | 短內容 |
| Artifact | Claude 發佈成 private 的 claude.ai 頁面，任何裝置登入可看 | 反覆看、要分享 |
| Push 到 GitHub | commit 後**自己** `git push`（hook 不讓 Claude push），用 GitHub app 看 | 已經要 push 的改動 |

---
## 2. 長期同步方案比較

| 方式 | 手機 Obsidian | 和 git 並存 | 費用 |
|---|---|---|---|
| **Obsidian Sync** | ✅ iOS / Android | ✅ 不同步 `.git` | 付費 |
| **Obsidian Git plugin** | ✅ 直接 pull GitHub repo | ✅ 本來就是 git | 免費，手機上較慢、易出錯 |
| **OneDrive** | ⚠️ Android 需 FolderSync / Autosync；iOS 不行 | ⚠️ `.git` 會被同步 | 免費額度內免費 |
| **Google Drive** | ⚠️ 同上 | ⚠️ 同上 | 免費額度內免費 |

- 只用 OneDrive / Drive 的手機 app 打開 `.md`：**純文字**，mermaid、callout、base64 圖片都不會 render。

---
## 3. Obsidian Sync 重點

### 3.1 原理：Claude Code 改了 note，手機怎麼看到？

例子：Claude Code 在筆電新增了 `git/basic-concept/03-sourcetree-to-git-cmd.md`。

```mermaid
sequenceDiagram
    participant CC as Claude Code 筆電
    participant OD as Obsidian 筆電
    participant S as Sync 伺服器
    participant OM as Obsidian 手機
    CC->>OD: 寫入 03-sourcetree-to-git-cmd.md
    OD->>S: 偵測到檔案變動，加密後上傳
    S->>OM: 通知有新版本
    OM->>OM: 下載、解密，寫進手機本機 vault
```

- **Sync 只看資料夾裡的檔案**：Obsidian 監看 vault 資料夾，有檔案新增、修改、刪除就上傳。所以不是在 Obsidian 裡改的也會同步，Claude Code、VS Code、`git pull` 改的都算。
- **伺服器存的是加密後的檔案和版本紀錄**，不是 git commit；手機拿到的是一份普通的資料夾副本。

> [!warning] 筆電的 Obsidian 要開著
> Sync 是 Obsidian app 裡的 plugin，不是背景服務（推論，未實測）。Claude Code 改完檔，如果筆電沒開 Obsidian，改動會等到下次打開 Obsidian 才上傳。

<br/>

> **哪些會同步、哪些不會**（以這個 vault 為例）：
>
> | 檔案 | 同步？ | 原因 |
> |---|---|---|
> | `git/basic-concept/*.md` | ✅ | 一般 note |
> | `CLAUDE.md` | ✅ | 一般檔案，手機上也看得到 |
> | `.git/` | ❌ | 點開頭的資料夾不同步 |
> | `.claude/`（若有） | ❌ | 同上 |
> | `.obsidian/` | 可選 | Sync 設定裡勾選 |
>
> 所以 **git 歷史只留在筆電**：手機看得到最新的檔案，但看不到 commit。

<br/>

> **反方向：在手機改了 note**：
> 1. 手機 Obsidian 上傳 → 筆電 Obsidian 下載，覆寫本機檔案
> 2. 筆電上 `git status` 會出現 ` M` 那個檔案（推論：對 git 來說就是有人改了工作目錄的檔案）
> 3. Claude Code 下次讀檔就看到手機上的改動；要不要 commit 照常由你決定
>
> 如果 Claude Code 和手機**同時**改了同一個 `.md`，Sync 會嘗試合併兩邊的改動；合併不了的部分可能需要你手動整理（未實測）。

---
### 3.2 設定與特性

設定：
1. 電腦：Settings → Core plugins → 開 **Sync** → 登入 → **Create remote vault**
2. 手機：建一個**空的** vault → 開 Sync → 連同一個 remote vault

特性：
- 可選 **end-to-end encryption**：密碼自己設，忘了救不回
- 同一檔案兩邊都改會嘗試合併；每個檔案有 **version history**
- 不同步 `.git` 等點開頭的資料夾，git 照常在電腦用

---
### 3.3 價格

| 方案 | 約月費（年繳） | 容量 | 單檔上限 | 版本保留 |
|---|---|---|---|---|
| Standard | ~US$4 | 1 GB | 5 MB | 1 個月 |
| Plus | ~US$8 | 10 GB | 200 MB | 12 個月 |

> [!warning] base64 圖片會讓單檔變大
> 截圖多的 note 可能超過 Standard 的 5 MB 單檔上限，超過的檔案不會同步。

---
## 4. 用 OneDrive / Google Drive 時的注意事項

設定：
- **OneDrive**：把 vault 搬進 `C:\Users\user\OneDrive\`，或開 Documents 資料夾備份（目前 vault 在 `C:\Users\user\Documents\`，看起來**還沒**在 OneDrive 裡）
- **Google Drive**：Drive for desktop → Preferences → My Computer → Add folder，或把 vault 放進 `G:\My Drive\`

> [!warning] 兩個風險
> - **`.git` 被同步**：大量小檔案同步中途或多台同時改，可能弄壞 repo 或產生衝突副本
> - **Files On-Demand**（OneDrive）：只留雲端佔位檔時，git / Obsidian 會讀不到，vault 要設 **Always keep on this device**

- **不要混用**：同一個資料夾不要同時用 Obsidian Sync 和 OneDrive / Drive。

---
### 4.1 Google Drive 會即時上傳嗎？

例子：Claude Code 在筆電寫入 `03-sourcetree-to-git-cmd.md`（未實測）。

- **筆電 → Drive：接近即時**
    - Drive for desktop 是開機自動啟動的背景程式，監看同步資料夾，通常幾秒到幾分鐘內上傳
    - **不用開 Obsidian**，這點和 Obsidian Sync 不同（見 <u>Section 3.1</u>）
- **Drive → 手機：延遲卡在這段**

| 手機上怎麼看 | 什麼時候看到新版本 |
|---|---|
| Google Drive app | 打開或下拉更新時，但只有純文字 |
| Android：Autosync → Obsidian | 依 Autosync 排程（例如每 15 分鐘）；即時同步通常要付費版 |
| iOS | 不適用，Obsidian 讀不到 Drive |

> 整條路線不算 real time：電腦端快，手機端看同步 app 的排程。

<br/>

> [!warning] `.git` 也會被即時上傳
> Claude Code 跑 `git status`、`git add` 時會改 `.git/index` 等檔案，Drive 會不停上傳這些小檔；另一台電腦同時改同一個 repo 時容易產生衝突副本。

| | Obsidian Sync | Google Drive |
|---|---|---|
| 誰負責上傳 | Obsidian app（要開著） | 背景程式（開機就跑） |
| 筆電 → 雲端 | 開著時即時 | 接近即時 |
| 雲端 → 手機 Obsidian | 打開 app 就同步 | 看 Autosync 排程（只限 Android） |
| `.git` | 不同步 | 會同步 |

---
## 5. 建議

| 需求 | 選擇 |
|---|---|
| Remote control 時臨時看 | SendUserFile 或 Artifact |
| 手機長期看、願意付費 | Obsidian Sync |
| 手機長期看、免費 | Obsidian Git plugin（repo 已在 GitHub） |
| 只要備份 | OneDrive / Google Drive 即可 |
