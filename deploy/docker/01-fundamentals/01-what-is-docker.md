---
title: Docker 與 Container
aliases: [Docker, container, container vs VM]
tags: [docker, container, virtualization]
created: 2026-08-04
related: ["[[01-compose-file]]", "[[02-engine-architecture]]"]
updated: 2026-10-29
---
# Docker 與 Container

## 1. Docker 是什麼

Docker 把應用程式和它執行需要的一切包成一個隔離的 container：
- 指定版本的 Python
- database driver
- 設定檔
- 第三方套件

> 包好之後，不論搬到哪台機器，它都以完全相同的方式執行。

---
## 2. 虛擬化技術（Virtualization）

虛擬化要解決的是**不同作業系統與硬體資源配置之間的不相容**。

- 本機開發、測試都正常，但部署到其他環境或雲端時，要重新建立一致的執行環境：
    - 作業系統版本
    - 伺服器配置
    - CPU 資源
    - 資料庫與各種擴充套件
- 這個流程耗時，也難保證程式在新環境順利執行。
    - 即使同樣是 Linux，不同版本之間仍可能不相容，造成「本機能跑、上線就壞」。

常見的虛擬化方式有兩種：
- **Virtual Machine（虛擬機）**：以**作業系統**為單位虛擬化，代表技術如 VMware。
- **Containerization（容器化）**：以**應用程式**為單位虛擬化，代表技術如 Docker。

---
### 2.1 VM vs Docker

| Feature | Virtual Machines（VM） | Containers（Docker） |
| --- | --- | --- |
| Architecture | App → Guest OS → Hypervisor → Host OS | App → Docker Engine → Host OS |
| OS Sharing | 每台 VM 自帶完整的 **Guest OS** | 所有 container **共用 Host OS kernel** |
| Size | 每台 VM 以 GB 計 | 每個 container 以 MB 計 |
| Boot Time | 數分鐘（要開一整個 OS kernel） | 毫秒（只是啟動一個 process） |
| Efficiency | 硬體模擬的額外負擔重 | 接近 bare-metal 的執行速度 |

---
### 2.2 Virtual Machine

VM 用一層叫 **Hypervisor** 的軟體（如 VMware、VirtualBox）切分實體 RAM 和 CPU，假裝成一台全新的空白電腦。

- 在這台假硬體上，要安裝一整個 **Guest Operating System**（例如 2GB 的 Ubuntu 或 Windows）。
- 應用程式放在這一切的最上面。

> 光是讓一個閒置的 OS kernel 跑著，就要付出很大的效能代價。

![VM 架構：Infrastructure 上是 Hypervisor，每台 Virtual Machine 各自帶 Guest Operating System 與 App A/B/C](images/vm-architecture.png)

---
### 2.3 Container（OS 層級隔離）

Container 完全跳過 Hypervisor 和 Guest OS 兩層，直接跑在 host 既有的 OS kernel 上。

- 開 5 個 Python container，它們全部共用電腦正在跑的同一個 Linux kernel。
- 每個 container 只打包自己執行需要的 code 和 dependency。
- 設計上，一個 container 只跑一個專案（或專案的一個元件）。

![Container 架構：Infrastructure → Host Operating System → Docker，上面並排 App A–F](images/container-architecture.png)

<br/>

> **「共用 OS」其實只共用 kernel**：
>
> 常說的作業系統（Ubuntu、CentOS、Alpine）可以拆成兩部分：
> 1. **Kernel（核心）**：最底層，負責跟硬體（CPU、記憶體）溝通。
> 2. **User Space（系統軟體層）**：各發行版自己包裝的工具、函式庫（library）、套件管理器（apt、yum）。
>
> Container 執行時確實和 host 共用 kernel；但 container 內所有程式、環境變數、核心依賴庫（glibc 等）都完全封裝在 Docker image 裡。
>
> 從應用程式的角度看，它以為自己住在一個純正的 Ubuntu 裡，所有軟體操作都由 image 提供的工具負責，接觸不到 host。

<br/>

> **Mac 和 Windows 怎麼跑 Linux container**：
>
> Linux kernel 和 Windows、Mac 的 kernel 完全不同，所以不能直接共用。
>
> - 安裝 Docker Desktop 時，它會在背景啟動一個極輕量、只吃極少記憶體的 **Linux 虛擬機（Micro-VM）**。
>     - Windows 上用 WSL2。
>     - Mac 上用 HyperKit / Virtualization framework。
> - 不論 host 是 Windows 還是 Mac，container 其實都跑在這台隱形 Linux VM 的 kernel 上。

---
## 3. One Container = One Service

VM 時代的做法，是把 web server、database、cache 全塞進同一台大 VM。

Docker 鼓勵 microservices：專案有多個組成部分時，把它們切成獨立 container，彼此透過網路溝通。

分開的好處：
- **故障隔離（Isolation of Failures）**：Python AI agent 和 PostgreSQL 放同一個 container，Python 吃光記憶體讓 container 崩潰時，database 也跟著倒。
    - 分開放，一個倒下不會拖垮另一個。
- **獨立擴展（Independent Scaling）**：agent 流量暴增、database 沒事時，可以只開 3 個 agent container，database 維持 1 個。
- **Log 單純（Simplified Logging）**：Docker 讀的是 container 內程式印出的內容（`print()` 或 log）。
    - 多個專案跑在同一個 container，log 會混成一團無法閱讀。

---
### 3.1 例子：AI 專案架構

```text
my-ai-platform/
│
├── docker-compose.yml        # ← The Master Infrastructure Orchestrator
│
├── gateway/                  # API Gateway Service
│   ├── Dockerfile
│   ├── requirements.txt
│   └── main.py               # FastAPI routing logic
│
└── agent_worker/             # LangGraph Agent Service
    ├── Dockerfile
    ├── requirements.txt
    └── agent.py              # Graph architecture & tools
```

- 每個 service 有自己的 `Dockerfile`，各自 build 成獨立 image。
- 最上層的 `docker-compose.yml` 負責把它們一起啟動，見 [../05-compose/01-compose-file.md](../05-compose/01-compose-file.md)。
