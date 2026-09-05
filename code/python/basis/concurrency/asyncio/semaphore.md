## (問題) 無batch上限

```python
await asyncio.gather(*(self._llm.complete(...) for batch in batches))
```
`gather` 會把傳進去的 coroutine **全部同時**排進 event loop，沒有任何節流。`*` 那步已經把 generator 抽乾、一次生出所有 coroutine object，`gather` 就一口氣全開。

在 `_map_reduce` 的場景：如果第一輪有 500 個 batch，這行就**同時發 500 個 LLM request**。後果：

- 直接撞 LLM API 的 rate limit（429），一大批 request 一起失敗
- 短時間灌爆連線/記憶體
- 對方限流後你反而更慢

## 解決方法
要限流得自己包 `asyncio.Semaphore`：

```python
sem = asyncio.Semaphore(10)   # 最多 10 個併發

async def _guarded(self, prompt: str) -> str:
    async with sem:
        return await self._llm.complete(prompt)

# gather 改用 guarded 版
current = list(await asyncio.gather(
    *(self._guarded(_build_map_prompt(query, batch)) for batch in batches)
))
```

`Semaphore(10)` 的意思是同時最多 10 個進得去，第 11 個以後在 `async with sem` 這裡排隊，等前面有人釋放才進。