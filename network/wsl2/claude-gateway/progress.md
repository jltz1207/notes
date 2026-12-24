# progress

## 架構決策

- 拆成 4 篇：架構 → PAC/tinyproxy → Claude Code CLI → 疑難排解。
- 依 vault 的 `CLAUDE.md` 不加 Self-Test（和全域規則衝突，以 vault 為準）。
- 本機的香港 IP 一律寫成 `<home-ip>`，不寫實際值。

---
## 狀態

- [x] 01-architecture.md
- [x] 02-pac-and-tinyproxy.md
- [x] 03-claude-code-cli-proxy.md
- [x] 04-troubleshooting.md

---
## 待辦

- [ ] 換一台低延遲的 VPN server 後，重測 API 延遲，更新 04 <u>Section 2.3</u> 和 03 <u>Section 2.3</u>
- [ ] 實測 PAC server 讀不到時，Windows 是否退回 DIRECT（目前是推論）
- [ ] 查清楚 WSL 在 10:06 重啟的原因（是不是 idle shutdown）
- [ ] 考慮把 openvpn 改成 systemd 服務，並在 Windows 工作排程器設定登入時啟動 WSL
