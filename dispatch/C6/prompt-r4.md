# C6-r4：绑定判定改为「确定未绑定 / 其余一律按包处理」

`dispatch/C6/review-r3.md` 结果：P0=0，P1=1，P2=2。前两轮反例都关了，本轮的洞是**绑定收集不完整**：

> `pkg/__init__.py` 写 `for store in [42]: pass`（CPython 冷导入得到整数 `42`，不加载子模块），
> 调用方 `from .pkg import store` 却退 `0`。同族漏报还有 `with ... as`、`match` 捕获、`:=`、
> 被调用函数里的 `global store; store = 42`、`globals()["store"] = 42`、`from math import *`。
> 反向（P2 误拒）：`store: int`（纯注解）与 `store = 42; del store` 时 CPython 加载合法子模块，门禁却退 `2`。

根因：现在的做法是「收集到名字 ⇒ 包属性；收集不到 ⇒ 子模块」。这个二分不成立——**收集不到不等于包上没有该属性**。

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`docs/DRAWING-CODES.md`、`dispatch/C6/**`。
不改 ARCH 正文、不改 `arch/layers-allowlist.json`、不改 `arch/ratchet.json`、不改其它 `src/`。不注册/签字/rebuild/全量套件/codex。

`src/codist/arch_layers.py` 现在 399 行，**硬上限 400**（`LINE_LIMIT`；超了会报 `E_ARCH_RATCHET_NEW`）。
重构时优先删掉旧收集器，别把旧代码留在旁边当第二份真相。确实压不进 400 行就 `blocked` 说明差多少行，**不要**去动 `arch/ratchet.json`。

## 新判据（就这两档，别再细分）

对 `<pkg>/__init__.py` 的模块级命名空间，只判一件事：**`<name>` 是不是「确定未绑定」**。

**确定未绑定（absent）** 必须同时满足：

1. 该名字在初始化器里**从未**出现为任何绑定目标：`Assign` / 带值 `AnnAssign` / `AugAssign` / 解包赋值 / `def` / `class` /
   `import` / `from ... import`（含 `as`）/ `for`·`async for` 目标 / `with`·`async with` 的 `as` 目标 /
   `match` 的模式捕获 / `:=` / `except ... as` / 嵌套函数体内 `global <name>` 后赋值 / `nonlocal` 不谈。
2. 该名字**不是**只在纯注解里出现（`store: int` 不产生绑定），也不是「赋值之后又被 `del`」而没有再绑定。
3. 初始化器里**没有**任何动态写命名空间的写法：`__getattr__` 定义、`globals()` / `vars()` / `locals()` /
   `exec` / `eval` / `setattr(`、`from ... import *`（外部星号导入会引入任意名字）。
   命中任一条 ⇒ **整个模块都不能判 absent**。

判定表（`from <pkg> import <name>`，含相对形式）：

| 情况 | 结论 |
|---|---|
| `<name>` 确定未绑定，且 `<pkg>/<name>.py` 存在 | 越层边定位 `<pkg>.<name>`（与现状一致，保留精确路径断言） |
| `<name>` 确定未绑定，且子模块不存在 | 普通缺失导入，忽略（与现状一致） |
| `<name>` **不**确定未绑定，且子模块不存在 | 越层边定位 `<pkg>` |
| `<name>` **不**确定未绑定，且子模块存在 | `E_ARCH_LAYER_IMPORT_INPUT`，path `<pkg>.<name>`，message「包属性与子模块同名，无法静态判定」 |

也就是：**只有能证明「包里确定没有这个名字」时才走子模块，其余一律按包处理**。`__getattr__` 维持现有的 INPUT 结论（它是动态导出，两侧都不能确定，阻塞最安全）。

`import codist.pkg.sub`、`import pkg.sub as x` 这类显式子模块导入**不变**（目标是子模块）。

## 必须补的回归（都走真实 `arch check`，临时根，断言退出码 + `code` + `path`）

漏报侧（期望 `2`）：
1. `for store in [42]: pass` + 有 `pkg/store.py` → INPUT `pkg.store`；无子模块 → `arch_schema → pkg`。
2. `with nullcontext(42) as store: pass`（有子模块）→ INPUT。
3. `match 42:` / `case store:`（有子模块）→ INPUT。
4. `if (store := 42): pass`（有子模块）→ INPUT。
5. 初始化器里 `def set_it(): global store; store = 42` 再 `set_it()`（有子模块）→ INPUT。
6. `globals()["store"] = 42`（有子模块）→ INPUT。
7. `from math import *`（有子模块）→ INPUT。

误拒侧（期望 `2`，但落点必须是子模块越层边）：
8. `store: int` + 有 `pkg/store.py`(domain) → `arch_schema → pkg.store`（不是 INPUT）。
9. `store = 42` 后 `del store` + 有 `pkg/store.py`(domain) → `arch_schema → pkg.store`。

不变侧：r3 已锁的四格（纯静态包属性、包属性+同名子模块、`__getattr__`、纯子模块）、r1/r2 的九格、
`tests/test_arch_layer_imports.py` 现有全部用例，结论都不许改；只许新增。

## P2 一并修掉

`docs/DRAWING-CODES.md` 没有同步 `E_ARCH_LAYER_IMPORT` / `E_ARCH_LAYER_IMPORT_OVERDUE` /
`E_ARCH_LAYER_IMPORT_INPUT` / `W_ARCH_LAYER_IMPORT_STALE` 四行，`tests/test_drawing_codes_have_fix.py::test_document_is_a_projection_of_the_constants` 退 `1`。
把文档补成常量投影（该测试转绿），这属于本次改动的收口，不是额外范围。

## 证据与收据

- `run/03-negatives.out` 追加上面 9 格（保留原有各行），写清 `exit=` 与 `code/path`；
- `run/01-inventory.out` 与 `run/02-arch-check.out` 重生成：49 条逐条相等、阻塞 0、`W_ARCH_LAYER_IMPORT_STALE`=0；
- `run/04-target-tests.out`：同一组 7 个模块 + `tests.test_drawing_codes_have_fix` 全 OK；
- `report-r4.md`：`STATUS`、每格退出码、`arch_layers.py` 行数、49 条是否仍相等、`arch check` 计数、文档投影测试是否转绿。

## 硬规矩（重申）

不改 `arch/ARCH-0001.md`（必须与 `arch/ARCH-0001.rev20.md` 逐字节相同）；不注册、不签字、不 `rebuild`、
不跑全量套件、不调 codex；不写 `ledger/`、`prd/`、`reviews/`、`docs/PROGRESS.md`；不改 `arch/ratchet.json`。
