# C4-r12：时钟门改成「扫整个 `src/codist`」，彻底扔掉 import 闭包

八轮评审（`dispatch/C4/review-r1…r8.md`）的最后一类问题全部出在**静态 import 闭包**上：
`from .pkg import leaf` 删文件后变绿、`from .pkg import *` 配 `__all__` 漏扫、包属性导入、
包目录空、星号导出……每一种都是 Python 导入系统的另一个边。**这条路没有终点**，
所以本轮不补边，直接换判据：

> 扫描范围 = `src/codist/` 下**所有** `.py`（递归，含各级 `__init__.py`），
> **不再做任何 import 解析、闭包、别名或作用域推断**。
> 判据仍是调用形态：`.today()` / `.now()` / `.time(` / 裸 `time(`。
> 每一处命中都必须有允许清单条目 `{path, line, owner, due, reason}`，
> 每 `(path,line)` 的登记数必须等于命中数；未消费登记、过期、清单外命中一律
> `E_ARCH_CLOCK_READ` 阻塞。

已核对现状：`src/codist/*.py` 里 `.today(` 7 处、`.now(` 3 处、`.time(` 2 处
（`ledger_store.py:32` 与 `dsh_bridge.py:81`）= **12 处**。现有允许清单 11 条，
少的那条就是 `dsh_bridge.py:81`（它原本不在闭包里）——**本轮把它按同样格式补进清单**，
`reason` 写「DSH 桥接签 cookie 的时间戳，非检查判据；迁 CheckContext 时一并撤销」。

## 授权与范围

可写：`src/codist/arch_clock.py`、`arch/clock-allowlist.json`（只加 `dsh_bridge.py:81` 这一条）、
`tests/test_arch_clock_closure.py`（改写成「全包扫描」用例，可改名）、
`tests/test_arch_v4_gates.py`（时钟相关用例）、`dispatch/C4/**`。
**不改** `ARCH-0001.md` 机器块、不改其它 `src/`。不注册/签字/rebuild/全量套件/codex。

## 实现

1. `scan(root)`：递归列出 `src/codist/**/*.py`；`src/codist` 不存在 → `E_ARCH_CLOCK_READ /`；
   扫出 0 个文件 → 同样报错（fail-closed）。
2. `check(root, current_rev)`：对每个文件做形态扫描；命中按 `(path,line)` 计数与清单比对
   （双向：多命中/多登记都拒）；`due < current_rev` → 拒；清单条目字段必须恰好
   `{path,line,owner,due,reason}` 且都合法。
3. 删掉：闭包/导入解析/`_imports`/`seed_modules`/`__init__` 补全/`from . import` 特判等全部逻辑。
4. 保留：错误码 `E_ARCH_CLOCK_READ`、message 里写清形态与位置、`arch_register` 的接线方式。

## 测试（走真实 `arch check`）

- 真仓正例：`arch check` 退 0、0 阻塞（12 条登记与 12 次命中逐位置相等）。
- 清单外新增：在**任意**模块（包括没有被任何人 import 的模块）加一次 `date.today()` → 退 2、指该行
  （这条同时证明「不再依赖 import 图」）。
- 未消费登记：单次命中 + 两条登记 → 退 2 且指到未消费下标；零命中 + 一条登记 → 退 2。
- 过期：把某条 `due` 改成 `current_rev - 1` → 退 2。
- 缺目录：临时根没有 `src/codist` → 退 2。
- 形态：`.today()`/`.now()`/`.time(`/裸 `time(` 都命中；`ctx['today']`、`.fromisoformat(...)`、
  `date(2000,1,1)`、`.Today()` 不命中。
- 删除的旧用例（闭包/别名/作用域相关的十来格）在 `report-r12.md` 里逐条列名 + 原因。

## 证据

- `run/05-clock-scan.out` 重跑：扫描文件数、12 次命中与 12 条登记逐位置、五类负例实测。
- `run/02-gate-probes.out`、`03-arch-check-after.out`、`04-target-tests.out` 重跑（32 模块，全 OK）。
- 真仓 `arch check` 0 阻塞 / 20 告警不变；`arch_hash` 与字节不变（机器块没改）。

## 收据

- `dispatch/C4/receipt.md`：时钟门那行改成「扫整个 `src/codist`（不做 import 解析）+ 形态判 + 双向计数」，
  并把 `dsh_bridge.py:81` 的例外登记写清。
- `dispatch/C4/report-r12.md`：`STATUS: done|blocked`、退出码、`arch_hash`/字节/sha256、
  扫描文件数、命中数、清单条数、五类负例实测、被删用例清单。
