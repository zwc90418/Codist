# C8-A r5：把永久例外机制**删掉**，改成「clock.py 唯一 + 结构断言」

先读 `dispatch/C8-A/codex-r4.md`（P1-1 装饰器/同名覆盖、P2-1 行号归属、P2-2 毫秒舍入）。

r4 的「按函数体哈希封存」是把简单事做复杂了：它要证明的东西（这三个函数没被换掉、没被装饰、没被同名覆盖）用**结构断言**判更直接，也不需要 `due` 可选这种新的例外形状。本轮按下面重做，净代码应比现在少。

## 一、删掉永久例外机制

- 删 `PERMANENT_TIMESTAMPS`、函数体哈希、`due` 可选（`arch_clock.check` 的条目重新要求 `due`，回到 r1 之前的形状）。
- `arch/clock-allowlist.json` 只留 **8 条限期条目**（`E_ARCH_CLOCK_READ` 的存量债，`due` 仍是 20，下一轮 C8-C 还），删掉 3 条 `clock.py` 条目。

## 二、`clock.py` 是唯一读钟点，结构由机器断言

`arch_clock.scan` 不把 `src/codist/clock.py` 计入读钟点；改为对 `clock.py` 做结构校验，任一不满足都报 `E_ARCH_CLOCK_STRUCTURE`（path 指 `src/codist/clock.py`）：

1. 恰好有 3 个顶层函数，名字恰为 `utc_now`/`now_ms`/`now_epoch`；
2. 每个都是普通 `def`（不许 `async`）、**没有装饰器**；
3. 每个函数体**恰好一条** `return` 语句（允许多行表达式；docstring 也允许，但不得有其它语句）；
4. 模块级只允许：`__doc__`、`import time` / `from datetime import datetime, timezone`、这三个 `FunctionDef`，别的语句一律拒（这样同名覆盖、`exec`、赋值为别的函数都进不来）；
5. 名字不得重复定义。

`clock.py` 之外任何文件出现 `date.today()`/`datetime.now(`/`time.time()`：仍按清单判定（8 条限期条目 + 未登记即拒）。

## 三、修 P2-2 的行为差异（必须有自己的回归测试）

`ledger_store.utc_now_ms` 改用 `clock.utc_now()`，并**保持旧语义**（UTC 微秒截断到毫秒、格式与旧输出逐字节相同）。测试用固定时钟证明：纳秒 `...999900` 这类边界不会进位成下一秒/下一毫秒。

`uuid7` 继续用 `clock.now_ms()`（毫秒整数，原算法不变）。

## 四、测试

- 结构断言：装饰器（`@functools.cache`）→ 拒；末尾追加同名 `now_ms` → 拒；把 `now_ms` 放 `async def` → 拒；函数体加一条 `if` → 拒；多行 `return` → 通过（结构合法）。
- `clock.py` 之外新增一次读钟 → 报 `E_ARCH_CLOCK_READ`。
- 8 条限期条目：rev20 放行、rev21 报 8 条到期。
- `utc_now_ms` 毫秒边界与旧格式。

## 硬规矩

- 只改：`src/codist/clock.py`、`src/codist/arch_clock.py`、`src/codist/ledger_store.py`、`src/codist/dsh_bridge.py`、`src/codist/prd.py`（若需跟改）、`arch/clock-allowlist.json` 及对应测试。
- 不碰 ARCH/ratchet/prd 正文/ledger/reviews/milestones/drawings/PROGRESS；不写 Git；不跑全量套件；不 nest codex。
- `clock.py` ≤ 40 行；`arch_clock.py` 不得比现在（121 行）更长；`ledger_store.py` 不得增长。
- `arch check` 里 `clock` 未归层的 4 条 error 是已知临时红（督导 rev21 补），别去改 ARCH。
- 报告 `dispatch/C8-A/report-r5.md`：首行 `STATUS: done|blocked`；含结构断言用例表、`arch check` 前后 finding、测试命令与结果。
