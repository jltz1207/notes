---
title: 公司網路看得到我什麼
aliases: [company network monitoring, TLS inspection, SSL decryption, SNI, corporate proxy, MITM]
tags: [networking, tls, https, dns, proxy, privacy]
created: 2026-11-12
related: ["[[04-networking]]", "[[01-VPC-Basics]]", "[[03-Security-Groups]]"]
---

# 公司網路看得到我什麼

> 查證日期：2026-11-12 ｜ 實測環境：Windows 11 Home 10.0.26300、curl 8.21.0（schannel）、Python 3.14.6（`ssl` module + `MemoryBIO`，自己寫的腳本 `tls_wire.py`，不在 vault 內）、`nslookup`、`netsh`。
> **實測**的部分：<u>Section 2.1</u> 的 HTTP request / response、<u>Section 2.2</u> 的 DNS 和 TLS bytes、<u>Section 2.3</u> 的真 certificate、<u>Section 4.1</u> 到 <u>Section 4.3</u>。
> **沒有實測**的部分：真正的 TLS inspection（手上沒有公司 proxy），以及 endpoint agent 的記錄內容。這些段落用同一個 request 寫成**示意**，並逐一標明。推論的地方標「推論」。
> 用 PowerShell 讀 root CA 清單的檢查被 auto mode 擋下，沒有執行。

---
## TL;DR

- 公司能看到多少，取決於**你的裝置上被裝了什麼**，不是你連的是哪個 Wi-Fi。
- 有 4 種情況，公司看到的資料一層比一層多：
    - **HTTP**：全部看得到。
    - **HTTPS**：看得到 domain（從 DNS query 和 SNI 得知）、IP、時間、流量大小。看不到 URL path 和內容。
    - **HTTPS + TLS inspection**：公司電腦裝了公司的 root CA，proxy 冒充網站，把 HTTPS 解開。URL、內容、cookie 都看得到。
    - **Endpoint agent / MDM**：在加密之前就在你的電腦上看。VPN、無痕模式都沒用。
- 實測同一個搜尋 `請假理由`：
    - 1521 bytes 的 `ClientHello` 裡，第 130 byte 開始是明文的 `www.google.com`。
    - 加密後的 request 是 168 bytes，裡面找不到 `search`，也找不到 `google`。
- 檢查方法：看 certificate 的 **Issuer**。這台電腦實測到的是 `Google Trust Services / WE2`，代表**測量當下，這個網路沒有對 `www.google.com` 做 TLS inspection**。
    - 這個方法查不到本機的 agent。
    - `netsh` 和 `curl -v` 的結果都不足以下判斷，見 <u>Section 4.1</u>、<u>Section 4.2</u>。

---
## 1. 你的資料經過哪些地方

### 1.1 為什麼要注意

很多人以為「網址有鎖頭 = 公司看不到」，或者「開無痕模式 = 公司看不到」。這兩個說法都只在特定情況下成立。

整篇用同一個例子：

> 你在公司電腦用 Chrome 打開 `https://www.google.com/search?q=請假理由`。

接下來每一節都回答同一個問題：這個 request 的哪些部分會被公司看到？

---
### 1.2 圖解

```mermaid
flowchart LR
    A["① 公司電腦 10.62.225.145<br>Chrome 開 www.google.com/search?q=請假理由"] -->|"問 www.google.com 的 IP"| B["② DNS server<br>10.0.0.243"]
    A -->|"TCP 443"| C["③ 公司 Firewall / Proxy<br>Zscaler、Palo Alto、Fortinet"]
    C --> D["ISP"]
    D --> E["www.google.com<br>142.251.150.119"]
    A -.->|"④ 本機 agent 可直接讀"| F["Endpoint agent / MDM<br>Intune、CrowdStrike"]
```

- 公司可以在 ②、③、④ 這 3 個位置觀察你。
- ② 和 ③ 在網路上，只看得到「經過的封包」。④ 在你的電腦裡面，看得到加密之前的東西。
- `10.62.225.145`、`10.0.0.243`、`142.251.150.119` 都是 <u>Section 2.2</u> 的實測值。③ 的廠商名稱是示意。

---
## 2. 四種情況，公司各看到什麼

### 2.1 HTTP：沒有加密

如果網址是 `http://`，request 和 response 都是明文的文字，直接放在 TCP 封包裡傳送。③ 的 firewall 把封包接起來，就能逐字讀到內容。

**實測**：用 curl 對 port 80 送出同一個搜尋（`curl -v "http://www.google.com/search?q=..."`）。Google 沒有把它轉到 HTTPS，而是直接回了 `200 OK`。

Request（`>` 開頭是 curl 送出去的內容）：

```text
* Established connection to www.google.com (142.251.155.119 port 80) from 10.62.225.145 port 18561
> GET /search?q=%E8%AB%8B%E5%81%87%E7%90%86%E7%94%B1 HTTP/1.1
> Host: www.google.com
> User-Agent: curl/8.21.0
> Accept: */*
>
```

