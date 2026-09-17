## Stage command
- 會把**目前目錄（及其子目錄）**內的所有變更放進 staging area，準備下次 commit。

| 指令 | 範圍 | 包含 untracked？ |
|---|---|---|
| `git add .` | 目前目錄 | ✅ |
| `git add -A` | 整個 repo | ✅ |
| `git add -u` | 整個 repo | ❌ 只加入已追蹤檔案的修改和刪除 |
| `git add <file>` | 指定檔案 | ✅ |
| `git add -p` | 逐段選擇 | ❌ 只處理已追蹤檔案 |