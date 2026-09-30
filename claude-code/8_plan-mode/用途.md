除了「只讀不寫」，plan mode 還有這幾個實際用途：

**1. 先對齊方向，再動手**

Claude 會先探索 codebase、提出澄清問題，最後產出一份計畫請你批准。大型重構或跨多檔案的改動特別適合用它：方向錯了只需要改計畫，不必 revert 一堆 edits。

**2. 計畫本身是可審閱的產物**

批准前可以要求修改、刪減步驟，或者直接拒絕並給回饋讓它重寫。批准時也能選擇後續 edits 要自動接受，還是逐一確認。等於一個輕量的 design review 關卡。

**3. 模型分工省成本**

`/model opusplan` 會在 plan mode 用 Opus 思考與規劃，退出 plan mode 執行時自動切到 Sonnet。推理重的部分用強模型，機械性的寫 code 用便宜模型。

**4. Context 管理**

探索階段通常會讀很多檔案、塞滿 context。計畫確定後，這份計畫就是精簡的交接文件，可以帶著它開新 session 或清掉 context 再執行。批准時是否直接提供「清 context 後執行」的選項，依版本而定（未查證）。

**5. 安全地做分析類工作**

例如熟悉陌生 codebase、評估技術方案、找 bug 根因但暫時不修。你只要結論，不希望它「順手」改東西。

**6. 設成預設或用在 headless**

- `settings.json` 裡設 `"permissions": { "defaultMode": "plan" }`，每次開 session 都從 plan mode 開始
- `claude --permission-mode plan -p "..."` 可以在 script/CI 裡做唯讀分析

實務上最有價值的是第 1、3 點：把「想清楚」和「執行」拆開，前者用你的審閱加上強模型，後者交給快的模型跑。