---
title: Plan：讓 Claude desktop 經 WSL2 VPN 上網，公司 app 維持直連
aliases: [split tunnel plan, Claude desktop VPN]
tags: [network, wsl2, claude-desktop, plan]
created: 2026-11-27
related: ["[[04-troubleshooting]]"]
---

# Plan：讓 Claude desktop 經 WSL2 VPN 上網，公司 app 維持直連

## 給 Claude Code 的執行規則

- 你在 **WSL2** 裡執行這份 plan。Windows 端的設定透過 `powershell.exe -NoProfile -Command "..."`（WSL interop）完成。
- 依 Phase 順序執行，每個 Phase 結束時跑完「驗證」再進下一步。驗證失敗就停下來，回報輸出，不要自行跳過。
- 標記 **⛔ CHECKPOINT** 的步驟：先把要做的變更列給使用者看，得到明確同意後才執行。
- **不要讀取或印出** VPN 帳密檔（`auth-user-pass` 指向的檔案）的內容，只檢查它存在、權限是 `600`。
- 修改任何既有設定檔前，先備份成 `<file>.bak-<yyyymmdd>`。
- 不要 commit 任何東西。
- 完成後，把實際使用的路徑、distro 名稱、port 寫進 `~/claude-gateway/README.md`。

---
## 目標架構

```mermaid
flowchart LR
  CD["Claude desktop<br/>Windows"] -->|"PAC 命中 Claude domain"| P["tinyproxy :8888<br/>WSL2"]
  P --> V["OpenVPN TCP<br/>CyberGhost"] --> I["Internet"]
  O["Outlook / Teams / SQL Server"] -->|"PAC 其他：DIRECT"| C["公司網路"]
  PAC["PAC server :8000<br/>WSL2"] -.->|"提供規則"| CD
```

- 由 PAC 決定走哪條路：只有 Claude 的 domain 進 VPN，其他流量照舊走公司網路。

| 元件 | 位置 | Port |
|---|---|---|
| OpenVPN（既有 CyberGhost config） | WSL2 | — |
| tinyproxy | WSL2 | 8888 |
| PAC server（`python3 -m http.server`） | WSL2 | 8000 |
| 系統 proxy 設定（AutoConfigURL） | Windows | — |

---
## Phase 0：盤點現況（唯讀，不改任何東西）

1. WSL 資訊：
   ```bash
   cat /etc/os-release | head -3
   wsl.exe -l -v 2>/dev/null | iconv -f utf-16le -t utf-8   # distro 名稱與版本
   ps -p 1 -o comm=                                          # systemd 或 init
   ```
2. WSL 網路模式：
   ```bash
   powershell.exe -NoProfile -Command 'Get-Content "$env:USERPROFILE\.wslconfig" -ErrorAction SilentlyContinue'
   ```
   - 沒有 `networkingMode=mirrored` → NAT 模式（預期情況），繼續。
   - 若是 `mirrored` → **停下回報**。mirrored 模式下 WSL 和 Windows 共用網路介面，現有 VPN 做法可能已經影響 Windows，需要另外討論。
   - 若 `localhostForwarding=false` → 停下回報（Windows 會連不到 WSL 的 `127.0.0.1`）。
3. 找出既有 CyberGhost OpenVPN config 與啟動方式：
   ```bash
   ls -la ~ /etc/openvpn /etc/openvpn/client 2>/dev/null | grep -iE 'ovpn|conf|cyber'
   grep -E '^(proto|remote|auth-user-pass|dev|redirect-gateway|script-security|up|down)' <找到的 .ovpn>
   history | grep -i openvpn | tail -5
   ```
   確認 `proto tcp`。記下 config 路徑與使用者平常的啟動指令。
