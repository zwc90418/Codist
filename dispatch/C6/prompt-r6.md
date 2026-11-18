# C6-r6：三个小修（顺序敏感绑定、dunder 属性、裸装饰器）

`dispatch/C6/review-r5.md`：P0=0，**P1=2**，边界 5 条（已按口径归档，不再追）。r4 的三条原例全关。
本轮只修两条**正常写法**漏报，外加一条同族补丁，不做任何扩展：

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`dispatch/C6/**`。
不改 ARCH、`arch/ratchet.json`、`arch/layers-allowlist.json`。不注册/签字/rebuild/全量套件/codex。
**`arch_layers.py` 上限 400 行**（现在 399）。压不进 400 就照最终形态落地、回执写明确切行数并 `blocked`，别动棘轮。

## 修一：`del` 不能抹掉之前已经发生的绑定（P1）

反例：`pkg/__init__.py` = `store=42` / `from . import reader` / `del store`；`pkg/reader.py` = `from . import store`。
执行到 `reader` 时 `store` 确实已绑定（CPython 冷导入 `reader.store == 42`），但现在的实现用最后的 `del`
把整条证据删了，`pkg.reader → pkg` 这条边就丢了；有同名子模块时还错记成 `pkg.reader → pkg.store`。

**改法**：绑定证据带位置（`(lineno, col_offset)`）。`del name` 只删除**位置在它之前**的绑定，
之后重新赋值的绑定保留。不用模拟导入顺序，只要不把"先绑定后删除"当成"从没绑定"。

回归（都走真实 `arch check`）：
- 上面这个三文件反例：无 `store.py` ⇒ 必须报 `pkg.reader → pkg`（`E_ARCH_LAYER_IMPORT`），不得退 0；
- 加同层 `pkg/store.py` ⇒ 至少不得退 0，且路径不得写成 `pkg.store`（写成 `pkg.store` 或 INPUT 都不算通过）；
- 对照：`store=42\ndel store`（无中间导入）仍判"未绑定"⇒ 合法同层子模块退 0（r3 已锁，不许回退）。

## 修二：`__x__` 一律按包边（P1）

反例：空 `pkg/__init__.py`，`from .pkg import __annotations__`（或 `__class__`）。CPython 得到模块属性，
门禁却退 0。现有十项清单永远补不全。

**改法**：名字以 `__` 开头且以 `__` 结尾 ⇒ 一律判包边（有无同名子模块都一样），删掉那个手写清单。
回归：`__annotations__`、`__class__`、`__name__` 各测有/无同名子模块，四类均判包边。

## 修三：裸装饰器算 opaque（同族补丁，一行）

`@decorator` 会执行调用，但 AST 里不一定有 `ast.Call` 节点。`ast.walk` 里遇到任何
`FunctionDef` / `AsyncFunctionDef` / `ClassDef` 的 `decorator_list` 非空 ⇒ 整包 opaque。
回归：`@patch` 写 `fn.__globals__["store"]` 的初始化器 + 同名子模块 ⇒ INPUT（这条 r5 已经能过，改成不依赖 `Call` 的写法再锁一次即可）。

## 不动的东西

- 其他 r1–r5 全部用例结论不变，只许新增。
- 保守误拒（`def size(x)` 这类"任意 Call 即 opaque"、`except ... as`、`import codist.pkg.store as store`）
  **本轮不修**，已作为文档化的合同代价接受；测试 docstring 里写一句"保守误拒是 fail-closed 的取舍"即可。
- 5 条边界（运算符/描述符副作用、C 扩展、`sys.modules` 改写、`exec`/`eval`、子模块反写父包）已在评审里归档，
  不要把 docstring 扩写成第二份设计文档，一句话点到 R3/R15 即可。

## 证据与收据

- `run/03-negatives.out` 追加本轮各格（保留原有全部行）；
- `run/01-inventory.out`、`run/02-arch-check.out` 重生成（49 条逐条相等、阻塞 0、stale 0）；
- `run/04-target-tests.out`：指定测试组 + `tests.test_drawing_codes_have_fix` 全 OK；
- `report-r6.md`：`STATUS`、每格退出码、`arch_layers.py` 行数、49 条是否相等。

`arch/ARCH-0001.md` 必须与 `arch/ARCH-0001.rev20.md` 逐字节相同。