逐行來看，firewall 從每一行能讀到什麼：

- `port 80`：目的地 port 是 80，不是 443，代表這條連線**沒有 TLS**。
- `GET /search?q=...`：**method** 是 `GET`，**path** 是 `/search`，**query string** 是 `q=` 後面那串，也就是你搜尋的字。
- `Host: www.google.com`：要連哪個網站。
- `User-Agent: curl/8.21.0`：發出 request 的程式和版本。
- 最後的空行：表示 header 結束。`GET` 沒有 body，所以 request 到這裡就結束了。

<br/>

> **`%E8%AB%8B%E5%81%87%E7%90%86%E7%94%B1` 是什麼**：
> URL 裡不能直接放中文，所以會先把每個字轉成 UTF-8 bytes，每個 byte 再寫成 `%` 加兩位 hex。這叫 **percent-encoding**（URL encoding）。
> 「請假理由」4 個字，每個字是 3 個 bytes（**實測**，Python `str.encode('utf-8')`）：
>
> ```text
> 請 → E8 AB 8B → %E8%AB%8B
> 假 → E5 81 87 → %E5%81%87
> 理 → E7 90 86 → %E7%90%86
> 由 → E7 94 B1 → %E7%94%B1
> ```
>
> 這只是**編碼，不是加密**。任何人用 `urllib.parse.unquote()` 一行就能轉回「請假理由」（**實測**）。Firewall 解碼也同樣容易。

Response（`<` 開頭是 Google 回傳的內容，**實測**節錄，cookie 值已截短）：

```text
< HTTP/1.1 200 OK
< Content-Type: text/html; charset=ISO-8859-1
< Date: Thu, 12 Nov 2026 15:09:44 GMT
< Server: gws
< Set-Cookie: __Secure-STRP=ABNhA6jedW46...; expires=Thu, 12-Nov-2026 15:14:44 GMT; path=/; domain=.google.com; Secure; SameSite=strict
< Set-Cookie: AEC=Aaa9EJpiZY57...; expires=Tue, 11-May-2027 15:09:44 GMT; path=/; domain=.google.com; Secure; HttpOnly; SameSite=lax
< Set-Cookie: NID=CvgBCAESqgEBM9AglxEy...; expires=Fri, 14-May-2027 15:09:44 GMT; path=/; domain=.google.com; HttpOnly
< Transfer-Encoding: chunked
```

- `200 OK` 之後，搜尋結果的 HTML 也是明文傳回來的。所以公司不只看到你搜了什麼，也看到 Google 給你的結果。
- 3 個 `Set-Cookie` 的值，firewall 全都看得一清二楚。
- 注意 `Secure` 這個 flag：`__Secure-STRP` 和 `AEC` 有，`NID` 沒有。<u>Section 2.3</u> 會用到這個差別。

<br/>

> **`Secure` flag 是什麼**：
> 帶 `Secure` 的 cookie，browser 只會在 HTTPS 連線裡送出，走 `http://` 時不會送（引自 cookie 規格 RFC 6265，未實測）。
> 所以下面 Chrome 走 HTTP 的 request 只會帶 `NID`。

用 Chrome 打開同一個網址時，request 會多出很多 header。下面是**示意**，Chrome 版本號不是實測值；`NID` 就是上面 response 發的那個 cookie：

```text
GET /search?q=%E8%AB%8B%E5%81%87%E7%90%86%E7%94%B1 HTTP/1.1
Host: www.google.com
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36
Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8
Accept-Language: zh-HK,zh-TW;q=0.9,en;q=0.8
Referer: http://www.google.com/
Cookie: NID=CvgBCAESqgEBM9AglxEy...
Connection: keep-alive

```

| Header | 這次的值 | 公司從這行知道什麼 |
|---|---|---|
| `GET` 那一行 | `/search?q=請假理由` | 你搜尋了什麼 |
| `User-Agent` | `Windows NT 10.0`、`Chrome/142` | 作業系統和 browser 版本 |
| `Accept-Language` | `zh-HK,zh-TW` | 你偏好的語言 |
| `Referer` | `http://www.google.com/` | 你是從哪一頁點過來的 |
| `Cookie` | `NID=...` | 你在 Google 的識別碼。拿到它就能把同一個人的不同搜尋串在一起；如果是登入 cookie，甚至可以冒充你登入（**session hijacking**） |

> ③ 的 firewall 能讀到每一個字：URL、每個 header、cookie，以及 response 回來的內容。

如果是 `POST` 表單（例如登入頁），帳號密碼會放在 header 之後的 body 裡，同樣是明文。

現在主流網站都強制使用 HTTPS，所以這個情況主要出現在舊的內部系統。Google 對 port 80 仍然回 `200 OK`（見上面的實測），但 Chrome 預設會先把網址升級成 HTTPS 再連（未實測），所以平常用 browser 不會走到這一步。

