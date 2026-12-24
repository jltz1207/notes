---
title: Claude Code — 內建 Tool 逐一解析
aliases: [tools reference, 內建 tool 清單]
tags: [claude-code, tools, reference]
created: 2026-08-10
related: ["[[claude-code/1_basic/tools/00-concept]]", "[[02-ToolName-format]]"]
source: https://code.claude.com/docs/en/tools-reference
---

# Claude Code 內建 Tool 逐一解析

> 來源：https://code.claude.com/docs/en/tools-reference
> 版本行為以文件標註的 Claude Code 版本為準；實際 tool set 隨 provider、平台、啟動模式而變。

> [!summary] TL;DR
> - 內建 tool 分六類：檔案（`Read`、`Write`、`Edit`、`Glob`、`Grep`、`LSP`…）、執行（`Bash`、`PowerShell`、`Monitor`）、委派（`Agent`、`Skill`、`SendMessage`…）、任務（`Task*`、`TodoWrite`、`Cron*`）、外部（`WebSearch`、`WebFetch`、`ToolSearch`）、會話控制（plan mode、worktree、`AskUserQuestion`、`EndConversation`）。
> - 容易踩的點：`Grep` 的語法是 ripgrep 不是 POSIX grep；`LSP` 預設不可用；`WebSearch` 不抓頁面內容，且每 session 上限 200 次；`CronCreate` 是 session 範圍，不是系統 cron；`EndConversation` 刻意設計成無法關閉。
> - 每個 tool 的段落依序講定位、關鍵行為、⚠️ 陷阱、權限；最後的「八、速查總表」可直接查。

---
## 目錄

