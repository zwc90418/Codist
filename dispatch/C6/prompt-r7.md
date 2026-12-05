# C6-r7：删掉时序建模（简化），dunder 判据改用解释器自带集合

`dispatch/C6/review-r6.md`：P0=0，P1=3。三条 P1 都来自同一件事——**试图静态推断"某条导入语句执行时包属性还在不在"**。
这条路要模拟导入时序（间接导入、函数延迟执行），越补越复杂，而且注定补不全。

**本轮改法：不做时序推断。见到 `del` 就判"这个包说不清"，整包 opaque。** 逻辑变短、失败方向变保守，三类 P1 一起消失。
另外把 dunder 判据从"手写字符串规则"换成解释器自带属性集合（修 `__main__.py` 那格）。

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`dispatch/C6/**`。
不改 ARCH、`arch/ratchet.json`、`arch/layers-allowlist.json`。不注册/签字/rebuild/全量套件/codex。

## 改动一：删除 `early` / 位置追踪，改成「del 有绑定的名字 ⇒ opaque」

删掉：`EarlyBindings`、`entries`、`_import_entries`、`_position`、`_import_targets` 的 `source`/`early` 参数、
以及 `_possible_package_bindings` 里那段"记录删除前可见绑定"的代码。

换成：模块级 `del <name>`，若 `<name>` 在 `bound` 里（即之前被绑过），直接把整包标为 opaque（`bound["*"] = set()`）。
理由：导入方可能在 `del` 之前或之后执行，静态无法判定 → 不判定。

结果（这就是期望行为，不是退化）：
- 无同名子模块 ⇒ 包边（`pkg.reader → pkg` 这类边不会再丢）；
- 有同名子模块 ⇒ `E_ARCH_LAYER_IMPORT_INPUT`（不猜）。

**受影响的既有用例（按新结论改断言，不算放宽）**：
`package_binding_cases` 的 `deleted-binding`、`package_r6_cases` 的 `read-before-del-with-child`、
`read-before-binding-same-line`、`read-after-del` → 全部改为 INPUT（`pkg.store`）。
`read-before-del-no-child` 保持 `E_ARCH_LAYER_IMPORT / pkg.reader → pkg`。

## 改动二：dunder 用解释器自带集合，不再手写规则

现在用 `name.startswith("__") and name.endswith("__")` 判包边，把 `__main__.py` 这种**真子模块**也当成包属性了，
于是漏掉 `arch_schema → pkg.__main__` 的越层边。

换成模块级常量（一行算出来，不再靠手写清单）：

```python
_SELF_ATTRIBUTES = frozenset(dir(types.ModuleType) | {
    "__name__", "__doc__", "__package__", "__loader__", "__spec__",
    "__file__", "__cached__", "__builtins__", "__path__", "__annotations__",
})
```

判定：`alias.name in _SELF_ATTRIBUTES` ⇒ 包边；否则照常走子模块/opaque 逻辑。
`__main__` / `__init__` 不在集合里 ⇒ 有同名子模块就是子模块边。

回归：r6 的 `__annotations__` / `__class__` / `__name__` 六格维持包边；**新增**
`__main__.py`（禁止层）+ 空初始化器 ⇒ `E_ARCH_LAYER_IMPORT / arch_schema → pkg.__main__`。

## 必须补的回归（真实 `arch check`）

1. 交付里 r6 的三个反例全部不再退 0：
   - `store=42` / `from . import bridge` / `del store`；`bridge.py` = `from . import reader`；`reader.py` = `from . import store`；
     无 `store.py`、`pkg` 为 io、`pkg.reader` 为 domain ⇒ `E_ARCH_LAYER_IMPORT / pkg.reader → pkg`。
   - 同前但 `reader.py` = `def get(): from . import store`（函数内导入）、有 `pkg/store.py` ⇒ INPUT。
   - `from .pkg import __main__` + `pkg/__main__.py`（cli）⇒ `E_ARCH_LAYER_IMPORT / arch_schema → pkg.__main__`。
2. 对照格不变：`__all__=["store"]`、纯注解 ⇒ 子模块边退 0；`from . import store` 干净自绑定 ⇒ 子模块边退 0。
3. r1–r5 其他用例结论不变（除上面点名的四个 del 相关断言）。

## 收尾

- 行数应当**下降**（目标 ≤380，硬上限 400）。
- `arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 逐字节相同；49 条基线逐条不变；`arch check` 0 阻塞、stale 0。
- `run/03-negatives.out` 追加新格（保留全部历史行）；`01/02/04` 重生成；写 `report-r7.md`。
- 测试模块 docstring 补一句：`del` 会让整包判 opaque（保守取舍）。