---
### 2.2 HTTPS，沒有 TLS inspection

HTTPS 是在 HTTP 外面包一層 **TLS（Transport Layer Security）** 加密。<u>Section 2.1</u> 那整段 request 都會被包在加密層裡面。

但同一個搜尋要真的送出去，會依序發生 4 件事。前 3 件在加密建立之前，所以是明文：

```mermaid
sequenceDiagram
    participant PC as 公司電腦 10.62.225.145
    participant DNS as DNS server 10.0.0.243
    participant G as www.google.com 142.251.150.119
    PC->>DNS: ① www.google.com 的 IP 是什麼？（明文）
    DNS-->>PC: 142.251.150.119 等 8 個 IPv4
    PC->>G: ② TCP 連線，port 19740 到 443（IP 和 port 明文）
    PC->>G: ③ ClientHello 1521 bytes，SNI = www.google.com（明文）
    G-->>PC: ServerHello 與 certificate，之後全部加密
    PC->>G: ④ 加密後的 GET /search?q=請假理由，168 bytes
```

- ①②③ 每一步都會被 ② 或 ③ 看到，但沒有一步帶著 `/search?q=請假理由`。
- 圖裡的 IP、port 和 bytes 都是下面的實測值。

以下逐步看每一個實測結果。

**① DNS query**（**實測**，`nslookup www.google.com`，節錄）：

```text
Server:  a86dec71673e
Address:  10.0.0.243

Name:    www.google.com
Addresses:  ...
	  142.251.150.119
	  142.251.151.119
	  ...
```

- 回答這個查詢的是 `10.0.0.243`，一台內部網路的 DNS server。
- **推論**：這台 server 知道「`10.62.225.145` 在這個時間問了 `www.google.com`」。如果它是公司的 server，公司就有這筆記錄。
- `www.google.com` 一次回了 8 個 IPv4，每次連線可能挑不同的一個。所以本篇會出現 `.150`、`.151`、`.155` 三個 IP，它們都是 Google。

**② TCP 連線**（**實測**，Python 腳本印出的 socket 兩端）：

```text
TCP: ('10.62.225.145', 19740) -> ('142.251.150.119', 443)
```

- 每個封包的 header 都寫著這 4 個值。不需要解密，任何經過的設備都讀得到。

**③ ClientHello 裡的 SNI**（**實測**）

腳本攔下 TLS 送出的第一個封包，在裡面搜尋 `www.google.com` 這串 bytes：

```text
== ClientHello (first record sent): 1521 bytes
record type 0x16, handshake type 0x01
SNI found at offset 130 : 00 00 00 13 00 11 00 00 0e 77 77 77 2e 67 6f 6f 67 6c 65 2e 63 6f 6d
as ASCII: www.google.com
'search' present in ClientHello? False
```

- `0x16` 代表這是 TLS 的 handshake record，`0x01` 代表它是 `ClientHello`。
- 第 130 byte 開始就是 SNI extension，逐欄拆開如下：

```text
00 00     → extension type 0 = server_name（SNI）
00 13     → 這個 extension 長 0x13 = 19 bytes
00 11     → 名稱清單長 0x11 = 17 bytes
00        → 名稱類型 0 = host_name
00 0e     → 名稱長 0x0e = 14 bytes
77 77 77 2e 67 6f 6f 67 6c 65 2e 63 6f 6d → "www.google.com"（14 bytes）
```

- 長度可以對得上：
    - 名稱清單：1（類型）+ 2（名稱長）+ 14（名稱）= 17 = `0x11`
    - 整個 extension：2（清單長）+ 17（清單）= 19 = `0x13`
- `'search' present? False`：整個 `ClientHello` 裡**沒有** `search`，只有 domain。

<br/>

> **為什麼 SNI 必須是明文**：
> 同一個 IP 上可能架著幾百個網站。Server 要先知道你要連哪個網站，才能拿出對應的 certificate 來做 TLS handshake。
> 這時加密還沒建立，所以 domain 只能用明文告訴 server。
> 新的 **ECH（Encrypted Client Hello）** 可以把 SNI 也加密，見 <u>Section 5.2</u>。

**④ 加密後的 request**（**實測**）

Handshake 完成後，腳本送出一個和 <u>Section 2.1</u> 類似的 request（`User-Agent` 改成 `python-ssl-demo`，加了 `Connection: close`），比較加密前後的樣子：

```text
== Negotiated: TLSv1.3 TLS_AES_256_GCM_SHA384
== Plaintext request: 146 bytes
== On the wire      : 168 bytes
record header: 17 03 03 00 a3
first 48 bytes: 17 03 03 00 a3 b0 c6 90 dc ce d4 98 93 3d 68 ab 4b a5 7c a8 cf cd c7 1b c0 96 8a 4e 9d 8b df ea 53 20 bd 61 38 87 b2 4d 12 b6 95 6c 0e bc d3 50
'search' visible on wire? False | 'google' visible? False
```

