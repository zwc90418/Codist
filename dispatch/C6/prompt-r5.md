# C6-r5：把「确定未绑定」改成「能证明初始化器不做动态写入」

`dispatch/C6/review-r4.md`：P0=0，**P1=3**，P2=1。前三轮反例全关；本轮三条 P1 都指向同一个前提：

> 只按「收集到的绑定目标 + 几个内置函数名」推断"包上没有这个属性"，前提本身不成立。

| P1 | 反例 | 实得 |
|---|---|---|
| 1 | `pkg/__init__.py`：`import sys` / `put = setattr` / `put(sys.modules[__name__], "store", 42)` | 退 `0` |
| 2 | `from .pkg import __name__`（初始化器为空，无 `pkg/__name__.py`） | 退 `0` |
| 3 | `pkg/__init__.py`：`yield 42`（`ast.parse` 过、`compile` 不过） | 退 `0` |

P2：机器判据与人工评审的分界没写清。

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`dispatch/C6/**`。
不改 ARCH 正文、不改 `arch/layers-allowlist.json`、不改 `arch/ratchet.json`、不改其它 `src/`。不注册/签字/rebuild/全量套件/codex。

## 新判据（这次要有可复核的依据，别再靠枚举拼写）

**absent(name) 的充分条件**——全部满足才算"包里确定没有这个名字"：

1. **初始化器可编译**：对 `__init__.py` 的源码先 `compile(source, location, "exec")`（不只是 `ast.parse`）。
   编译失败 ⇒ 该包不可用 ⇒ `E_ARCH_LAYER_IMPORT_INPUT`（复用现有 `bindings[name] = exc` 路径）。
2. **name 不是解释器预置的模块属性**：`__name__` / `__doc__` / `__package__` / `__loader__` / `__spec__` /
   `__file__` / `__cached__` / `__builtins__` / `__dict__` / `__path__`（包必有）。命中 ⇒ 这些名字永远按**包边**判，
   不因为是"空初始化器"就当没有。
3. **name 没有被任何绑定形式绑定**（沿用现在的收集：赋值/注解赋值/`def`/`class`/`import`/`from import`/
   `for`/`with as`/`match` 捕获/`:=`/嵌套 `global`/`except as`）——例外见第 4 条。
4. **初始化器里没有动态写入构造**。只要出现下列任一构造，整个模块标记为 **opaque**，任何名字都不判 absent：
   - 任何 `ast.Call`（含装饰器）；
   - 任何 `ast.Attribute` / `ast.Subscript` 的 **Store 或 Del** 上下文；
   - `ast.Global` / `ast.Nonlocal`；
   - `from ... import *`；
   - `__getattr__` 的模块级定义（沿用现有 INPUT 结论）。
   opaque 且同名子模块存在 ⇒ `E_ARCH_LAYER_IMPORT_INPUT`（「初始化器有动态写入，无法判断包属性」）；
   opaque 且无子模块 ⇒ 包边。

**精度例外（必须有，否则合法重导出会被误拒）**：若 name 的全部绑定都是「把子模块本身绑成属性」的 import
（`from . import name` 或 `from .pkg import name` 且解析目标正是 `<pkg>.<name>`），则属性就是子模块 ⇒ 按子模块边判。

判定表（`from <pkg> import <name>`，含相对形式）：

| 情况 | 结论 |
|---|---|
| 初始化器编译失败 | `E_ARCH_LAYER_IMPORT_INPUT`，path `<pkg>.<name>`，message 说明不可编译 |
| name 是解释器预置属性 | 包边 `<pkg>`（子模块存在也一样） |
| opaque | 子模块存在 ⇒ INPUT（动态写入，无法判定）；否则包边 |
| 只有"子模块自我绑定"的赋值 | 子模块边 `<pkg>.<name>` |
| 干净初始化器 + name 有绑定 | 子模块存在 ⇒ INPUT（同名歧义）；否则包边 |
| 干净初始化器 + name 无绑定 | 子模块存在 ⇒ 子模块边；否则忽略 |

`import codist.pkg.sub`、`import codist.pkg.sub as x`、`from codist.pkg.sub import y` 仍按子模块判，不变。

## 必须补的回归（真实 `arch check`，临时根，断言退出码 + `code` + `path`）

1. `put = setattr; put(sys.modules[__name__], "store", 42)` + 同层子模块 ⇒ INPUT；无子模块 ⇒ 包边。
2. `from .pkg import __name__`（空初始化器）⇒ 包边；即便存在 `pkg/__name__.py` 也是包边。
3. `pkg/__init__.py` = `yield 42` ⇒ INPUT（不可编译），不得退 `0`。
4. 装饰器写 `fn.__globals__`、`importlib.import_module(__name__).store = 42`、`setattr(...)` 直写：
   三格都至少 INPUT 或包边，不得退 `0`。
5. 精度对照：`pkg/__init__.py` = `from . import store`（+ 同层 `pkg/store.py`）⇒ 子模块边，不是 INPUT。
6. 干净对照：`pkg/__init__.py` = `__all__ = ["store"]` 或只读注解 ⇒ 子模块边（退 `0` 当子模块同层）。
7. 真仓形状对照：`src/codist/__init__.py` 是 `"""docstring"""` + `__version__ = "0.1.0"`（无 Call）⇒ 必须判"非 opaque"。
8. 全部既有用例（r3/r4 各格、`package_import_cases`、`shadowed_import_cases`、`package_binding_cases`）结论不许改，只许新增。

## P2：把机器/人工分界写进测试

在 `tests/test_arch_layer_imports.py` 的模块 docstring 里写清：机器能判什么（静态导入、AST 绑定目标、
预置属性、可编译性、opaque 构造清单），明确**不覆盖**什么（C 扩展/导入钩子从外部改包属性、
`sys.modules` 被别的包改写、运行时动态生成代码），以及这些情况靠人工评审兜住。

## 行数与基线

`src/codist/arch_layers.py` 硬上限 **400 行**（`LINE_LIMIT`，现在 398）。可以压缩既有写法腾空间。
**如果确实压不进 400**：不要动 `arch/ratchet.json`，把实现照最终形态落地、在 `report-r5.md` 写明确切行数，
并按 `blocked` 说明"只差棘轮审批"（督导来加）。

49 条基线逐条不变；`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 必须逐字节相同。

## 证据与收据

- `run/03-negatives.out` 追加本轮各格（保留原有全部行）；
- `run/01-inventory.out`、`run/02-arch-check.out` 重生成；
- `run/04-target-tests.out`：指定测试组 + `tests.test_drawing_codes_have_fix` 全 OK；
- `report-r5.md`：`STATUS`、每格退出码、`arch_layers.py` 行数、49 条是否相等、`arch check` 计数（阻塞/stale）。

## 硬规矩

不改 `arch/ARCH-0001.md`、`arch/ratchet.json`、`arch/layers-allowlist.json`；不注册、不签字、不 `rebuild`、
不跑全量套件、不调 codex；不写 `ledger/`、`prd/`、`reviews/`、`docs/PROGRESS.md`、别的图纸。
