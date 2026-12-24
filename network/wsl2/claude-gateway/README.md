# WSL2：讓 Windows 的 Claude 流量經 WSL 的 VPN 出去

2026-11-27 建置 `claude-gateway` 的完整紀錄：WSL 裡的 OpenVPN + tinyproxy + PAC。依編號閱讀。

- [01-architecture.md](01-architecture.md)：要解決的問題（直連 403）、整體架構、localhost forwarding、改了哪些檔案
- [02-pac-and-tinyproxy.md](02-pac-and-tinyproxy.md)：PAC 比對邏輯、tinyproxy 預設 config 就夠用（改了沒重啟的教訓）、PAC server 的 systemd unit
- [03-claude-code-cli-proxy.md](03-claude-code-cli-proxy.md)：Windows 版 Claude Code 不讀 PAC，用 `HTTPS_PROXY` 解決
- [04-troubleshooting.md](04-troubleshooting.md)：從近到遠的驗證步驟、HTTP 000 與 VPN 延遲、WSL 重啟、登錄檔裡的舊 proxy
- [claude-desktop-split-tunnel-plan.md](claude-desktop-split-tunnel-plan.md)：給 Claude Code 執行的原始建置 plan（分 Phase、含 checkpoint）

進度與待辦：[progress.md](progress.md)
