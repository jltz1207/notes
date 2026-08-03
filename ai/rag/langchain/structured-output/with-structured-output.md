# with\_structured\_output

## 傳統 JsonOutputParser / PydanticOutputParser的痛點

- 靠 Prompt 威脅利誘：在 Prompt 裡塞入一段密密麻麻的 JSON Schema 指令  
  （get\_format\_instructions()），求大模型一定要遵守。

- 大模型偶爾會多吐了 \`\`\`\`json的標記，或者少吐了一個大括號}\`，導致程式碼在解析階段噴出 Exception Error

- it is a Runnable

---

## Code

![][image78]  
![][image79]

[image78]: ../images/image78.png
[image79]: ../images/image79.png
