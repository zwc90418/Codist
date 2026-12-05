# C4-r10：把时钟门改成「按调用形态判」，一次性关掉别名类漏报

`dispatch/C4/review-r6.md`：r5 的三条已关，但同一处又出一条——
**函数定义后、调用前才导入的别名会被漏掉**（`def read(): return stamp.today()` 然后
`from datetime import date as stamp`，Python 实际返回了 date，门禁退 0）。

三小时的七轮复评已经说明：**只要判据依赖「别名解析」，就永远有下一条绕过**（晚绑定、闭包、
`globals()`、`getattr`、未来语法……）。所以本轮不再打补丁，改成**按调用形态判**：

> 任何 `X.today(...)`、`X.now(...)`、`X.time(...)`（`X` 任意）以及裸 `time(...)`，
> 一律视为「可能的系统时钟读取」→ `E_ARCH_CLOCK_READ`。
> 这是 fail-closed 的口径：形状可疑即拒，误报由允许清单逐条以 owner / due / reason 登记。

已核对本仓：闭包内 `.today(` 7 处、`.now(` 3 处、`.time(` 1 处（`ledger_store.py:32`），
与现有 11 条允许清单**逐位置一致**；没有非时钟的 `.today/.now/.time` 调用，
所以这条口径不会带来新误报。

## 授权与范围

只改：`src/codist/arch_clock.py`、`tests/test_arch_clock_closure.py`、`tests/test_arch_v4_gates.py`
（只改时钟相关用例）、`dispatch/C4/**`。**不改** `arch/clock-allowlist.json` 与 `ARCH-0001.md`。
不注册/签字/rebuild/全量套件/codex。

## 实现

1. 删掉别名/作用域/顺序那套机器（`_bindings`、`_scope_nodes`、`_calls` 的 env 逻辑、**绑定歧义**、
   `NESTED_SCOPES` 递归等等），换成：
   - 遍历整棵 AST，收集 `ast.Call`：
     - `func` 是 `Attribute` 且 `attr in {"today", "now", "time"}` → 命中；
     - `func` 是 `Name` 且 `id == "time"`（`from time import time` 的裸调用）→ 命中。
   - 命中记 `(lineno, f"{receiver}.{attr}" 或 "time")`。
2. **闭包仍按静态 import 传递闭包**（含各级现存 `__init__.py`、`from .X import Y`、缺文件 fail-closed），
   这部分不动——它决定「扫哪些文件」，不是别名解析。
3. 允许清单语义不动：每 `(path,line)` 登记数 == 命中数；未消费登记按清单下标阻断；过期阻断；
   清单条目必须有 `path/line/owner/due/reason`。
4. `E_ARCH_CLOCK_READ` 的 message 写清形态，例如
   `X.today() 形似系统时钟读取（按调用形态判，误报请登记限期例外）`。

## 测试（全部走真实 `arch check` 入口）

- 保留：11 条清单放行；rev21 全部过期；清单外新行命中；同一行两次调用；未消费登记（1/2、0/2）；
  缺文件；`injected-today`（`ctx['today']` 不是调用，放行）。
- 新增（都必须退 2，path 指调用行）：
  1. r6 的晚绑定：`def read(): return stamp.today()` + 之后 `from datetime import date as stamp`；
  2. 闭包外层晚导入（函数里 `read()`，外层函数内后导入）；
  3. 任意别名形态：`d = date; d.today()`（不再依赖别名解析，形态即命中）；
  4. `from time import time as t; t()` → 裸 `t()` 不命中（说明口径是「形态」而不是「猜测」）——
     这一格请如实写清结论：它**不**被本判据拦住，属合同边界（不是 P1），并在 `report-r10.md` 里点名。
- 删掉只对旧实现有意义的用例（如「绑定歧义」两格），但**不许删**任何仍有意义的断言；
  删除的用例要在 `report-r10.md` 里逐条列名 + 原因。

## 真实仓库

`arch check arch/ARCH-0001.md` 必须仍是 **0 阻塞 / 20 告警**；闭包仍 71 个模块；
11 条登记与 11 次命中逐位置相等。若形态口径导致命中数变化，**停下来写 `blocked.md`** 说明差在哪，
不许删登记或改 `ARCH-0001.md`。

## 证据与收据

- `run/05-clock-scan.out` 重跑（闭包、11 条命中、rev21 过期、四类新负例）。
- `run/02-gate-probes.out`、`03-arch-check-after.out`、`04-target-tests.out` 重跑；32 模块全 OK。
- `dispatch/C4/receipt.md`：时钟门那行改成「按调用形态判（fail-closed）+ 闭包按静态 import」。
- `dispatch/C4/report-r10.md`：`STATUS: done|blocked`、退出码、`arch_hash`/字节/sha256、命中数、
  被删用例清单、以及「裸 `t()` 不被拦」这条合同边界的明确声明。