4. **Windows 既有 proxy 設定（很重要）**：
   ```bash
   powershell.exe -NoProfile -Command 'Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" | Select-Object ProxyEnable,ProxyServer,ProxyOverride,AutoConfigURL,AutoDetect | Format-List'
   powershell.exe -NoProfile -Command 'Get-ItemProperty "HKLM:\Software\Policies\Microsoft\Windows\CurrentVersion\Internet Settings" -ErrorAction SilentlyContinue | Format-List'
   powershell.exe -NoProfile -Command 'netsh winhttp show proxy'
   ```
   - 全部空白、`ProxyEnable=0` → 情境 **A**（公司沒用 proxy），照下面 Phase 2 的 PAC 寫法。
   - 已有 `AutoConfigURL` 或 `ProxyServer` → 情境 **B**（公司有自己的 proxy/PAC）。**停下回報**：覆蓋它會讓 Outlook/Teams 斷線。Phase 2 要改成「保留公司規則、只加 Claude 規則」（見 Phase 2 情境 B）。
   - HKLM Policies 下有值 → proxy 可能被 Group Policy 鎖定，HKCU 改了也會被蓋回。停下回報。
5. 目前對外 IP（基準值）：
   ```bash
   curl -s https://ipinfo.io/json                               # WSL（VPN 連著時應為 VPN IP）
   powershell.exe -NoProfile -Command 'curl.exe -s https://ipinfo.io/json'   # Windows（應為公司 IP）
   ```

**驗證**：向使用者回報 Phase 0 摘要（distro、網路模式、ovpn 路徑、proxy 情境 A/B、兩個 IP）。

---
## Phase 1：在 WSL2 架 tinyproxy

1. 安裝（需要 VPN 已連上或 apt 可用）：
   ```bash
   sudo apt update && sudo apt install -y tinyproxy
   ```
2. 備份並修改 `/etc/tinyproxy/tinyproxy.conf`，確保以下設定（其餘保持預設）：
   ```text
   Port 8888
   Listen 0.0.0.0
   Allow 127.0.0.1
   Allow ::1
   Allow 172.16.0.0/12
   LogLevel Info
   ```
   - `Listen 0.0.0.0` 只會暴露在 WSL 的 NAT 內網，外部連不到；`Allow` 限制來源。
   - 保留預設的 `ConnectPort 443` / `ConnectPort 563`。
3. 啟動：
   ```bash
   sudo systemctl enable --now tinyproxy 2>/dev/null || sudo service tinyproxy restart
   ```

**驗證**：
```bash
ss -ltnp | grep 8888
curl -s -x http://127.0.0.1:8888 https://ipinfo.io/json                               # 應為 VPN IP
powershell.exe -NoProfile -Command 'curl.exe -s -x http://127.0.0.1:8888 https://ipinfo.io/json'   # 也應為 VPN IP
```
Windows 那行若連不上，檢查 `localhostForwarding`，再試用 WSL 的 eth0 IP（`ip -4 addr show eth0`）並回報。

---
## Phase 2：PAC 檔與 PAC server

1. 建立 `~/claude-gateway/pac/proxy.pac`。

   **情境 A（公司無 proxy）：**
   ```js
   function FindProxyForURL(url, host) {
     var claudeDomains = [
       "claude.ai",
       "claude.com",
       "anthropic.com",
       "claudeusercontent.com"
     ];
     for (var i = 0; i < claudeDomains.length; i++) {
       var d = claudeDomains[i];
       if (host === d || dnsDomainIs(host, "." + d)) {
         return "PROXY 127.0.0.1:8888";
       }
     }
     return "DIRECT";
   }
   ```

   **情境 B（公司已有 PAC）：** 下載公司 PAC 存成 `company.pac`，把公司的 `FindProxyForURL` 改名為 `companyFindProxyForURL`，在同一檔案加上：
   ```js
   function FindProxyForURL(url, host) {
     // ...上面的 claudeDomains 判斷，命中則回傳 "PROXY 127.0.0.1:8888"
     return companyFindProxyForURL(url, host);
   }
   ```
   情境 B 若公司用的是固定 `ProxyServer` 而不是 PAC，則最後一行改為 `return "PROXY <公司proxy>:<port>";`，並把 `ProxyOverride` 的例外清單翻成 `shExpMatch` 規則回傳 `DIRECT`。**寫好後給使用者看過再用。**