- 前 5 bytes `17 03 03 00 a3` 是明文的 record header：
    - `17`：record 類型是 application data
    - `03 03`：版本欄位（TLS 1.3 為了相容性，這裡固定寫 1.2 的值）
    - `00 a3`：後面接著 0xa3 = 163 bytes 的加密資料
- 之後的 `b0 c6 90 dc ...` 就是加密後的 `GET /search?q=請假理由 ...`，看起來是隨機的 bytes。
- 在這 168 bytes 裡，`search` 和 `google` 都找不到。

<br/>

> **146 bytes 為什麼變成 168 bytes**：
> TLS 1.3 加密一段資料時會多加兩樣東西：
> - 1 byte 的**內部類型**：說明解密後是哪一種資料
> - 16 bytes 的 **authentication tag**：AES-GCM 用它來驗證資料沒有被竄改
>
> 加起來就是：
>
> ```text
> 加密部分 = 146（request）+ 1（內部類型）+ 16（tag）= 163 = 0xa3
> 整個 record = 5（header）+ 163 = 168
> ```
>
> **推論**：加密只多了 22 bytes，所以封包大小幾乎等於原文大小。Firewall 看不到內容，但看得到「這個 request 大約 146 bytes」。

綜合 ① 到 ④，③ 的 firewall 能記錄到的大概是這樣。格式和時間是**示意**；IP、port、SNI、168 bytes 是實測值；response 大小沒有量：

```text
時間      來源                  目的地                SNI             request    response
15:20:01  10.62.225.145:19740 → 142.251.150.119:443  www.google.com  168 bytes  （未量）
```

拿 <u>Section 2.1</u> 的 Chrome request 逐行對照，看哪些還留著：

| Chrome request 那一行 | HTTP（<u>Section 2.1</u>） | HTTPS |
|---|---|---|
| `GET /search?q=請假理由` | ✅ 看得到 | ❌ 在 168 bytes 加密資料裡 |
| `Host: www.google.com` | ✅ | ⚠️ 這行本身被加密了，但 DNS query 和 SNI 已經洩漏同樣的資訊 |
| `User-Agent`、`Accept-Language` | ✅ | ❌ |
| `Referer` | ✅ | ❌ |
| `Cookie: NID=...` | ✅ | ❌ |
| request 大小 | ✅ | ⚠️ 168 bytes，約等於原文 |

> 公司知道「什麼時候、去了哪個 domain、傳了多少」，但不知道「在裡面做了什麼」。

---
### 2.3 HTTPS + TLS inspection

TLS inspection 也叫 **SSL decryption**，是大公司最常見的做法。它要先解決一個問題：

**<u>Section 2.2</u> 的 168 bytes 明明是加密的，proxy 怎麼解得開？**

答案是：它不是去破解加密，而是**讓你的電腦信任 proxy 冒充的網站**。

<br/>

> **Root CA 是什麼**：
> 網站的 certificate 要由 **CA（Certificate Authority，憑證機構）** 簽發，browser 才會信任。
> 每台電腦都內建一份「我信任哪些 root CA」的清單，例如 Google Trust Services、DigiCert、Let's Encrypt 的 ISRG Root。
> 只要一張 certificate 能往上追溯到清單裡的某個 root CA，browser 就會顯示鎖頭，不會有任何警告。

公司的做法分 3 步：

1. 透過 Group Policy 或 MDM，把**公司自己的 root CA** 加進你電腦的信任清單。這一步你通常不會察覺。
2. 你連 `www.google.com` 時，③ 的 proxy 攔下連線，用公司 CA **即場簽發一張假的 `www.google.com` certificate** 給你。
3. 因為 Chrome 信任公司 CA，所以不會跳出警告。Proxy 就這樣在中間拿到明文。

真假兩張 certificate 放在一起比較。真的那張是**實測**（<u>Section 2.2</u> 的腳本用 `getpeercert()` 讀出），假的那張是**示意**：

| 欄位 | 真的（Google 發的，實測） | 假的（公司 proxy 即場簽的，示意） |
|---|---|---|
| Subject | `CN=www.google.com` | `CN=www.google.com`（一模一樣） |
| Issuer | `O=Google Trust Services, CN=WE2` | `O=Contoso Corp, CN=Contoso SSL Inspection CA` |
| Chrome 顯示 | 🔒 鎖頭 | 🔒 鎖頭（因為公司 CA 在信任清單裡） |

> 兩張 certificate 唯一的差別在 **Issuer**。這也是 <u>Section 4.3</u> 檢查方法的根據。

整個流程套在同一個搜尋上（示意，未實測）：