- [一、檔案類](#一檔案類)
- [二、執行類](#二執行類)
- [三、委派類](#三委派類)
- [四、任務類](#四任務類)
- [五、外部類](#五外部類)
- [六、會話控制類](#六會話控制類)
- [七、表中未列的 tool](#七表中未列的-tool)
- [八、速查總表](#八速查總表)

---
## 一、檔案類

### `Read`

**定位**|讀取檔案內容,回傳帶行號的文字。所有檔案類操作的起點。

#### 關鍵行為

- Claude 一律傳**絕對路徑**
- 預設從檔頭讀起
- 整檔讀取超過 token 上限 → 回第一頁 + `PARTIAL view` 通知,告知已讀多少、如何用 `offset` / `limit` 續讀
- 明確帶 `offset` 或 `limit` 仍超過上限 → 回 error(不是部分內容)
- 明確 `limit` 選到的行數一看就超過上限 → **直接 error,不載入該範圍**。錯誤訊息會建議縮小 `limit`,或改用 `Grep`(適用於單行極長的檔案)

#### 非文字檔的處理

| 型別 | 行為 |
|---|---|
| 圖片(PNG / JPG 等) | 回傳為**視覺內容**,Claude 直接看得到,非原始 bytes |
| PDF | 短檔整份讀;超過 10 頁用 `pages` 參數(如 `"1-5"`),一次最多 20 頁 |
| Jupyter `.ipynb` | 回傳所有 cell 與其輸出,含 code、markdown、視覺化 |
| 目錄 | ❌ **不支援**,要列目錄得走 Bash 的 `ls` |

圖片會先被縮放重壓以符合模型的圖片尺寸限制。v2.1.196 起,縮放後仍大於 500KB 會再以較低品質重編為 JPEG(像素尺寸不變)。看不清細節時,先用 ImageMagick 裁切關注區域再讀。

#### 邊界狀況

- 空檔 → 回「檔案存在但內容為空」
- `offset` 超過最後一行 → 回檔案總行數
- (v2.1.208 前,讀空檔會回「超出結尾」的訊息)

#### ⚠️ 陷阱

**`PARTIAL view` 的讀取不滿足 read-before-edit。** 這是「明明讀過卻不給編輯」最常見的原因。

#### 權限

- 提示:**否**(工作目錄與 additional directories 之外仍會提示)
- 規則格式:`Read(~/secrets/**)` — 同時覆蓋 `Grep`、`Glob`、`LSP`

---
### `Write`

**定位**|建立新檔,或**整檔覆寫**既有檔案。

#### 關鍵行為

- 不 append、不 merge,一律用你給的完整內容取代
- 目標路徑**已存在** → 本輪對話必須讀過該檔,否則直接 error
- 目標是**新檔** → 不受此限制
- 用 Bash 檢視也算數(規則同 `Edit`,見下)

#### ⚠️ 陷阱

對既有檔案做局部修改請用 `Edit`。用 `Write` 覆寫等於要求 Claude 重新產出整份內容——長檔會遺漏、會改寫你沒要求改的地方。

#### 權限

- 提示:**是**
- 規則格式:用 `Edit(...)`,**沒有 `Write(...)` 這種寫法**

---
### `Edit`

**定位**|對既有檔案做精確字串替換。日常修改的主力。

#### 三道檢查(全過才套用)

| # | 檢查 | 內容 |
|---|---|---|
| 0 | **Read deny 前置** | 路徑被 `Read` deny 規則命中即拒絕,**連在該處新建檔案也拒**(v2.1.208+) |
| 1 | **read-before-edit** | 本輪對話讀過該檔。`PARTIAL view` 不算 |
| 2 | **match** | `old_string` 逐字相符。一個空白或縮排差異就 miss |
| 3 | **uniqueness** | `old_string` 只能出現一次。多次出現須加長 context 或設 `replace_all: true` |

#### 模型差異

- Claude Opus 4.6、Haiku 4.5 及更舊模型:**一律**需要 read-before-edit
- 較新模型:當「讀取該檔不需權限提示」且 `Read` tool 可用時,可編輯未讀過的檔案

#### 磁碟上變動過的檔案

v2.1.208 起放寬:若 `old_string` 精確且無歧義地匹配**當前內容**,且 Claude Code 能無提示讀取該檔,仍可編輯。結果會註明該檔帶有其他變更,提示 Claude 在依賴上下文的編輯前重讀。

其他情況(`old_string` 過期、多重匹配又沒設 `replace_all`)→ 重讀後再編輯。

#### 用 Bash 滿足 read-before-edit

以下指令算數,但必須是**單一檔案、無 pipe、無重導向**:

```text
cat  head  tail  sed -n 'X,Yp'  grep  egrep  fgrep
```

⚠️ 這只影響**編輯資格**,不影響權限。且此清單與 deny 規則辨識的指令集**不完全相同**——`egrep`、`fgrep` 算 read-before-edit,但不受 `Read` deny 規則檢查。

#### 權限

- 提示:**是**
- 規則格式:`Edit(/src/**)` — 同時覆蓋 `Write`、`NotebookEdit`
- `Edit(path)` 的 allow **順帶給同路徑讀取權**
- `Read(path)` 的 deny **反向擋住同路徑的 Edit**

---
### `NotebookEdit`

**定位**|以 cell 為單位修改 Jupyter notebook。

#### 關鍵行為

不做跨 notebook 的字串替換(那是 `Edit` 對純文字檔的行為),而是用 `cell_id` 定位單一 cell。

#### 三種模式

| 模式 | 行為 |
|---|---|
| `replace`(預設) | 覆寫該 cell 的 source |
| `insert` | 在目標 cell **之後**新增。無 `cell_id` 則放在 notebook 開頭。需指定 `cell_type` 為 `code` 或 `markdown` |
| `delete` | 移除該 cell |

#### 權限

- 提示:**是**
- 規則格式:`Edit(notebooks/**)` 這類路徑規則即涵蓋

---
### `Glob`

**定位**|依**檔名 pattern** 找檔案。

#### 關鍵行為

支援標準 glob 語法,含 `**` 遞迴:

| Pattern | 匹配 |
|---|---|
| `**/*.js` | 任意深度的所有 `.js` |
| `src/**/*.ts` | `src/` 底下所有 `.ts` |
| `*.{json,yaml}` | 當前目錄的 `.json` 與 `.yaml` |

#### ⚠️ 兩個關鍵限制

**1. 結果上限 100 筆**,按**修改時間**排序。撞頂時 Claude 會看到截斷 flag 並可縮小 pattern——但被砍掉的是最舊的那些,大型 repo 掃 `**/*.py` 很容易漏。

**2. 預設不遵守 `.gitignore`**,會找到被忽略的檔案。這與 `Grep` **行為相反**。設 `CLAUDE_CODE_GLOB_NO_IGNORE=false` 可改變。

`pattern` 或 `path` 含 null byte 會回 error。

#### 權限

- 提示:**否**(工作目錄外仍會提示)
- 規則格式:用 `Read(...)` 路徑規則

---
### `Grep`

**定位**|依**檔案內容** 搜尋。`Glob` 找檔名,`Grep` 找檔裡的行。

#### ⚠️ 語法是 ripgrep,不是 POSIX grep

metacharacter 需跳脫。找 Go 的 `interface{}` 要寫 `interface\{\}`。

被 ripgrep 拒絕的 pattern / glob / type 會回帶有 ripgrep 診斷訊息的 error,Claude 可據此修正。(v2.1.208 前只會回 `No files found`,即使目標文字確實存在——這曾是很難察覺的假陰性。)

#### 三種輸出模式

| `output_mode` | 回傳 |
|---|---|
| `files_with_matches`(預設) | 只有檔案路徑 |
| `content` | 匹配行 + 檔名 + 行號 |
| `count` | 每檔匹配數 + 總計 |

`offset` 超過最後一個匹配時,回 `No entries at this offset`(而非「沒有匹配」),讓 Claude 知道要放寬或重設 offset。

`count` 的總數涵蓋**全部**匹配,即使 `head_limit` / `offset` 截斷了列出的項目(v2.1.208+)。

#### 範圍限縮

- `glob` 參數:如 `**/*.tsx`
- `type` 參數:如 `py`、`rust`
- `multiline: true`:跨行匹配(預設單行內匹配)

#### `.gitignore`

**遵守**。要搜被忽略的檔,直接給路徑。

#### 權限

- 提示:**否**
- 規則格式:用 `Read(...)` 路徑規則

---
### `LSP`

**定位**|透過 language server 提供**程式碼智能**,不是文字搜尋。

#### 能做什麼

- 每次編輯後**自動回報**型別錯誤與警告,免去另跑 build
- 跳到符號定義
- 找符號的所有引用
- 取得指定位置的型別資訊
- 列出檔案內的符號
- 跨 workspace 依名稱搜尋符號
- 找 interface 的實作
- 追蹤呼叫階層

#### ⚠️ 預設不可用

需先安裝對應語言的 **code intelligence plugin**;plugin 只帶設定,**language server binary 要另外裝**。

#### 為什麼值得裝

`Grep` 找的是字串,`LSP` 找的是**符號**。重構時「這個函式有哪些呼叫點」用 Grep 會漏掉別名與間接引用,LSP 不會。

#### 權限

- 提示:**否**
- 規則格式:用 `Read(...)` 路徑規則

---
## 二、執行類

### `Bash`

**定位**|執行 shell 指令。能力最大、風險最高、規則最多。

#### 每個指令跑在獨立 process

| 項目 | 是否跨指令保留 |
|---|---|
| `cd` 工作目錄 | ✅ 保留 |
| 環境變數 / `export` | ❌ **不保留** |
| shell alias 與 function | ✅ 保留 |

**`cd` 的細節**:新目錄會延續到後續指令,但僅限停留在專案目錄或你用 `--add-dir` / `/add-dir` / `additionalDirectories` 加入的目錄內。落到範圍外會重設回專案目錄,並在結果附上 `Shell cwd was reset to <dir>`。設 `CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR=1` 可完全關閉這個延續。**subagent session 永遠不延續工作目錄變更。**

**alias 的來源**:session 啟動時,Claude Code 會依你的 shell 讀取 `~/.zshrc`、`~/.bashrc` 或 `~/.profile`,擷取 alias、function、shell option,套用到每個 Bash 指令。

**環境變數的解法**:
- 啟動 Claude Code **之前**先 activate virtualenv / conda
- 設 `CLAUDE_ENV_FILE` 指向一個 shell script
- 用 `SessionStart` hook 動態填入

#### Timeout

| 變數 | 意義 | 預設 |
|---|---|---|
| `BASH_DEFAULT_TIMEOUT_MS` | Claude 沒帶 timeout 時的預設 | 2 分鐘 |
| `BASH_MAX_TIMEOUT_MS` | 上限(取與 default 的較大者) | 10 分鐘 |

Claude 自己管 timeout——需要更久時它會在該次呼叫帶 `timeout` 參數,**你不設定單次 timeout**。

#### ⚠️ 輸出上限:成功與失敗額度不同

輸出會串流到工作檔;超過 5 GB 的指令會被殺掉。指令結束後讀回:

| 結果 | Claude 實際收到 |
|---|---|
| **成功** | inline 約 30,000 字元;超過 → 檔案路徑(>64 MiB 截斷)+ 開頭預覽 |
| **失敗** | inline 約 10,000 字元;超過 → 頭尾摘錄,**沒有檔案路徑** |

失敗額度只有成功的三分之一,而且拿不到完整 log。冗長 build 或 test suite 真正炸掉時,看到的反而最少。

`BASH_MAX_OUTPUT_LENGTH` 預設 30,000,可調到 150,000。它**只放大讀回窗口**(以及失敗摘錄的取材範圍),**不會提高上表的 inline 上限**——成功結果超過 30,000 字元依然是給路徑加預覽。

#### ⚠️ exit 1 通常算失敗

只有這些被認定為良性:

```text
grep  rg  egrep  fgrep  find  diff  test  [  git diff  git grep
```

其他一律算失敗,即使 exit 1 本身是良性資訊——`pgrep` 沒找到、`jq -e` 回 false、`cmp` 發現檔案不同,都會被當成指令失敗。

#### 背景執行

- `run_in_background: true` 啟動背景任務
- 用 `/tasks` 列出與停止
- 指令 timeout 未完成時**自動移到背景**(不是中止)
  - `sleep` 開頭的指令永不自動背景化
  - `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` 關閉整個背景任務功能
- 被移到背景的指令,結果會明確說明發生了什麼,並附任務 ID 與輸出檔路徑
- 被背景化的指令內含的 `cd` / `pushd` / `popd` / `chdir` **永不延續**,結果會註明
- `-p` 非互動模式下,背景任務在最終結果後不久結束

#### 權限

- 提示:**是**(但內建的一組唯讀指令不提示)
- 規則格式:`Bash(npm run *)` — 同時覆蓋 `Monitor`

---
### `PowerShell`

**定位**|原生執行 PowerShell 指令。Windows 上不必繞道 Git Bash。

#### 可用性

| 平台 | 狀態 |
|---|---|
| Windows 無 Git Bash | 自動啟用 |
| Windows 有 Git Bash | 漸進推出中 |
| Linux / macOS / WSL | opt-in,需 PowerShell 7+(`pwsh` 在 `PATH`) |

啟用方式:

```json
{ "env": { "CLAUDE_CODE_USE_POWERSHELL_TOOL": "1" } }
```

Windows 上設為 `"0"` 可退出漸進推出。

#### ⚠️ hook 必須 match `Bash|PowerShell`

指令字串一樣進 `tool_input.command`,欄位與 Bash 相同。**只 match `Bash` 會漏掉 PowerShell 指令。**

#### Shell 選擇的三個設定

| 設定 | 作用 | 前提 |
|---|---|---|
| `"defaultShell": "powershell"` | 互動式 `!` 指令走 PowerShell | 需啟用 PowerShell tool |
| hook 的 `"shell": "powershell"` | 該 hook 在 PowerShell 執行 | 無(hook 直接 spawn) |
| skill frontmatter 的 `shell: powershell` | skill 內的 `` !`command` `` 走 PowerShell | 需啟用 PowerShell tool |

#### 執行政策

以 `-ExecutionPolicy Bypass` spawn,**僅 process scope**——`.ps1` 與模組匯入在預設 Windows 上可用,不改機器政策。process scope bypass **不覆蓋** Group Policy 的 `MachinePolicy` / `UserPolicy`,企業政策依然有效。要尊重機器的有效執行政策,設 `CLAUDE_CODE_POWERSHELL_RESPECT_EXECUTION_POLICY=1`。

Windows 上自動偵測 `pwsh.exe`(PS 7+),退回 `powershell.exe`(PS 5.1)。啟用後 PowerShell 為主要 shell,但裝了 Git Bash 時 `Bash` tool 仍可用於 POSIX script。

#### exit code(v2.1.196+)

`grep` / `egrep` / `fgrep` / `git grep` 的 exit 1 = 無匹配;`git diff` 的 exit 1 = 有差異。這些不再回報為指令失敗。

#### Windows 編碼(需 v2.1.214+)

- `>` 與 `>>` 在 PS 5.1 寫出 **UTF-8** 檔(此前是 UTF-16LE)
- pipe 進 native command 的 stdin 編碼為 UTF-8(此前非 ASCII 變成 `?`)
- 錯誤輸出去除 ANSI escape
- 等待 stdin 的子程序收到 EOF 而非卡住
- `where.exe` exit 1 = 無匹配;`fc.exe` / `diff.exe` exit 1 = 檔案不同——有輸出時視為有效的否定答案。但靜默形式(`where.exe /Q`、重導向到 `$null`)的 exit 1 仍算失敗

此前 Python script 印非 ASCII 可能 `UnicodeEncodeError` crash。

#### 預覽期限制

- **不載入 PowerShell profile**
- **Windows 上不支援 sandbox**

#### 權限

- 提示:**是**
- 規則格式:`PowerShell(Get-ChildItem *)`

---
### `Monitor`

**定位**|在背景**持續觀察**某件事,有變化時打斷對話回報。不是一次性執行。

#### 用途

- tail log 檔,錯誤出現時標記
- 輪詢 PR 或 CI job,狀態變化時回報
- 監看目錄的檔案變更
- 追蹤任何長時間執行腳本的輸出
- 連上 WebSocket feed,每則訊息即時回報

多數情況 Claude 會寫個小 script 背景跑,逐行接收輸出。對於已經會推送事件的伺服器,可直接開 WebSocket。

你在同一個 session 繼續工作,事件到達時 Claude 插話。停止方式:請 Claude 取消,或結束 session。

#### WebSocket 來源(需 v2.1.195+)

| Socket 活動 | 行為 |
|---|---|
| 文字訊息 | 每則成為一個事件(即使跨多行) |
| 二進位訊息 | **不透傳**,給 placeholder 如 `[binary frame, 512 bytes]` |
| 大於 1 MiB 的訊息 | **watch 結束**——請訂閱已過濾的 feed |
| Socket 關閉 | watch 結束,Claude 收到 close code |

`ws` 輸入取代 `command`,兩者不能在同一次呼叫混用:

| 欄位 | 必填 | 說明 |
|---|---|---|
| `url` | 是 | `ws://` 或 `wss://`,無嵌入憑證、無空白、純 ASCII |
| `protocols` | 否 | subprotocol 名稱,不可重複 |

`timeout_ms` 與 `persistent` 行為同 command 版本;`TaskStop` 可提前取消。

開 WebSocket 會提示核准,且**不提供「此後不再詢問同一 host」的選項**。

會拒絕指向私有位址、link-local、雲端 metadata 位址的 URL(含解析到這些位址的 hostname);也拒絕 `sandbox.network.deniedDomains` 中的 host;managed settings 設了 `allowManagedDomainsOnly` 時,拒絕 allowlist 外的所有 host。

#### ⚠️ 可用性限制

不支援 Amazon Bedrock、Google Cloud Agent Platform、Microsoft Foundry。設了 `DISABLE_TELEMETRY` 或 `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` 時也不可用。

Plugin 可宣告在 plugin 啟用時**自動啟動**的 monitor,不必請 Claude 開。

#### 權限

- 提示:**是**
- 規則格式:**沿用 `Bash(...)`** — 你為 Bash 設的 allow / deny pattern 在這裡同樣生效。WebSocket 來源另有獨立核准提示

---
## 三、委派類

### `Agent`

**定位**|開一個**獨立 context window** 的 subagent 處理任務。context 管理的核心工具。

#### 核心機制

subagent 自主完成任務後,**只回傳一段文字結果**給 parent。parent **看不到**中間的 tool call 與輸出。

這是目前唯一能做「大量讀取但不污染主 context」的機制。掃 notes vault、在大 repo 找某個 pattern 的所有出現處——這類任務用 subagent 遠比讓主 session 自己 `Read` 十幾個檔划算。

用 subagent 定義的 `maxTurns` 可封頂執行輪數。

#### fork 模式

同一個 `Agent` tool 也會啟動 **forked subagent**(fork 模式啟用時)。fork **繼承完整的 parent 對話**而非從零開始,永遠在背景跑,權限提示仍出現在你的終端。

#### tool 解析規則

| `tools` | `disallowedTools` | 結果 |
|---|---|---|
| 未設 | 未設 | 繼承所有**可供 subagent 使用**的 tool |
| 已設 | 未設 | 只有列出的 |
| 未設 | 已設 | 除了列出的以外全部 |
| 都設 | 都設 | **`disallowedTools` 優先**,同時出現在兩邊的被移除 |

任何情況下,結果集都受限於「可供 subagent 使用的 tool」——不在該範圍的 tool 即使列在 `tools` 也不會被授予。

若 `tools` 的每一項都匹配不到可用 tool,`Agent` 通常回一個列出這些項目的 error 而非啟動 subagent。

#### 前景 vs 背景

**v2.1.198 起預設在背景跑**,需要結果才會拉到前景。

| | 權限提示行為 |
|---|---|
| 前景 subagent | 與主對話相同,每次 tool call 當下提示 |
| 背景 subagent | v2.1.186 起在主 session 顯示提示,標明是哪個 subagent 在問;按 Esc 拒絕**該次 tool call** 而不停止 subagent |

(v2.1.186 前,背景 subagent 會自動拒絕任何需要提示的 tool call 並繼續執行。)

#### 三個內建 subagent

`Explore`、`Plan`、`general-purpose`。純探索任務用 `Explore` 最省。

#### 權限

- 提示:**否**(啟動 subagent 本身不提示;subagent 自己的 tool call 才逐一檢查)
- 規則格式:`Agent(Explore)` — subagent 類型比對

---
### `Skill`

**定位**|在**主對話內**執行一個 skill。

#### ⚠️ 常見誤解

寫一個 skill **不會新增一個 tool**。它透過既有的 `Skill` tool 執行。真正會新增 tool 的只有 **MCP server**。

因此 `Skill(deploy *)` 這類規則管的是「哪些 skill 能被呼叫」,不是「skill 能用哪些 tool」——後者由 skill 自己的 `allowed-tools` frontmatter 決定。

#### 權限

- 提示:**是**
- 規則格式:`Skill(deploy *)` — skill 名稱比對

---
### `Workflow`

**定位**|執行 **dynamic workflow**:一支腳本在背景編排多個 subagent,回傳一個整合結果。

比 `Agent` 高一層——`Agent` 是開一個 subagent,`Workflow` 是用程式碼編排一群。

#### 權限

- 提示:**是**

---
### `SendMessage`

**定位**|傳訊給**另一個 agent**。

#### 收件對象

- agent team 的隊友
- 以 agent ID 或名稱 **resume 的 subagent**
- 你的其他 Claude Code session(本機,或透過 Remote Control 回覆到本機以外)

跨 session 傳訊需 v2.1.224+,且僅在啟用 cross-session messaging 的 session 中可用。

#### ⚠️ 安全性設計

**接收方永遠不把來自其他 agent 的訊息當作你的同意或核准。** 這是防止 agent 之間互相「授權」繞過人類確認的關鍵設計。

在 auto mode、以及 plan mode 中 auto classifier 審查指令時,classifier 會**逐則審查**每次傳送(不論純文字或結構化訊息)才投遞(需 v2.1.222+)。

subagent 把「啟動它的 agent」傳來的訊息當作**一般任務指示**,而非 peer request(v2.1.198 前視為 peer request)。

#### 其他行為

- 已完成的 subagent 會在背景自動 resume
- 從 `/tasks` 手動停止的 subagent 不會,呼叫回傳拒絕
- 結構化的 team protocol 訊息需要 agent teams
- 若某個名稱現在解析到與稍早不同的 agent,Claude Code 會**拒絕**該次傳送(v2.1.199 前會直接投遞)

#### 權限

- 提示:**否**

---
### `ListAgents`

**定位**|列出可用 `SendMessage` 聯繫的 agent。

涵蓋:session 內的 subagent、你的其他本機 Claude Code session、僅可回覆的 Remote Control session(含其他機器上與 Claude Code on the web 的 session)。**不含** agent team 隊友——那些透過 team 的 roster 取得。

支撐 `/list-agents` 指令。需 v2.1.224+,且僅在啟用 cross-session messaging 的 session 中出現。

#### 權限

- 提示:**否**

---
## 四、任務類

### `TaskCreate` / `TaskGet` / `TaskList` / `TaskUpdate` / `TaskStop`

**定位**|session 任務清單的 CRUD。取代舊的 `TodoWrite`。

| Tool | 行為 |
|---|---|
| `TaskCreate` | 建立新任務 |
| `TaskGet` | 取得單一任務的完整細節 |
| `TaskList` | 列出所有任務與狀態 |
| `TaskUpdate` | 更新狀態、相依、細節,或刪除 |
| `TaskStop` | 依 ID 停止執行中的背景任務 |

**`TaskStop` 的額外能力**:也接受 agent team 隊友、或依 agent ID / 名稱指定的具名背景 agent(v2.1.198 前只接受背景任務 ID)。找不到對應任務時,error 會列出執行中的背景 agent 及其 ID 與描述——v2.1.203 起也含「其他 agent 生出的背景 agent」,此前這些無法從主對話識別或停止。

#### 權限

全部:提示**否**

---
### `TodoWrite`

**定位**|舊版的 session 檢查清單管理。

**v2.1.142 起預設停用**,改用 `TaskCreate` / `TaskGet` / `TaskList` / `TaskUpdate`。設 `CLAUDE_CODE_ENABLE_TASKS=0` 可重新啟用舊行為。

#### 權限

- 提示:**否**

---
### `CronCreate` / `CronList` / `CronDelete`

**定位**|在**當前 session 內**排定重複或一次性的 prompt。

#### ⚠️ 是 session 範圍,不是系統 cron

任務綁在 session 上,`--resume` 或 `--continue` 時若未過期會被還原。不是機器層級的排程。

| Tool | 行為 |
|---|---|
| `CronCreate` | 排定重複或一次性 prompt |
| `CronList` | 列出 session 內所有排程任務 |
| `CronDelete` | 依 ID 取消 |

#### 權限

全部:提示**否**

---
### `ScheduleWakeup`

**定位**|重新排定 self-paced `/loop` 的下一次執行。

**你不直接呼叫。** Claude 在每次 iteration 結束時呼叫它,挑選下次執行時間,範圍是**一分鐘到一小時**之後。要結束 loop 則以 `stop: true` 呼叫,取消待執行的 wakeup(`stop` 欄位需 v2.1.202+)。

待執行的 wakeup 會出現在 Stop hook 輸入的 `session_crons` 中。

不支援 Bedrock、AWS 上的 Claude Platform、Google Cloud Agent Platform、Microsoft Foundry——這些平台上沒帶 interval 的 `/loop` 走固定排程。

#### 權限

- 提示:**否**

---
## 五、外部類

### `WebSearch`

**定位**|對 Anthropic 的 web search 後端下查詢,回傳**標題與 URL**。

#### ⚠️ 不抓頁面內容

要讀搜尋結果的頁面,得再用 `WebFetch`。

單次呼叫最多發出 **8 次後端搜尋**,內部會先精煉再回結果。

#### 範圍限縮

`allowed_domains`(只含特定 host)或 `blocked_domains`(排除)。**兩者不能在同一次呼叫併用。**

#### ⚠️ Session 上限 200 次

主對話與**所有 subagent 共用同一個計數**——平行 research fan-out 的搜尋全部計入同一額度(需 v2.1.212+)。

撞頂後,後續呼叫回傳的是「請用已蒐集的資訊繼續」的**通知**,不是 error(避免誘發重試)。**你看不到這個通知**——在對話裡它看起來就像一次什麼都沒搜到的搜尋。若 Claude 確實還需要更多搜尋,通知會叫它請你調高上限。

- 調整:`CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION`,只能調高,**不能關閉**
- `/clear` 重設計數。但若清除後仍有可再生成 subagent 的工作存活(如執行中的 workflow),計數會延續

#### 平台差異

Claude API 與 AWS 上的 Claude Platform 可用。Microsoft Foundry 需 Anthropic 託管的部署(Azure 託管不支援 server-side tool,呼叫會失敗)。Google Cloud Agent Platform 支援 Claude 4 以後的模型。**Amazon Bedrock 不提供**。

後端不可更換。要用其他搜尋供應商,加一個提供搜尋 tool 的 MCP server。

#### 權限

- 提示:**是**
- 規則格式:**無 specifier**。`allow` 或 `deny` 只能寫裸的 `WebSearch`

---
### `WebFetch`

**定位**|抓取指定 URL,並用一段 prompt 從中萃取資訊。

#### ⚠️ 設計上就是 lossy 的

流程是:抓頁面 → HTML 轉 Markdown → **用一個小而快的模型跑你的 extraction prompt** → Claude 收到那個模型的答案,**不是原始頁面**。

轉換步驟不可設定。

**推論**:「這頁沒提到 X」很可能只代表 prompt 沒問到 X。解法是換更具體的 prompt 再抓一次,或用 Bash 的 `curl` 取未經處理的頁面。

#### 行為細節

- HTTP URL **自動升級為 HTTPS**
- 大頁面在處理前被截斷到固定字元上限
- 回應**快取 15 分鐘**,重複抓同一 URL 很快
- 跨 host 重導向**不跟隨**——回傳一段說明原 URL 與目標的文字,Claude 再發第二次 `WebFetch`
- 萃取步驟遇到 API 過載會退避重試;仍失敗回 error(v2.1.212 前,API 錯誤訊息可能被當成頁面內容送給 Claude)
- `User-Agent` 以 `Claude-User` 開頭
- `Accept` header 偏好 Markdown 勝於 HTML,支援 content negotiation 的伺服器可直接回 Markdown

#### 權限

- 提示:**是**。default 與 `acceptEdits` 模式下,**首次觸及新網域**會提示,但有一組內建預核准的文件網域不提示
- 規則格式:`WebFetch(domain:example.com)`
- 明確的 `WebFetch(domain:...)` 規則(`deny` / `ask` / `allow`)**優先於預核准清單**,可用來封鎖或強制提示預核准網域
- `auto` 與 `bypassPermissions` 模式完全跳過提示
- ⚠️ **sandbox 網路規則另外設定**——你允許 sandbox 程序連的網域仍需獨立的 sandbox permission rule

---
### `ToolSearch`

**定位**|在啟用 **MCP tool search** 時,搜尋並載入延遲載入的 tool。

用於 MCP server 數量多、不想一次把所有 tool 塞進 context 的情況。啟用 tool search 後,它也負責處理「等待尚未連上的 server」。

#### 權限

- 提示:**否**

---
### MCP resources 相關

| Tool | 行為 | 提示 |
|---|---|---|
| `ListMcpResourcesTool` | 列出已連線 MCP server 提供的 resource | 否 |
| `ReadMcpResourceTool` | 依 URI 讀取特定 MCP resource | 否 |
| `WaitForMcpServers` | 等待一個或多個仍在背景連線的 MCP server,讓請求不必重啟 session 就能用到它們的 tool。**只在 tool search 停用時出現**(啟用時由 `ToolSearch` 處理等待) | 否 |

MCP server 新增的 tool 名稱形如 `mcp__{server}__{tool}`,吃同一套 matcher 與 permission 語法。

---
## 六、會話控制類

### `EnterPlanMode` / `ExitPlanMode`

**定位**|進出 plan mode——先設計方案,再動手寫程式。

| Tool | 行為 | 提示 |
|---|---|---|
| `EnterPlanMode` | 切換到 plan mode | 否 |
| `ExitPlanMode` | **提出計畫等待核准**,並離開 plan mode | **是** |

不對稱是刻意的:進入 plan mode 是收斂行為(不需要你同意),離開並開始執行則需要你點頭。

規則格式:只接受裸名,無 specifier。

---
### `EnterWorktree` / `ExitWorktree`

**定位**|建立/進入隔離的 **git worktree**,讓改動不影響當前分支。

#### `EnterWorktree`

- 建立隔離 worktree 並切入
- 傳 `path` 則切入既有 worktree
- 首次進入時,目標可以是當前 repo 的 worktree;在 multi-repo workspace 中,也可以是巢狀在其中的 repo 的 worktree(v2.1.203 前,巢狀 repo 的 worktree 會被拒絕)
- ⚠️ **`.claude/worktrees/` 之外的 `path` 會提示核准**——因為那會移動 session 的工作目錄與寫入權。新建 worktree、以及 `.claude/worktrees/` 底下的路徑不提示(v2.1.206 前,外部路徑不提示就直接進入)
- 在 worktree session 內、或工作目錄被釘住的 subagent(如 `isolation: worktree`)中,**只能用 `path` 形式**,且目標必須在該 session repo 的 `.claude/worktrees/` 底下

提示:**是**

#### `ExitWorktree`

離開 worktree session,回到原目錄。已在自己工作目錄執行的 subagent(如 `isolation: worktree`)**不可用**。

提示:**否**

---
### `AskUserQuestion`

**定位**|向你提出**選擇題**,以蒐集需求或釐清歧義。

#### 關鍵行為

- 問題**預設一直開著**直到你回答
- 你可以選一個選項,或透過 `Other` 列 / 備註欄自己打字
- 自己打字時,Claude Code 會用**中性措辭**轉達,讓 Claude 照你寫的做——包含「先等一下」或「先解釋」這類要求

#### 自動繼續 timeout

預設不會自動關閉。要讓未回答的問題最終關閉並讓 Claude 自行繼續,設 `askUserQuestionTimeout` 為 `60s`、`5m` 或 `10m`(user `settings.json` 或 `/config` 的 **Question auto-continue timeout** 列)。

超時後對話框自行關閉:送出你已選的選項,並告訴 Claude 你可能不在座位上,Claude 依自己判斷繼續,之後可再問。最後 20 秒有倒數;按任意鍵重設計時;支援回報焦點的終端上,切回視窗也會重設。

#### ⚠️ 只影響選擇題

**權限提示(包含計畫核准)永不因閒置自動解決。**

提示:**否**

---
### `EndConversation`

**定位**|結束當前 session。極少數情況才用。

#### 只有兩種使用情境

1. 面對**持續的辱罵性輸入**的最後手段——且需先嘗試引導對話、並在稍早的訊息給過明確警告
2. 你**明確要求示範**該 tool 並確認要結束 session

一般的挫折、髒話、任務進行不順**都不算**;要求有害內容也不算——那種情況 Claude 是拒絕,不是結束 session。

#### ⚠️ 刻意設計成無法關閉

- **永不提示權限**
- **`PreToolUse` hook 對它不執行**
- `deny` 與 `ask` 規則指名 `EndConversation` **沒有效果**
- `--disallowedTools` 與 `--tools` 清單**都移除不掉**

設計理由:這個 tool 除了結束對話什麼都不做,不讀不寫任何檔案或資料;而這類保護機制**只有在它所保護的 session 無法把它關掉時才成立**。

**唯一例外**:當你的 deny 規則移除了**其他所有** tool 並且也 match 到它時(例如 `"*"`),Claude Code 會把它一併移除,而不是讓它成為唯一剩下的 tool——除非有 allow 規則明確指名 `EndConversation`。若 deny 清單移除了其他所有 tool 但沒 match 到它,它會留下。

**subagent 永遠沒有這個 tool。** 共用主對話 tool 清單的背景任務看得到,但在那裡呼叫不會結束任何東西。

#### 出現條件(需全部滿足)

| 面向 | 要求 |
|---|---|
| 版本 | Claude Code v2.1.213+ |
| 模型 | Claude Opus 4.8、Sonnet 5、Fable 5,或這些家族的更新版本 |
| 介面 | 互動式終端 session(含 IDE 內建終端,JetBrains plugin 即屬此類) |
| 啟動模式 | **非** `--bare`(bare mode 只載入 shell 與檔案 tool) |
| Provider | **非** Bedrock / AWS 上的 Claude Platform / Google Cloud Agent Platform / Microsoft Foundry / cloud gateway 登入 |

**不含**:`-p` 非互動執行、Agent SDK(TS 與 Python)、VS Code extension 面板(自帶 CLI)、GitHub Actions、Claude Code on the web。

#### 結束之後

Session 鎖定。新的 prompt 與多數指令回傳 `Claude ended this conversation. Start a new session (or /clear) to continue.`,只有 `/clear`、`/resume`、`/help`、`/exit`、`/feedback` 仍可執行。

結束事件記錄在 session transcript,所以 resume 已結束的 session 會**還原鎖定狀態**;歷史紀錄不會被刪除。

`-p` 非互動模式下 resume 已結束的 session 會 error 並以 exit code 1 結束,避免腳本把它讀成成功。

---
## 七、表中未列的 tool

以下 tool 不在原分類表中,但存在於官方清單:

| Tool | 定位 | 提示 |
|---|---|---|
| `Artifact` | 把 HTML 或 Markdown 檔發布為 claude.ai 上的私有互動頁面,可用公開連結分享。需 Pro / Max / Team / Enterprise 方案與 `/login` | 是 |
| `PushNotification` | 送桌面通知;Remote Control 連線時也送手機推播。長任務或排程任務可在你離開時找到你。走 Anthropic 託管基礎設施,Bedrock / AWS Claude Platform / GCP Agent Platform / Foundry 不可用 | 否 |
| `SendUserFile` | 把 session 內的檔案(報告、圖表、截圖、建置產物)送到你的裝置,可帶說明。v2.1.196 起 `display` 參數控制呈現:`render` 內嵌開啟、`attach` 只顯示下載卡片、不設則由 client 依檔案型別決定。需 Remote Control 連線或託管雲端環境 | 否 |
| `ShareOnboardingGuide` | 上傳 `ONBOARDING.md` 並回傳隊友可在 Claude Code 開啟的分享連結。由 `/team-onboarding` 在指南寫完後呼叫。限 claude.ai Pro / Max / Team / Enterprise 訂閱 | 是 |
| `RemoteTrigger` | 建立、更新、執行、列出 claude.ai 上的 Routines。支撐 `/schedule`。Routines 在 claude.ai 上,需 Pro / Max / Team / Enterprise | 否 |
| `ReportFindings` | 以結構化清單回報 code review 發現(每項含檔案、摘要、失效情境),供 Claude Code 渲染而非純文字輸出。需 v2.1.196+。v2.1.199 起可帶 `category` slug 如 `correctness`、`test-coverage` | 否 |
| `TaskOutput` | 取得背景任務輸出。**已棄用**,改用 `Read` 讀任務的輸出檔路徑 | 否 |

**注意**:advisor tool 是由 API 執行的 server tool,不是 Claude Code 實作的 tool,**沒有可在 permission 規則或 hook matcher 中引用的名稱**。

---
## 八、速查總表

### 依權限提示分類

| 提示 | Tools |
|---|---|
| **是** | `Write` `Edit` `NotebookEdit` `Bash` `PowerShell` `Monitor` `Skill` `Workflow` `WebFetch` `WebSearch` `ExitPlanMode` `EnterWorktree` `Artifact` `ShareOnboardingGuide` |
| **否** | `Read` `Glob` `Grep` `LSP` `Agent` `SendMessage` `ListAgents` 全部 `Task*` 全部 `Cron*` `TodoWrite` `ScheduleWakeup` `ToolSearch` MCP resources 相關 `EnterPlanMode` `ExitWorktree` `AskUserQuestion` `EndConversation` `PushNotification` `SendUserFile` `RemoteTrigger` `ReportFindings` |

---
### 規則格式對照

| 格式 | 覆蓋的 tool |
|---|---|
| `Bash(npm run *)` | `Bash` `Monitor` |
| `PowerShell(Get-ChildItem *)` | `PowerShell` |
| `Read(~/secrets/**)` | `Read` `Grep` `Glob` `LSP` |
| `Edit(/src/**)` | `Edit` `Write` `NotebookEdit` |
| `Agent(Explore)` | `Agent` |
| `Skill(deploy *)` | `Skill` |
| `WebFetch(domain:example.com)` | `WebFetch` |
| `WebSearch` | `WebSearch`(無 specifier) |
| 裸名 | 其餘全部(`ExitPlanMode` 等) |

---
### 環境變數速查

| 變數 | 作用 |
|---|---|
| `CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR=1` | 每個 Bash 指令都從專案目錄開始 |
| `CLAUDE_ENV_FILE` | 指向 shell script,讓環境變數跨指令持久 |
| `BASH_DEFAULT_TIMEOUT_MS` | Bash 預設 timeout(2 分鐘) |
| `BASH_MAX_TIMEOUT_MS` | Bash timeout 上限(10 分鐘) |
| `BASH_MAX_OUTPUT_LENGTH` | 讀回窗口(30,000,上限 150,000) |
| `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` | 關閉背景任務與自動背景化 |
| `CLAUDE_CODE_GLOB_NO_IGNORE=false` | 讓 `Glob` 遵守 `.gitignore` |
| `CLAUDE_CODE_USE_POWERSHELL_TOOL=1` | 啟用 PowerShell tool |
| `CLAUDE_CODE_POWERSHELL_RESPECT_EXECUTION_POLICY=1` | 尊重機器的 PowerShell 執行政策 |
| `CLAUDE_CODE_ENABLE_TASKS=0` | 重新啟用 `TodoWrite` |
| `CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION` | 調高 WebSearch session 上限 |
| `CLAUDE_CODE_SIMPLE=1` | bare-minimum 模式,只留 `Bash` `Read` `Edit` |
| `DISABLE_TELEMETRY` / `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` | 副作用:`Monitor` 不可用 |

---
### 確認實際狀況

| 想知道 | 怎麼查 |
|---|---|
| 這個 session 有哪些 tool | 直接問 Claude Code「你現在有哪些工具」 |
| MCP tool 的精確名稱 | `/mcp` |
| 目前的權限規則 | `/permissions` |
| 背景任務 | `/tasks` |

---
### 核心陷阱清單

1. **大小寫敏感且無正規化** — `bash(rm*)` 靜默失效,你以為擋住了
2. **hook matcher 用裸名 + regex,permission 用 `ToolName(specifier)`** — 互換必然失效
3. **`Write(...)` 不是合法規則格式** — 用 `Edit(...)`,它已涵蓋 `Write` 與 `NotebookEdit`
4. **`Read(...)` 的 deny 反向擋住同路徑的 Edit** — 連新建檔都擋
5. **deny 規則管不到自行 `open()` 的子程序** — 要 OS 層級強制須開 sandbox
6. **`PARTIAL view` 的讀取不滿足 read-before-edit**
7. **Bash 失敗的 inline 額度只有成功的 1/3 且無檔案路徑**
8. **exit 1 通常算失敗** — 只有 10 個指令例外
9. **環境變數不跨 Bash 指令持久** — virtualenv 要在啟動前 activate
10. **`Glob` 不遵守 `.gitignore`,`Grep` 遵守** — 行為相反
11. **`Glob` 上限 100 筆,砍掉的是最舊的**
12. **`Grep` 是 ripgrep 語法,不是 POSIX**
13. **`WebFetch` 是 lossy 的** — 「沒提到」可能只是 prompt 沒問到
14. **`WebSearch` session 上限 200 次且你看不到撞頂通知**
15. **Windows 上 hook 要 match `Bash|PowerShell`**
16. **hook 要真正阻擋須 `exit 2`** — exit 0 是放行,其他非零只顯示錯誤