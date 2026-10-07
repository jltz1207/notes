# Prompt Engineering Fundamentals

## Build Cycle

手冊中建議每一個功能開發都應遵循以下六個步驟：

1. **詳細指定 (Specify)**：提供具體的功能描述、涉及的檔案清單以及驗證標準（Acceptance Criteria）。
2. **計畫模式審閱 (Plan Mode Review)**：進入**計畫模式**，查看 Claude 預計的實作順序與資料流，確認無誤後再核准。
3. **核准並實作 (Approve & Implement)**：在實作過程中，逐一審閱 Diff 檢視介面中的檔案變更。
4. **測試功能 (Test)**：手動或自動執行功能測試，包括測試邊界條件（例如：輸入為空、數值極限等）。
5. **解決差異 (Address Discrepancies)**：如果測試未通過，精確地告訴 Claude 哪裡出錯並要求修正。
6. **確認並前進 (Confirm & Advance)**：確認功能完全符合標準後，再進入下一個功能開發。

---

## The Structure of a Good Prompt

- `[Role/Context] + [Specific Objective] + [Constraints/Rules] + [Verification Step]`
- for first message

Example:

```
1. You are an expert backend engineer.
2. Refactor the login function in src/auth/service.js to use async/await instead of promises.
3. Keep the existing error handling structure. Do not modify the database schema.
4. Once done, run npm test to ensure all auth tests pass.
```

```
1. You are an expert frontend engineer.
2. Refactor the UserAvatar component in src/components/common/UserAvatar.tsx from a class component to a functional component using hooks.
3. Keep the existing Tailwind CSS classes identical and do not alter the component's props interface.
4. Once done, run npm run lint and npm run test -- src/components/common/UserAvatar.test.tsx to ensure there are no linting or regression errors.
```

---

## Define Scope

- 明確告訴 Claude 任務的邊界，防止其在不相關的檔案中進行不必要的修改
  - **定義操作區域**：明確指定任務發生在哪個目錄或模組
    - 例如：「你的範圍僅限於 `client/` 目錄」
  - **禁止區域**：顯式禁止觸發某些目錄
    - 例如：「不要觸發任何 `server/` 目錄下的檔案」
- 建議「依功能構建（`feature by feature`）」，而非一次性給出龐大且模糊的任務，這有助於維持架構的連貫性
  - Build-Cycle: **詳細指定需求 -> 審核計畫 -> 實作 -> 驗證測試 -> 修正 -> 確認完成**
  - **階段一：建立基礎架構與 API** — 這一步旨在建立穩定的後端基礎，確保資料能正確存取
    > 提示詞：「請參考 Blueprint 4，先為我建立專案的目錄結構（含 server/ 和 public/）。請實作後端 Node.js 伺服器的基礎，並配置 better-sqlite3 資料庫連接。請先進入計畫模式（Plan Mode）提供方案，暫不實作。我們目前的目標是先讓伺服器能正常啟動並連接資料庫。」
  - **階段二：實作核心資料操作 (CRUD) - 建立與讀取** — 在基礎穩固後，逐一添加功能模組。
    > 提示詞：「現在我們來實作筆記的 'Create' API。使用者應能透過 POST 請求發送筆記標題和內容，並存入 SQLite。實作後，請幫我寫一個簡單的 curl 測試指令，驗證資料是否已正確寫入資料庫。請確保遵循 CLAUDE.md 中的編碼規範。」
  - **階段三：開發前端顯示介面** — 將功能與使用者介面連結。
    > 提示詞：「後端 API 已驗證。現在請實作 public/index.html 的前端介面，要求使用原生的 HTML/CSS，並透過 Fetch API 調用我們先前寫好的 API，在側邊欄列出所有已儲存的筆記。請確保介面具備響應式設計。」
  - **階段四：添加進階功能（如自動儲存或刪除）** — 最後才加入優化體驗的功能。
    > 提示詞：「最後，請為筆記編輯器添加 '自動儲存' 功能。每當使用者停止輸入 2 秒後，就調用 API 更新資料庫。完成後，請測試若網路斷線時，應用程式是否能優雅地處理錯誤並提醒使用者。」

---

### 1. 檔案引用 (File references)：引導注意力

Claude Code 會按需讀取檔案，因此您必須主動引導其關注關鍵檔案以建立正確的上下文。

- **@ 符號引用**：在 CLI 中，可以使用 **`@<檔案路徑>`** 並利用 Tab 鍵自動補全，將特定檔案附加到提示詞中。
- **顯式讀取指令**：在任務開始前，要求 Claude 先讀取相關的文檔或參考實作（例如：「在實作此功能前，請先閱讀 `src/auth/middleware.js`」）。
- **CLAUDE.md 作為基石**：Claude 每次會話都會優先讀取 `CLAUDE.md`，這是存放全域檔案引用和專案概覽的最佳位置。

---

### 2. 約束條件 (Constraints)：明確的「不」

隱含的期待通常不會被滿足，因此必須將規則顯性化。

- **負向約束 (The "Don't" Section)**：在提示詞或 `CLAUDE.md` 中加入「禁止事項」，例如禁止使用特定的庫、禁止修改特定的設定檔或禁止特定的程式碼風格。
- **技術限制**：指定技術棧、資料庫類型或必須相容的瀏覽器版本。
- **計畫優先**：對於複雜任務，加入**「先不要實作」**或**「先提供計畫」**的約束，強制進入計畫模式（Plan Mode）。

---

### 3. 預期輸出格式 (Expected output format)：定義完成

告訴 Claude 最終結果應該是什麼樣子，以及如何驗證它。

- **行為規範**：描述功能具體如何表現（例如：「當用戶點擊 X 時，應出現 Y」）。
- **完成定義 (Definition of Done)**：設定明確的完成標準，如「必須通過 lint 檢查」、「必須有 100% 的測試覆蓋率」或「必須更新 `README.md`」。
- **驗證指令**：告訴 Claude 如何檢查其工作（例如：提供具體的測試指令或預期輸出結果）。

**實戰範例：結構化提示詞**

> 請參考 @auth.js，修復當 email 為空時第 42 行的 TypeError（範圍/引用）。在修復前，請先讀取 docs/security.md 中的驗證規範（引用）。請使用 vanilla JS 實作，不要引入額外庫（約束）。完成後，請編寫一個測試案例並運行 npm test 確保通過（預期格式/驗證）。
