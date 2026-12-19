# Flashcards：索引

從筆記整理出來的 Anki 卡片，用來溫習；卡片內容以原筆記為準，背面最後一行是原檔路徑。一個主題一個資料夾；檔名結尾的日期是該檔最後一次產生的日期，規則見 [CLAUDE.md](CLAUDE.md)。

**claude-code/**
- [claude-code_20261028.txt](claude-code/claude-code_20261028.txt)：Claude Code 筆記的卡片（Anki 文字匯入格式）

**docker/**
- [docker_20261220.txt](docker/docker_20261220.txt)：`deploy/docker/` 筆記的卡片，168 張，按資料夾分成 `Docker::01-fundamentals` 到 `Docker::06-production` 六個子牌組
- [docker_20261220.apkg](docker/docker_20261220.apkg)：由 `docker_20261220.txt` 產生的牌組檔，手機可以直接匯入

**共用**
- [build_apkg.py](build_apkg.py)：把 `.txt` 轉成 `.apkg` 的 script
- [CLAUDE.md](CLAUDE.md)：檔名、卡片格式與內容的規則

---
## 1. 匯入手機

- **`.apkg`**：傳到手機（雲端硬碟、電郵），用 AnkiDroid 或 AnkiMobile 開啟即可匯入。
- **`.txt`**：在電腦版 Anki 用「檔案 → 匯入」，再經 AnkiWeb 同步到手機。

---
## 2. 改了卡片之後

`.txt` 是來源檔，改它、把檔名日期換成當天，再重新產生 `.apkg`：

```bash
pip install genanki
python build_apkg.py docker/docker_20261220.txt
```

- 第一欄 guid（例如 `dk-05-compose-03-healthcheck-09`）是卡片的固定 ID：重新匯入時 Anki 會更新同一張卡，不會重複，溫習紀錄也保留。
- 所以 **guid 不要改**；檔名換日期不影響 guid。
