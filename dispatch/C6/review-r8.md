**P0：0；P1：3；保守误拒：4；边界：6。不能作为 AC-104.4 的机器门提交。**

r7 的命名空间包 P1 和哨兵复杂度 P2 均已关闭。阻塞提交的是另外三种静态可判的导入，生产 `arch check` 入口均返回 `0`，`findings=[]`。本轮使用 CPython 3.12.9、内存文件夹具和冷导入复核，全程只读，未跑全量套件。

| 逐项复核 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| r7 的 `__cached__` | 关闭 | 命名空间包退 `2`，`path=arch_schema → pkg.__cached__`。空普通包退 `2`，`path=arch_schema → pkg`。冷导入分别得到子模块和字符串。 | 普通包显式删除该名时，见 P1① |
| r7 的 `__builtins__` | 关闭 | 命名空间包退 `2`，`path=arch_schema → pkg.__builtins__`。空普通包退 `2`，`path=arch_schema → pkg`。冷导入分别得到子模块和字典。四格均报 `E_ARCH_LAYER_IMPORT`。 | 同 P1① |
| 特殊名、子包与冲突 | 所测对照通过 | 两种包的 `from .pkg import __init__` 均指向 `pkg`。`__main__`、`_private`、子包 `pkg.child`、显式 `import codist.pkg.__cached__` 均命中各自的禁止层。文件与同名普通子包冲突退 `2 / E_ARCH_LAYER_IMPORT_INPUT`。 | 类内双下划线名、根命名空间包见 P1②③ |
| r1–r7 历史结论 | 原例未见回退 | 相对及绝对导入、重导出、同名源区分、未归层端点均保持原结果。间接读取后删除仍报 `pkg.reader → pkg`，延迟读取同名子模块仍报 `INPUT / pkg.store`。仅有 `__all__` 或纯注解时退 `0` 且保留 `pkg.store` 边。不可编译的初始化器仍阻塞。 | 沿用 r7 的 4 类保守误拒和 6 类运行时边界 |
| 基线与 Git | 不变项通过 | 真仓重扫的 49 条边与允许清单逐条同序，含源码位置的盘点也逐行相等。真仓 CLI 退 `0`，阻塞 0、stale 0、其他告警 6。两份 ARCH 逐字节相同。ratchet 对 HEAD 无差异，allowlist 哈希与 r2 收据一致。实现 `399/400` 行。 | `git diff HEAD -- tests` 为空。新增测试文件和 allowlist 仍未跟踪。 |
| 哨兵复杂度 | r7 P2 关闭 | `_possible_package_bindings` 分别收集可能绑定、动态写入 `OPAQUE`、具名删除 `DELETED`。`_import_targets` 先认包自带属性，再判同名子模块或不确定绑定。只有删除导致的不确定性，才会对包内未删除的兄弟名局部放宽。 | 自带属性提前返回的正确性见 P1① |

**P1 最小反例**

1. **普通包删除预置属性后，越层子模块被记成父包。** 令 `arch_schema` 和 `pkg` 属于 `domain`，`pkg.__cached__` 属于禁止依赖的 `cli`。`arch_schema.py` 写 `from .pkg import __cached__`，`pkg/__init__.py` 只写 `del __cached__`，再建空的 `pkg/__cached__.py`。冷导入得到该子模块，门禁却退 `0`，只记录 `arch_schema → pkg`。把三处名字换成 `__builtins__` 得到同一结果。初始化器只有一条无条件删除，在外部读取前已经完成。删除对象和候选子模块都静态可见。当前采集器只记录先前在 AST 中见过绑定的删除，读取端又直接返回包边。[删除采集](F:/codist/src/codist/arch_layers.py:185) · [属性提前返回](F:/codist/src/codist/arch_layers.py:228)

2. **类体内的私有模块名漏边。** 令 `arch_schema` 属于 `domain`，`_C__tools` 属于 `cli`。`arch_schema.py` 写两行 `class C:` 和缩进的 `from .__tools import value`，同目录 `_C__tools.py` 只写 `value = 42`。冷导入得到 `C.value == 42`，反汇编显示 `IMPORT_NAME _C__tools`。门禁退 `0`，没有记录任何从 `arch_schema` 发出的边。应报 `arch_schema → _C__tools`。类名和导入名在编译时已经确定，当前 `ast.walk` 收集导入时丢失了所属类。[导入收集](F:/codist/src/codist/arch_layers.py:304) ([docs.python.org](https://docs.python.org/3/reference/expressions.html))

3. **显式导入根命名空间包时漏边。** 在夹具中省略 `src/codist/__init__.py`，把 `arch_schema` 声明为 `domain`、扫描器使用的根包 ID `__init__` 声明为 `cli`。`arch_schema.py` 只写 `import codist`，门禁退 `0`、边集为空。同一夹具换成 `from codist import __path__`，立即退 `2`，`path=arch_schema → __init__`。冷导入确认根对象由 `NamespaceLoader` 加载。两种写法的目标包相同，根目录也已在索引中。`_local_target` 的 `name != PACKAGE_NAME` 条件单独排除了第一种写法。[根包 ID 与目标筛选](F:/codist/src/codist/arch_layers.py:146)

**最小修复面**

- 把可删除的预置属性纳入具名删除判定，并在自带属性提前返回前检查该名字。存在同名子模块时，至少以 `E_ARCH_LAYER_IMPORT_INPUT` 关闭。
- 收集导入时保留所属类，对适用的私有导入名执行编译期改写。
- 让显式根包导入复用已有根包 ID。为三项各加一组生产 CLI 断言，锁定退出码和目标 `path`。三项均可用源码和目录索引完成。