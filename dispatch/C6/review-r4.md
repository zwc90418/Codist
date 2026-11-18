**P0：0；P1：3；P2：1。不能作为 AC-104.4 的机器门提交。**

前三轮点名的反例均已关闭。但有两类真实包属性仍被判为“确定未绑定”，能让未登记的越层导入退 `0`；另有一类初始化器不能被 CPython 编译，门禁也退 `0`。P2 是机器判据与人工评审的边界尚未写清。下表中的保守误拒属于本轮明确选择的取舍，不重复计缺陷。

| 项 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| 1. 历史发现 | **r1 两条、r2 一条、r3 三条原例均关闭** | r1：相对和绝对子模块导入均退 `2`，路径 `arch_schema → pkg.store`；重导出退 `2`，路径 `pkg → ledger_store`；同名文件夹具只报违规的 `a.same → sibling`。r2：`store=42` 无子模块时报包边，有子模块时报 INPUT。见 `tests/test_arch_layer_imports.py:68`、`tests/test_arch_layer_imports.py:88`。 | r3 各格退出码及路径见下。关闭原例不等于证明所有绑定都被覆盖。 |
| 2. “确定未绑定” | **P1 两条：动态写入漏报；解释器预置属性漏报** | 装饰器写 `fn.__globals__`、通过 `importlib` 取得当前包再写属性、给 `setattr` 起别名，三格均退 `0`；冷导入均得到 `42`，未加载子模块。空初始化器导入 `__name__` 也退 `0`，冷导入得到字符串。见 `src/codist/arch_layers.py:190`、`src/codist/arch_layers.py:241`。 | 第一条不是所有动态行为都不可判；第二条甚至不需要执行任何用户代码。 |
| 3. 误报方向 | **存在可复现的保守误拒** | 最小例：初始化器只有 `{}.update(globals())`。它只读模块字典，写入的是新建空字典；CPython 加载合法同层 `pkg.store`，CLI 却退 `2 / E_ARCH_LAYER_IMPORT_INPUT / pkg.store`。`except ZeroDivisionError as store: pass` 在处理完成后也不保留 `store`，实测结果相同。见 `src/codist/arch_layers.py:182`、`src/codist/arch_layers.py:193`。 | 前者命中明确规定的 `globals()`，后者确实曾经绑定。按本轮合同，不要求为这两例放宽门禁。 |
| 4. 显式子模块 | **通过** | 即使初始化器有 `sub=42`，`import codist.pkg.sub`、`import codist.pkg.sub as x`、`from codist.pkg.sub import y` 三格均退 `2 / E_ARCH_LAYER_IMPORT / arch_schema → pkg.sub`；没有误报为包边或同名歧义。见 `src/codist/arch_layers.py:220`、`src/codist/arch_layers.py:241`。 | 第三格的 `sub` 是含 `y` 的 `.py` 模块。 |
| 5. 失败关闭 | **读错、解析错、路径冲突、未归层均阻塞；编译错有 P1** | 初始化器读出 `PermissionError` 或含 `if (`，均退 `2 / INPUT / pkg.store`；文件与包同名退 `2 / INPUT / pkg.store`；未归层端点同时报 `arch_schema → pkg.incoming`、`pkg.outgoing → sibling`，退 `2`。但模块顶层 `yield 42` 退 `0`。见 `src/codist/arch_layers.py:273`、`src/codist/arch_layers.py:295`、`src/codist/arch_layers.py:380`。 | `ast.parse` 成功不代表源码可编译。 |
| 6. 基线与不变项 | **当前内容核对通过** | 真仓重扫 49 条，`from/to` 顺序逐条相等，全部为 `supervisor/M3`；含源码位置的盘点也逐行相同。ARCH 与 rev20 字节相同；`arch_layers.py` 为 **398/400 行**。真仓 CLI 退 `0`：阻塞 `0`、stale `0`、其他告警 `6`。见 `dispatch/C6/verify-r2.py:19`、`src/codist/arch_ratchet.py:34`。 | `git diff HEAD -- tests arch/ratchet.json` 为空，唯一未跟踪测试为 `tests/test_arch_layer_imports.py`。允许清单本身未跟踪，修改时间早于 r4；能验证当前内容与既有盘点一致，不能用 Git 证明本轮从未写过它。 |
| 7. 文档投影 | **r3 文档 P2 关闭** | 独立运行指定单测：`Ran 1 test`、`OK`、退出 `0`。它逐码比较分组、修复建议和责任人；四码均为 `8.5 架构 / C4`，各自建议与常量一致。见 `tests/test_drawing_codes_have_fix.py:78`、`docs/DRAWING-CODES.md:86`、`docs/DRAWING-CODES.md:107`、`src/codist/drawing_codes.py:685`、`src/codist/drawing_codes.py:707`。 | 无。 |

