# Multi-Stage Build

## Multi-Stage build

| Problem（in Single stage) 你在開發 Python 或是 LangGraph 智能體時，為了安裝一些特定的套件（例如需要編譯 C++ 的套件，或機器學習相關的工具），系統必須先安裝 `gcc`、`g++`、`make`、`git` 等一大堆幾百 MB 的編譯工具。 如果直接打包： 這些編譯工具會一起留在最終的 Image 裡。你的 Image 體積可能會飆到 1.5 GB。 正式環境的災難： 真正運行程式時，根本不需要 `gcc` 或 `git`！把這些東西留在線上，不僅浪費硬碟和頻寬，還等於幫駭客準備好了完美的「現場編譯攻擊工具」。 ![][image102] |
| :---- |

- gcc \-\> 用來compile C語言的code (package當中有 用C寫的）

	

| 完整版 (e.x. python3.11) `gcc`、`g++`、`make`、`git` 等全套重型編譯工具通通預裝（Pre-installed）好 但需要1GB用量 （大缺點） 什麽時候要下載gcc等tools 看有沒有error message ![][image103] |
| :---- |

---

## Solution

**第一Stage（Builder 階段，重型工廠）：** 採用配備齊全的重型環境（例如 `python:3.11` 全功能版），把 `gcc` 拔起來，把所有套件下載並編譯成 `.whl` 或二進位檔案。  
**第二Stage（Final 階段，極簡毛胚屋）：** 換一個全新的、乾淨的極小 Image。然後用一句 `COPY --from=builder`，**只把第一階段編譯好的成品搬過來**，工廠裡那些幾百 MB 的廢料和編譯工具全部丟棄！

兩個階段分別為兩個Stage

- copy 后即棄 builder Stage  
- 每個stage中，有很多Image Layers  
  ![][image104]  
  


| 爲什麽不在同一個空間内解決？Layered File System  ![][image105] Layer 3 的「刪除」動作，在底層本質上只是在 `gcc` 檔案上面貼一張「隱形貼紙（Whiteout file）」，告訴系統說：「以後使用者來看的時候，假裝看不到這個檔案喔！」  這個 Image 打包推上 `devapptunn1` 伺服器時，Docker 會把 Layer 1、Layer 2、Layer 3 通通打包帶走 最終容量計算：`100MB (底座) + 300MB (活在 Layer 1 的 gcc) + 50MB (套件) = 450 MB`  爲什麽兩個Stage能解決？ ![][image106] |
| :---- |

![][image107]

---

[image102]: ../images/image102.png
[image103]: ../images/image103.png
[image104]: ../images/image104.png
[image105]: ../images/image105.png
[image106]: ../images/image106.png
[image107]: ../images/image107.png