```mermaid
sequenceDiagram
    participant PC as 公司電腦 Chrome
    participant P as 公司 Proxy
    participant G as www.google.com
    PC->>P: ① ClientHello，SNI = www.google.com
    P-->>PC: ② 假 certificate，Issuer = Contoso SSL Inspection CA
    P->>G: ③ Proxy 另開一條 TLS 連線
    G-->>P: ④ 真 certificate，Issuer = Google Trust Services WE2
    PC->>P: ⑤ GET /search?q=請假理由，用 ② 的金鑰加密
    Note over P: ⑥ 解密後看到完整 request 和 3 個 cookie
    P->>G: ⑦ 用 ③ 的金鑰重新加密，轉送給 Google
    G-->>P: ⑧ 搜尋結果 HTML
    P-->>PC: ⑨ 檢查完再加密送回
```

- 你和 Google 之間其實是**兩條 TLS 連線**：① 到 ② 是你和 proxy 之間，③ 到 ④ 是 proxy 和 Google 之間。Proxy 夾在中間，所以這就是 **MITM（Man-in-the-Middle）**，只是你的電腦「合法地」信任了它。
- 在 ⑤ 這一步，Chrome 以為自己在和 Google 加密通訊，其實金鑰是和 proxy 協商出來的。

⑥ 這一步 proxy 看到的 request（示意，cookie 值取自 <u>Section 2.1</u> 的實測 response）：

```text
GET /search?q=%E8%AB%8B%E5%81%87%E7%90%86%E7%94%B1 HTTP/1.1
Host: www.google.com
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) ... Chrome/142.0.0.0 Safari/537.36
Accept-Language: zh-HK,zh-TW;q=0.9,en;q=0.8
Referer: https://www.google.com/
Cookie: NID=CvgBCAESqgEBM9AglxEy...; AEC=Aaa9EJpiZY57...; __Secure-STRP=ABNhA6jedW46...
```

- 這和 <u>Section 2.1</u> 的 HTTP 版本幾乎一樣，但 **cookie 比 HTTP 時還多**：
    - HTTP 時只有 `NID`。
    - 走 HTTPS，Chrome 會連同帶 `Secure` flag 的 `AEC`、`__Secure-STRP` 一起送出，proxy 解密後全都看得到。
- **推論**（依據 <u>Section 2.1</u> 實測到的 `Secure` flag 和 cookie 規格）：在 TLS inspection 底下，proxy 看到的比純 HTTP 還完整。

Proxy 最後寫進 log 的大概是這樣（示意，欄位依廠商而不同）：

```text
時間      使用者           URL                                       類別            動作   bytes
15:20:01  CORP\jason       https://www.google.com/search?q=請假理由   Search Engines  允許   168 / 85,312
```

- `使用者` 不是從封包得來的。Proxy 會透過公司的 AD（Active Directory）登入記錄或 proxy 認證，把 `10.62.225.145` 對應到你的帳號。
- `URL` 已經解碼成「請假理由」，就是 <u>Section 2.1</u> percent-encoding 那一步反過來做。
- ⑥ 這一步通常還會做掃毒，以及 **DLP（Data Loss Prevention，防止資料外洩）** 檢查，例如阻擋把客戶資料上傳到私人雲端硬碟。

> [!warning] 鎖頭不等於公司看不到
> 在 TLS inspection 底下，Chrome 照樣顯示鎖頭，沒有任何警告。`/search?q=請假理由`、全部 cookie、你在表單輸入的內容，proxy 都看得到明文。

通常不會被解密的例外（各公司設定不同，**未實測**）：

- **Bypass list**：銀行、醫療、政府網站常被設成不解密，原因是法規或隱私考量。對這些網站，proxy 只看得到 <u>Section 2.2</u> 那一層。
- **Certificate pinning 的 app**：有些 app 只接受特定的 certificate，看到公司 CA 簽的 certificate 會直接拒絕連線。公司為了不讓這些 app 壞掉，通常會把它們放進 bypass list。
- **QUIC / HTTP/3**：走 UDP 443，很多 proxy 解不開。常見做法是直接封鎖 UDP 443，逼 browser 退回 TCP + TLS，也就是 <u>Section 2.2</u> 那種連線，才能進行 inspection。

---
### 2.4 Endpoint agent / MDM

公司電腦上常會裝這類軟體：

- **MDM（Mobile Device Management）**，例如 Microsoft Intune：派送設定、安裝軟體、遠端清除資料。<u>Section 2.3</u> 的 root CA 通常也是由 MDM 派送的。
- **EDR（Endpoint Detection and Response）**，例如 CrowdStrike、Microsoft Defender for Endpoint：記錄 process、檔案、網路連線，用來偵測惡意行為。
- **DLP / 員工監控軟體**：有些會截圖、記錄視窗標題、剪貼簿或按鍵。

這些軟體跑在你的電腦裡，位置在 <u>Section 1.2</u> 的 ④。它們看到資料的時候，資料**還沒被加密**，所以不需要做 <u>Section 2.3</u> 那一套。

同一個搜尋，在不同軟體裡可能留下的記錄（全部是**示意**，實際欄位依產品和設定而不同）：

**EDR 的網路事件**：記錄「哪個 process 連去哪裡」

