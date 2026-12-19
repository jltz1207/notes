# CLAUDE.md

這個資料夾放從筆記整理出來的 Anki flashcards，用來在手機溫習。這裡的檔案不是筆記：vault 根目錄 `CLAUDE.md` 的筆記格式規則（frontmatter、`---` 放在 heading 前、不加 self-test）不適用於卡片檔。

## 資料夾

- **一個主題一個資料夾**：`<主題>/`，裡面只放這個主題的卡片檔，例如 `docker/docker_20261220.txt`、`docker/docker_20261220.apkg`。
- 新主題就新建一個資料夾，不要把不同主題的卡片放在同一個資料夾或同一個檔。
- 共用的檔案留在 `_flashcards/` 根目錄：`README.md`、`CLAUDE.md`、`build_apkg.py`。

## 檔名

- 卡片檔命名為 `<主題>_YYYYMMDD.<副檔名>`，例如 `docker_20261220.txt`、`docker_20261220.apkg`。
    - 日期是這個檔**最後一次產生的日期**。
    - 主題和日期之間用底線 `_`；主題本身用連字號，例如 `claude-code_20261028.txt`。
- 重新產生或修改卡片時：
    - 用 `git mv` 把舊檔改成當天日期（還沒進 git 的檔用一般 rename），不要留下舊日期的副本。
    - `.apkg` 也一起重新產生，換成新日期的檔名，並刪掉舊日期的 `.apkg`。
    - 更新 `README.md` 裡的連結和卡片數。
- `<主題>` 用小寫英文 kebab-case，對應來源筆記的資料夾（`docker`、`claude-code`），資料夾名稱和檔名前綴用同一個字。
- 不適用：`README.md`、`CLAUDE.md`、`build_apkg.py`。

## 卡片檔格式

`.txt` 是來源檔，用 Anki 文字匯入格式，開頭固定六行：

```text
#separator:tab
#html:true
#guid column:1
#notetype:Basic
#deck column:2
#tags column:5
```

每行一張卡，五欄用 tab 分隔：guid、deck、正面、背面、tags。

- **guid**：`<前綴>-<資料夾>-<檔名去掉 .md>-NN`，例如 `dk-05-compose-03-healthcheck-09`（`dk` = docker、`cc` = claude-code）。
    - guid 是 Anki 判斷「同一張卡」的依據；重新匯入時用它更新卡片並保留溫習紀錄。
    - **已存在的 guid 不要改**，檔名換日期也不影響 guid；刪掉的卡，它的 guid 不要拿給別的卡用。
- **deck**：`<主題>::<資料夾>`，例如 `Docker::05-compose`。
- **正面、背面**：HTML；指令和路徑用 `<code>`，重點用 `<b>`，換行用 `<br>`，文字裡的 `<` `>` 要寫成 `&lt;` `&gt;`。欄位內不能有 tab 或換行。
- **背面最後一行**是來源筆記路徑：`<br><br><small style="color:gray">📄 deploy/docker/05-compose/03-healthcheck.md</small>`。
- **tags**：空格分隔，例如 `docker compose`。

## 卡片內容

- 內容只來自筆記本身，不加筆記裡沒有的說法；筆記標了「推論」「未實測」「引自官方文件」的，卡片上照樣標出。
- 一張卡只問一件事，正面寫成問題（「`depends_on` 保證什麼、不保證什麼？」），不要寫成「解釋 X」。
- 背面短：幾行內答完，列點用 `<br>` 分行。
- 用繁體中文，技術術語保留英文。
- 來源筆記改了，對應的卡片也要跟著改。

## 產生 `.apkg`

```bash
pip install genanki
python build_apkg.py docker/docker_20261220.txt   # -> docker/docker_20261220.apkg
```

- 路徑相對於 `_flashcards/`；`.apkg` 產生在 `.txt` 同一個資料夾。
- `.apkg` 由 `.txt` 產生，不要手動改。
- `build_apkg.py` 的 `MODEL_ID` 不要改，否則 Anki 會把卡片當成另一種 note type。

## 其他

- 新增或改名卡片檔後，更新 `README.md` 的索引。
- 不要自動 commit。