**r3 退出码与路径**
- `for`、`with … as`、`match` 捕获、`:=`、嵌套 `global` 赋值、`globals()["store"]` 写入、外部星号导入：有同名子模块时，七格均为 `2 / E_ARCH_LAYER_IMPORT_INPUT / pkg.store`。`for` 无子模块时是 `2 / E_ARCH_LAYER_IMPORT / arch_schema → pkg`。
- `store: int` 和 `store=42; del store`：把子模块置于禁止层，两格均为 `2 / E_ARCH_LAYER_IMPORT / arch_schema → pkg.store`；只把子模块改为合法同层，两格均退 `0`，冷导入均得到子模块。与 `dispatch/C6/run/03-negatives.out:16` 起的收据一致。
- 扩展探针：`if`、`else`、`try`、`while` 内赋值，模块级 `try: from math import pi as store`，以及推导式中向外层绑定的 `:=`，均退 `2 / INPUT / pkg.store`。普通推导式和生成器的循环变量、类体局部赋值、异步函数内局部 `async for` / `async with` 目标、生成器函数内局部 `yield` 赋值，以及只有 `__all__=["store"]` 的包，均退 `0` 并冷导入合法子模块。见 `src/codist/arch_layers.py:165`。

**三个 P1 的最小反例**

复现共用 `tests/test_arch_layer_imports.py:47` 的 `package_import_check` 夹具：调用方 `arch_schema` 属于 `domain`，包 `pkg` 属于禁止依赖的 `io`，允许清单为空。以下路径均相对 `src/codist/`。

| P1 | 文件内容 | 期望 | 实得 |
|---|---|---|---|
| 1. 写包属性未被识别 | `arch_schema.py`：`from .pkg import store`。`pkg/__init__.py` 三行：`import sys`、`put = setattr`、`put(sys.modules[__name__], "store", 42)`。无 `pkg/store.py`。 | `2 / E_ARCH_LAYER_IMPORT / arch_schema → pkg` | **`0`，无 finding**；冷导入得到整数 `42`。再加同层 `pkg/store.py`，期望改为 `2 / INPUT / pkg.store`，实得仍为 `0`。 |
| 2. 空包也有属性 | `arch_schema.py`：`from .pkg import __name__`。`pkg/__init__.py` 为空，无 `pkg/__name__.py`。 | `2 / E_ARCH_LAYER_IMPORT / arch_schema → pkg` | **`0`，无 finding**；冷导入得到包名字符串。即使加上同层 `pkg/__name__.py`，也没有加载它。 |
| 3. 不可编译的初始化器放行 | `arch_schema.py`：`from .pkg import store`。`pkg/__init__.py`：`yield 42`。同层 `pkg/store.py`：`y=1`。 | `2 / E_ARCH_LAYER_IMPORT_INPUT`，指明初始化器不可用 | **`0`，无 finding**；CPython 冷导入在初始化器第 1 行报 `SyntaxError: 'yield' outside function`。 |

验证方式：真仓运行独立 `python -m codist.arch check`；夹具因只读环境仅在内存提供文件内容和目录枚举，执行生产 `codist.arch` 的 `__main__`、参数解析及完整检查，未替换绑定判据。运行时对照使用 CPython 3.12.9 冷导入。未改文件，未跑全量套件。

**静态边界：** 当前实现识别静态导入、列举的 AST 绑定目标和按名称匹配的动态调用；它不追踪任意别名、对象属性写入、装饰器或外部调用的副作用，也不模拟导入钩子。**这个边界没有写清。** `arch/ARCH-0001.md:2451` 只说“静态比对源码导入”；`tests/test_arch_layer_imports.py:48` 的注释只解释嵌套模块如何归层。两处均未说明哪些情况会交给人工，更没有说明目前这些情况会直接退 `0`。

**最小修复面**
- 在 `src/codist/arch_layers.py:190` 让“确定未绑定”有可复核的依据：纳入解释器预置包属性；对无法证明无命名空间副作用的初始化器返回“不确定”，不要继续只补动态调用拼写。
- 在 `src/codist/arch_layers.py:295` 增加**只编译、不执行**的校验，复用现有 INPUT 错误路径。把上述三个反例固化为 CLI 回归，并保留合法纯子模块退 `0` 的对照。
- 先在测试注释写明机器与人工的分界；已注册的 rev20 正文不动。无需扩充 49 条允许清单或放宽行数棘轮。