2. PAC server 啟動腳本 `~/claude-gateway/pac-server.sh`：
   ```bash
   #!/usr/bin/env bash
   cd "$HOME/claude-gateway/pac" || exit 1
   exec python3 -m http.server 8000 --bind 0.0.0.0
   ```
   `chmod +x`。測試時先用 `nohup ~/claude-gateway/pac-server.sh >/tmp/pac.log 2>&1 &` 跑起來。

**驗證**：
```bash
powershell.exe -NoProfile -Command 'curl.exe -s http://127.0.0.1:8000/proxy.pac'   # 應印出 PAC 內容
```

---
## Phase 3：⛔ CHECKPOINT — 套用 Windows 系統 proxy

先列給使用者：將把 `HKCU\...\Internet Settings\AutoConfigURL` 設為 `http://127.0.0.1:8000/proxy.pac`，並備份目前值。得到同意後才執行。

1. 備份：
   ```bash
   mkdir -p ~/claude-gateway/backup
   powershell.exe -NoProfile -Command 'reg export "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" "$env:USERPROFILE\inet-settings-backup.reg" /y'
   ```
2. 套用：
   ```bash
   powershell.exe -NoProfile -Command 'Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" -Name AutoConfigURL -Value "http://127.0.0.1:8000/proxy.pac"'
   ```
3. 請使用者**完全結束並重開** Claude desktop（含系統匣圖示），之後也重開 Outlook、Teams。

**驗證（請使用者動手確認，你負責整理清單）**：
- [ ] Claude desktop 能登入、能對話
- [ ] Outlook 收發信正常
- [ ] Teams 訊息、通話正常
- [ ] SQL Server 連線正常（SQL Server 用 TDS 協定，不走 HTTP proxy，理論上不受影響）
- [ ] `sudo tail -f /var/log/tinyproxy/tinyproxy.log` 看得到 `CONNECT claude.ai:443` 之類的紀錄，且**沒有**公司網域的紀錄

---
## Phase 4：補齊漏掉的 domain（視需要）

Claude desktop 可能還會連其他 domain（遙測、CDN、登入）。若 Phase 3 有功能異常：

1. 暫時把 PAC 最後的 `return "DIRECT";` 改成 `return "PROXY 127.0.0.1:8888";`（全部走 proxy），只開 Claude desktop 操作一輪。
2. 從 tinyproxy log 收集 Claude 用到的 host：
   ```bash
   sudo grep -oE 'CONNECT [^ ]+' /var/log/tinyproxy/tinyproxy.log | sort | uniq -c | sort -rn
   ```
3. 把屬於 Claude/Anthropic 的 host 加進 `claudeDomains`，PAC 改回 `DIRECT`。回報新增了哪些 domain。

---
## Phase 5：Claude Code（desktop 內建）的 proxy — 只在需要時做

Claude desktop 的 Claude Code 是 Node 程序，可能不讀系統 PAC，只認 `HTTPS_PROXY`。**只有在 Phase 3 後 desktop 裡的 Claude Code 連不上時**才做。

⛔ CHECKPOINT：先告訴使用者副作用——使用者層級的 `HTTPS_PROXY` 會讓 Windows 上其他 CLI 工具（git、pip、npm）也走 WSL proxy，WSL 沒開時它們會失敗。`NO_PROXY` 需要填公司內網 domain（請使用者提供）。

```bash
powershell.exe -NoProfile -Command '[Environment]::SetEnvironmentVariable("HTTPS_PROXY","http://127.0.0.1:8888","User")'
powershell.exe -NoProfile -Command '[Environment]::SetEnvironmentVariable("NO_PROXY","localhost,127.0.0.1,<公司domain>","User")'
```
設完需重開 Claude desktop。

