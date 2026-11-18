# C6-r8：命名空间包的属性集合 + 把两个哨兵命名写清

`dispatch/C6/review-r7.md`：P0=0，**P1=1**，复杂度 P2=1。r6 三条原例全关。本轮只做两件小事，不加机制。

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`dispatch/C6/**`。
不改 ARCH、`arch/ratchet.json`、`arch/layers-allowlist.json`。不注册/签字/rebuild/全量套件/codex。

## 修一（P1）：命名空间包没有 `__init__` 注入的那些属性

反例：`pkg/` 下**没有** `__init__.py`，只有 `pkg/__cached__.py`（或 `__builtins__.py`，归 `cli`）；
`arch_schema`（`domain`）写 `from .pkg import __cached__`。CPython 用 `NamespaceLoader` 得到的是子模块，
包上起初没有 `__cached__` / `__builtins__`。门禁现在对所有包共用一份属性集合，在找子模块前就判成包边 → 退 0。

**改法**：`_import_targets` 里按"该包有没有 `__init__.py`"选集合（`base in modules` 就是有初始化器）：

```python
anchored = base in modules        # __init__.py 存在
attributes = _SELF_ATTRIBUTES if anchored else _NAMESPACE_ATTRIBUTES
```

`_NAMESPACE_ATTRIBUTES` 只放命名空间包实际有的（用 CPython 3.12 `NamespaceLoader` 实测过的那组）：
`__name__` / `__doc__` / `__package__` / `__loader__` / `__spec__` / `__path__` / `__file__`，
再加上模块对象自身继承来的（`dir(types.ModuleType)`）。

回归：`__cached__`、`__builtins__` 各两格——
- 命名空间包（无 `__init__.py`）+ 同名 `.py` 在禁止层 ⇒ `E_ARCH_LAYER_IMPORT`，path `arch_schema → pkg.__cached__`；
- 普通包（空 `__init__.py`）+ 同名 `.py` ⇒ 仍判包边（`arch_schema → pkg`），因为初始化器跑过、属性已在。

## 修二（P2）：把 `bound["*"]` 的三种含义拆成两个具名哨兵

现在 `bound["*"]` 可能是：不存在 / 空集合（动态写入）/ 非空集合（具名删除）。读的人得把写入端和读取端拼起来。
改成两个模块级常量并改注释：

```python
OPAQUE = "\x00opaque"        # 动态写入：任何名字都不判
DELETED = "\x00deleted"      # 具名删除造成的保守 opaque，值是被删的名字
```

`_possible_package_bindings` 返回的 dict 里这两个键各司其职，`_import_targets` 分别读。
行为不变——**只改命名与注释，不改判定结果**，把「删除触发的 opaque 只对包内兄弟名局部撤销」这条例外写进 docstring 一句。

## 不变

- r1–r7 全部用例结论不变（这轮不加新判定，只加命名空间包的分支）。
- 行数仍 ≤400（现在 394）。
- `arch/ARCH-0001.md` 与快照逐字节相同；49 条基线逐条不变；`arch check` 0 阻塞、stale 0。
- `run/03-negatives.out` 追加新格、保留全部历史行；`01/02/04` 重生成；`report-r8.md`。