```text
process      chrome.exe（PID 8124）
user         CORP\jason
dns_query    www.google.com → 142.251.150.119
connection   10.62.225.145:19740 → 142.251.150.119:443
```

- 這和 <u>Section 2.2</u> 網路上看到的差不多，但**多了 process 和使用者**。公司知道是 Chrome 連的，不是別的程式。
- 一般的 EDR 網路事件不包含 URL path。

**監控軟體記錄的視窗標題**：

```text
15:20:02  chrome.exe  「請假理由 - Google 搜尋」
```

- Chrome 會把搜尋字放進分頁標題。只要軟體記錄視窗標題，**不用解密任何封包**就拿到「請假理由」。

**截圖 / 按鍵記錄**：

- 截圖會拍下整個搜尋結果頁。
- 按鍵記錄會記下你輸入的字。

把三個觀察位置放在一起，同一個 request 各看到哪些部分：

| 這個 request 的哪部分 | ② DNS / ③ Firewall（HTTPS） | ③ Proxy（TLS inspection） | ④ 本機 agent |
|---|---|---|---|
| `www.google.com` | ✅ | ✅ | ✅ |
| `請假理由` | ❌ | ✅ | ✅（視窗標題、截圖） |
| 3 個 cookie | ❌ | ✅ | 視軟體而定 |
| 是哪個程式發出的（`chrome.exe`） | ❌ | ❌ | ✅ |
| 搜尋結果畫面 | ❌ | ✅（HTML） | ✅（截圖） |

> 對公司電腦來說，加密、VPN、無痕模式都擋不住 ④。無痕模式只是不在本機留下瀏覽記錄。

---
### 2.5 總整理

| 公司能看到的 | HTTP | HTTPS | HTTPS + TLS inspection | Endpoint agent |
|---|---|---|---|---|
| 連去哪個 domain（`www.google.com`） | ✅ | ✅（DNS、SNI） | ✅ | ✅ |
| 完整 URL（`/search?q=請假理由`） | ✅ | ❌ | ✅ | ✅ |
| Header 和 cookie | ✅（只有 `NID`） | ❌ | ✅（3 個都有） | 視軟體而定 |
| 網頁和表單內容 | ✅ | ❌ | ✅ | ✅ |
| 密碼 | ✅ | ❌ | ✅ | 視軟體而定 |
| 螢幕、本機檔案 | ❌ | ❌ | ❌ | 視軟體而定 |

---
## 3. 用自己的手機連公司 Wi-Fi

### 3.1 公司通常只看到 metadata

**推論**（依據 <u>Section 2.3</u> 的機制，未實測）：公司通常只看到 <u>Section 2.2</u> 那一層。

用手機的 Chrome 搜尋同一個 `請假理由`：

- 你的手機沒有裝公司的 root CA。
- 如果 proxy 想做 TLS inspection，手機收到的會是 Issuer 為 `Contoso SSL Inspection CA` 的假 certificate，但手機不信任這個 CA。
- 結果是 Chrome 直接擋下，顯示 `NET::ERR_CERT_AUTHORITY_INVALID`。它不會靜悄悄地被解密。
- 所以公司的 log 只會有 <u>Section 2.2</u> 那一行：`www.google.com`、IP、時間、bytes。

---
### 3.2 例外

- 你曾經**安裝公司給的 profile 或 certificate**，例如為了收公司 email 而登記了 MDM。這種情況下要看 profile 的內容，可能已經回到 <u>Section 2.3</u> 的情況。
- 用帳號登入 Wi-Fi（captive portal 或 802.1X）時，公司可以把 <u>Section 2.2</u> 的 metadata 和**你的身分**對應起來。同一行 log 會變成這樣（示意）：

```text
時間      使用者      裝置       目的地                SNI             request
15:20:01  jason       手機 MAC   142.251.150.119:443   www.google.com  168 bytes
```

- `請假理由` 仍然不在裡面，但「誰在什麼時間用 Google」已經和你的帳號綁在一起了。

---
## 4. 實測：這台電腦

### 4.1 `netsh winhttp show proxy`

**實測**：

```text
Current WinHTTP proxy settings:

    Direct access (no proxy server).
```

這個結果的意思是：WinHTTP 沒有設定 proxy。但**不能據此判斷沒有 proxy**，原因有兩個：

- Windows 有兩套 proxy 設定。**WinHTTP** 主要給系統服務使用；Chrome、Edge 讀的是使用者層級的設定（「設定 → 網路 → Proxy」或 PAC 檔）。這次只查了前者。
- 很多公司用的是 **transparent proxy**：firewall 直接在網路路徑上攔截流量，你的電腦**完全不需要任何 proxy 設定**。

> [!note] 負面結果
> `Direct access` 只證明 WinHTTP 沒有設定 explicit proxy，不能證明沒有 TLS inspection。

---
### 4.2 `curl -v https://www.google.com`

**實測**（節錄）：