---
## Phase 6：開機自動啟動

WSL 在沒有程序執行時會自動關閉，所以要讓一個前景程序撐住它（推論：前景執行的 `openvpn` 可以撐住 WSL 不被回收，需實測）。

1. 建立 `/usr/local/bin/claude-gateway.sh`（root 擁有，`chmod 755`）：
   ```bash
   #!/usr/bin/env bash
   set -u
   OVPN_CONFIG="<Phase 0 找到的 .ovpn 路徑>"
   USER_HOME="/home/<使用者>"

   # start proxy
   systemctl start tinyproxy 2>/dev/null || service tinyproxy start

   # start PAC server as the normal user
   sudo -u <使用者> nohup "$USER_HOME/claude-gateway/pac-server.sh" >/tmp/pac.log 2>&1 &

   # run VPN in foreground: keeps the WSL instance alive
   exec openvpn --config "$OVPN_CONFIG"
   ```
   若使用者原本啟動 VPN 的方式不同（例如額外參數、`update-resolv-conf`），沿用原本的參數。
2. ⛔ CHECKPOINT：建立 Windows 工作排程器任務（登入時執行、隱藏視窗）：
   ```bash
   powershell.exe -NoProfile -Command '
   $a = New-ScheduledTaskAction -Execute "wsl.exe" -Argument "-d <distro> -u root -- /usr/local/bin/claude-gateway.sh"
   $t = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
   $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit 0
   Register-ScheduledTask -TaskName "ClaudeGateway" -Action $a -Trigger $t -Settings $s -Description "WSL2 VPN + proxy for Claude desktop"'
   ```
3. 若使用者原本是在 WSL 終端機手動連 VPN，提醒他：之後改由這個任務啟動，不要再手動開第二個 openvpn。

**驗證**：請使用者登出再登入（或 `Start-ScheduledTask ClaudeGateway`），不開任何 WSL 終端機，等 30 秒後：
```bash
powershell.exe -NoProfile -Command 'curl.exe -s -x http://127.0.0.1:8888 https://ipinfo.io/json; curl.exe -s http://127.0.0.1:8000/proxy.pac | Select-Object -First 3'
```
等 5 分鐘再測一次，確認 WSL 沒被自動關閉。

---
## Phase 7：撰寫 README 與 rollback 指令

建立 `~/claude-gateway/README.md`，內容包括：實際路徑、distro、port、PAC domain 清單、如何查 log、以及以下 rollback：

```bash
# 1. 移除系統 PAC 設定
powershell.exe -NoProfile -Command 'Remove-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" -Name AutoConfigURL'
#    或還原備份：reg import "%USERPROFILE%\inet-settings-backup.reg"
# 2. 移除環境變數（若 Phase 5 有設）
powershell.exe -NoProfile -Command '[Environment]::SetEnvironmentVariable("HTTPS_PROXY",$null,"User"); [Environment]::SetEnvironmentVariable("NO_PROXY",$null,"User")'
# 3. 移除排程任務
powershell.exe -NoProfile -Command 'Unregister-ScheduledTask -TaskName ClaudeGateway -Confirm:$false'
# 4. 停用 tinyproxy
sudo systemctl disable --now tinyproxy
```

---
## 已知風險與注意事項

- **WSL 沒在跑時**：PAC server 連不到，Windows 會退回直連，Claude desktop 會連不上，但公司 app 不受影響。
- **公司 IT 政策**：修改系統 proxy、在公司網路跑 VPN 可能違反公司規定，請使用者自行確認。
- **服務條款**：香港不在 Anthropic 支援地區內，用 VPN 存取可能違反 Anthropic 服務條款。
- **未查證項目**：Claude desktop（Electron）是否完整遵守 Windows PAC；前景 `openvpn` 能否撐住 WSL 不被回收。兩者都以 Phase 3、Phase 6 的驗證結果為準。
