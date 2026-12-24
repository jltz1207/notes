---
title: Protocol
aliases: [Protocol, structural subtyping, duck typing]
tags: [python, typing]
created: 2026-08-25
related: ["[[typing-library]]"]
---

## Protocol
- Python 3.8 引入的 structural subtyping
- 把「duck typing」變成 static type checker 看得懂的形式

---
### 核心概念
- **只要 class 有符合的 method / attribute，就自動算是該型別的子型別**，不需要繼承，也不需要 import 那個 Protocol。

```python
from typing import Protocol

class SupportsClose(Protocol):
    def close(self) -> None: ...

class DatabaseConn:          # 完全沒有繼承 SupportsClose
    def close(self) -> None:
        print("closed")

def cleanup(resource: SupportsClose) -> None:
    resource.close()

cleanup(DatabaseConn())      # ✅ type checker 通過
```

---
### superset（超集）

Protocol 宣告的每一個 member，實作 class 都必須有
```python
class Closable(Protocol):
    def close(self) -> None: ...

class DatabaseConn:
    def close(self) -> None: ...      # ✅ 必要
    def query(self, sql: str): ...    # ✅ 多出來的，完全沒問題
    def commit(self): ...             # ✅ 同上
```

---
反之，少一個就不通過：

```python
class Resource(Protocol):
    def open(self) -> None: ...
    def close(self) -> None: ...

class OnlyClose:
    def close(self) -> None: ...      # ❌ 缺 open，type checker 報錯
```

---
### Attribute 也算 member

不只 method，宣告的 attribute 同樣要有：

```python
class Named(Protocol):
    name: str
    def greet(self) -> str: ...
```

---
### 核心對照 (Inheritance vs Protocol)

| 面向 | Inheritance (superclass / ABC) | Protocol |
|---|---|---|
| 子型別判定方式 | Nominal —— 看有沒有明確繼承 | Structural —— 看 method / attribute 形狀 |
| 判定的依據 | `class Dog(Animal)` 這行程式碼 | type checker 比對形狀後推斷 |
| 誰宣告「算不算」 | subclass 主動宣告 | checker 事後推斷，無人明說 |
| 介面定義的擁有權 | 提供端（library 作者） | 使用端（consumer） |

#### 耦合與依賴

| 面向 | Inheritance | Protocol |
|---|---|---|
| 實作端是否需 import 介面 | 必須 import 並繼承 | 零依賴，不用知道 Protocol 存在 |
| 能否套用在改不動的第三方 class | 不行（除非改原始碼） | 可以，只要形狀對 |
| 依賴方向 | 實作端 → 介面 | 介面依附在使用端 |

#### 實作與行為

| 面向 | Inheritance | Protocol |
|---|---|---|
| 是否提供預設實作 | 是（共用邏輯、template method） | 預設沒有，只有簽名（除非顯式繼承） |
| 參與 MRO | 是 | 否（除非顯式繼承當 mixin 用） |
| 一個 class 能符合幾個 | 受 MRO 與菱形繼承限制 | 無限制，形狀對就算 |

#### Runtime 效果

| 面向 | Inheritance (ABC) | Protocol |
|---|---|---|
| 未實作介面成員 | 實例化時 `TypeError` | 完全沒有 runtime 效果 |
| `isinstance()` | 直接可用 | 需加 `@runtime_checkable`，且只查名稱不查簽名 |
| 強制力來源 | runtime + static | 主要在 static（mypy / pyright） |

#### 適用場景

| 選哪個 | 情境 |
|---|---|
| Inheritance / ABC | 你控制得了所有實作、要共用實作邏輯、要 runtime 保證、自家 class 階層 |
| Protocol | 要接第三方或既有 class、想保持鬆耦合、介面定義想留在使用端、duck typing 但要 static check |