```text
* Host www.google.com:443 was resolved.
* IPv4: 142.251.151.119, 142.251.150.119, 142.251.152.119, ...
* ALPN: curl offers http/1.1
* ALPN: server accepted http/1.1
* Established connection to www.google.com (142.251.151.119 port 443) from 10.62.225.145 port 10075
> GET / HTTP/1.1
> Host: www.google.com
< HTTP/1.1 200 OK
```

逐行來看：

- `was resolved`：DNS query 送出了，也就是 <u>Section 2.2</u> 的 ①。
- `from 10.62.225.145`：你的電腦拿到的是 **private IP**。
- `GET / HTTP/1.1`、`Host: www.google.com`：這兩行是在 TLS 建立**之後**才送出的，在網路上是加密狀態，也就是 <u>Section 2.2</u> 的 ④。curl 印得出來，是因為它就是加密的那一端。

<br/>

> **`10.x.x.x` 代表什麼**：
> `10.0.0.0/8`、`172.16.0.0/12`、`192.168.0.0/16` 是保留給內部網路的 **private IP**，在 internet 上無法直接連到。
> 封包離開這個網路時，router 會用 **NAT（Network Address Translation）** 把來源換成一個 public IP。所以 Google 看到的是公司（或 ISP）的 public IP，看不到 `10.62.225.145`。
> 這個結果只能說明你在某個 NAT 後面，**不能判斷這是公司網路還是家用網路**。

<br/>

> [!note] 負面結果：這個輸出看不出有沒有 TLS inspection
> - Windows 上的 curl 用 **schannel**，會信任 Windows 的 root CA 清單。就算有公司 CA 簽的假 certificate，handshake 一樣會成功，同樣會得到 `200 OK`。
> - schannel 版本的 `curl -v` **不會印出 certificate 的 Issuer**，所以無法從這裡讀到 <u>Section 2.3</u> 的破綻。<u>Section 4.3</u> 改用 Python 讀取。

---
### 4.3 看 Issuer：這個網路有沒有 TLS inspection

**實測**：用 <u>Section 2.2</u> 的 Python 腳本，在 handshake 完成後讀取 server 給的 certificate：

```text
== Negotiated: TLSv1.3 TLS_AES_256_GCM_SHA384
Subject: {'commonName': 'www.google.com'}
Issuer : {'countryName': 'US', 'organizationName': 'Google Trust Services', 'commonName': 'WE2'}
```

- Issuer 是 Google 自己的 CA `Google Trust Services / WE2`，不是公司或 proxy 廠商的 CA。
- 也就是 <u>Section 2.3</u> 比較表裡「真的」那一欄。
- 結論：**測量當下（2026-11-12），這個網路對 `www.google.com` 沒有做 TLS inspection**。

這個結論只涵蓋以下範圍：

- **只涵蓋 `www.google.com`**：bypass list 是逐個 domain 設定的，其他網站要各自檢查。
- **只涵蓋這個網路、這個時間**：換一個 Wi-Fi 或 VPN，結果可能不同。
- **不涵蓋本機的 ④**：Issuer 只能回答網路上的 ③，查不到 <u>Section 2.4</u> 的 agent。

用 browser 自己檢查的方法（未實測）：在 Chrome 打開 `https://www.google.com`，點網址列左邊的圖示 →「連線安全」→「憑證有效」，查看 **Issued By**。

> 要測 `www.google.com` 這類一般網站，**不要測銀行網站**。銀行通常在 bypass list 裡（見 <u>Section 2.3</u>），不管有沒有 inspection，看到的都是真的 certificate。

```mermaid
flowchart TD
    A["Chrome 打開 https://www.google.com<br>點鎖頭看 Issued By"] --> B{"Issuer 是誰？"}
    B -->|"Google Trust Services WE2（本機實測）"| C["✅ 這條連線沒被解密<br>公司只看到 www.google.com"]
    B -->|"公司名稱、Zscaler、Fortinet"| D["⚠️ 有 TLS inspection<br>請假理由 和 cookie 都看得到"]
    B -->|"Kaspersky、ESET、Avast"| E["是防毒軟體在本機解密<br>不一定是公司"]
    C --> F{"公司電腦上有 MDM 或 EDR 嗎？"}
    F -->|"有：Intune、CrowdStrike"| G["⚠️ 視窗標題、截圖仍可能記下 請假理由"]
    F -->|"沒有"| H["只有 metadata 被看到"]
```

- 判斷流程分兩層：Issuer 只能回答網路上的 ③；電腦本機的 ④ 要另外檢查。
- 部分防毒軟體也會做本機的 TLS inspection，所以 Issuer 不是公開 CA 時，不一定代表是公司在做。

**查看 root CA 清單**（未實測，PowerShell 版本被 auto mode 擋下）

按 `Win + R` 執行 `certmgr.msc` →「受信任的根憑證授權單位」→「憑證」，看有沒有公司名稱或 proxy 廠商的 CA。

```powershell
# 找出 root CA 清單裡常見的 proxy 廠商
Get-ChildItem Cert:\LocalMachine\Root, Cert:\CurrentUser\Root |
  Where-Object Subject -match 'Zscaler|Fortinet|Palo Alto|Netskope|Forcepoint' |
  Select-Object Subject
```

**查看使用者層級的 proxy 設定**（未實測，補足 <u>Section 4.1</u> 沒查到的部分）

```powershell
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' |
  Select-Object ProxyEnable, ProxyServer, AutoConfigURL
```

- `ProxyEnable` 是 `1`，或 `AutoConfigURL` 有值（PAC 檔），表示 browser 走 explicit proxy。
- 都是空的時，仍然可能有 transparent proxy。最後還是要回到 Issuer 來判斷。

---
## 5. 限制與細節

以下 3 種技術都套用在同一個搜尋上，看 <u>Section 2.2</u> 的 ① 到 ④ 還剩下哪些看得到。本章全部**未實測**。

---
### 5.1 Encrypted DNS（DoH）

**DoH（DNS over HTTPS）** 把 DNS query 包在 HTTPS 裡，送到例如 Cloudflare 的 `1.1.1.1`。

套在同一個搜尋上：

- ① 原本是明文送到 `10.0.0.243` 的「`www.google.com` 是哪個 IP？」，現在變成一條連到 `1.1.1.1:443` 的 HTTPS 連線。公司只知道你在用 DoH，不知道你查了什麼。
- ③ 的 `ClientHello` 沒有變，第 130 byte 開始仍然是明文的 `www.google.com`。所以 firewall 照樣知道你去了 Google。

其他限制：

- 公司可以用 policy 關掉 browser 的 DoH，也可以直接封鎖已知的 DoH server。
- Firefox 會查詢 canary domain `use-application-dns.net`。如果網路回應說這個 domain 不存在，Firefox 就會自動關閉 DoH。

---
### 5.2 ECH（Encrypted Client Hello）

ECH 把 `ClientHello` 分成兩層：

- 外層是明文，SNI 換成服務商的公開名稱。
- 內層是加密的，裡面才是真正的 `www.google.com`。

套在同一個搜尋上：

- 如果 ECH 生效，③ 那段 `00 00 00 13 ... 77 77 77 2e 67 6f 6f 67 6c 65 ...` 就不會以明文出現。
- 這次**沒有確認 `www.google.com` 是否支援 ECH**。網站要在 DNS 的 HTTPS record（type 65）裡公布 ECH 設定，但 Windows 的 `nslookup -type=TYPE65` 回應 `unknown query type`，所以查不到。

其他限制：

- 需要 server 端支援，目前主要是 Cloudflare 後面的網站。
- 需要搭配 DoH 才能取得 ECH 的設定。公司關掉 DoH 時，ECH 通常也會跟著失效。
- 就算 SNI 被加密，② 的目的地 IP `142.251.150.119` 仍然是 Google 的 IP。查一下 IP 屬於誰，就知道你去了 Google。

---
### 5.3 VPN

私人 VPN 會把所有流量包進一條加密 tunnel，送到 VPN server。

套在同一個搜尋上：

- ①、②、③ 全部被包進 tunnel。Firewall 看到的只剩一條 `10.62.225.145` → VPN server IP 的連線，以及它的流量大小。
- `www.google.com`、`142.251.150.119` 都不會出現在公司的網路上。
- 但公司看得到**你在使用 VPN**。很多公司的政策禁止這樣做，也會直接封鎖。
- 在公司電腦上，④ 的 agent 仍然看得到 `chrome.exe`、視窗標題「請假理由 - Google 搜尋」。

---
### 5.4 總整理

| 同一個搜尋的哪部分 | 什麼都不做 | DoH | ECH | VPN |
|---|---|---|---|---|
| ① DNS query `www.google.com` | ✅ 看得到 | ❌ | ❌（需要 DoH） | ❌ |
| ② 目的地 IP `142.251.150.119` | ✅ | ✅ | ✅ | ❌（只看到 VPN server） |
| ③ SNI `www.google.com` | ✅ | ✅ | ❌ | ❌ |
| ④ `/search?q=請假理由` | ❌（HTTPS 已加密） | ❌ | ❌ | ❌ |
| 本機 agent（公司電腦） | ✅ | ✅ | ✅ | ✅ |

- ✅ 表示公司仍然看得到。
- 最後一列不管用哪一種方法都是 ✅。

> [!warning] 公司電腦上，預設所有東西都會被看到
> <u>Section 5.1</u> 到 <u>Section 5.3</u> 的方法，最多只能擋住網路上的 ② 和 ③，擋不住本機的 ④。而且在公司電腦上自己裝 VPN 或改 DNS 設定，可能違反公司政策。
> 私人的事，用自己的裝置加上行動網路處理，這是最簡單也最可靠的做法。
