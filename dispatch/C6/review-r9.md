**P0：0；P1：0；保守误拒：4；边界：6。能作为 AC-104.4 的机器门提交。**

r8 的三条 P1 均已关闭。用 CPython 3.12.9 和内存文件夹具复跑了生产 `arch check` 入口，结果与 r9 收据吻合。复核全程只读，未跑全量测试套件。保守误拒和边界沿用 r7/r8 的分类计数。

| 复核项 | 退出码、`path` 与实际边 |
|---|---|
| `del __cached__` | 有同名子模块时退 `2`，`E_ARCH_LAYER_IMPORT_INPUT`，`path=pkg.__cached__`。无同名子模块时退 `0`，无 finding，保留 `arch_schema → pkg`。 |
| `del __builtins__` | 有同名子模块时退 `2`，`E_ARCH_LAYER_IMPORT_INPUT`，`path=pkg.__builtins__`。无同名子模块时退 `0`，无 finding，保留 `arch_schema → pkg`。 |
| `class C: from .__tools import value` | 跨层退 `2`，`E_ARCH_LAYER_IMPORT`，`path=arch_schema → _C__tools`，定位到源文件第 2 行。同层退 `0`，无 finding，仍保留同一条边。 |
| 裸 `import codist` | 命名空间根退 `2`，`E_ARCH_LAYER_IMPORT`，`path=arch_schema → __init__`。带 `__init__.py` 的普通根退 `0`，无 finding，边集为空。 |
| 类内私有名与别名 | `__x__` 保持原名，嵌套 `class __Inner` 命中 `_Inner__tools`。`from .pkg import __x as __alias` 的字节码保留原始 from-list `__x`，取成员时用 `_C__x`。`import __x as __alias` 的导入目标是绝对名 `_C__x`，本地绑定是 `_C__alias`，未误连到 `codist._C__x`。这些结果与 Python 3.12 的私有名规则一致。([docs.python.org](https://docs.python.org/3.12/reference/expressions.html)) |
| r1–r8 回归 | 历史用例按各轮已接受的结论全部通过。仅有 `__all__` 或纯注解时退 `0`，保留 `arch_schema → pkg.store`。间接读取后删除仍报 `pkg.reader → pkg`，延迟读取同名子模块仍退 `2 / INPUT`，`path=pkg.store`。不可编译的初始化器仍阻塞，显式 `import codist.pkg.__cached__` 仍命中子模块。 |
| 真仓与基线 | 真仓 CLI 退 `0`，阻塞 `0`、stale `0`、既有告警 `6`。49 条越层边与 allowlist 逐条同序，源码位置与盘点逐行相等，归属均为 `supervisor/M3`。两份 ARCH 逐字节相同，ratchet 对 HEAD 无差异，allowlist 的 SHA-256 与 r2 收据一致。 |
| 文件与收据 | 实现恰好 `400` 行。`git diff HEAD -- tests` 为空，新增测试文件和 allowlist 仍未跟踪。负例收据前 82 行的原始字节 SHA-256 为 `dc12f91bd6740caefbfd32d9eaf80f60d1836c6a80f7b27aae7a999b77eb6607`，第 83–92 行是 r9 的 10 格。[r9 收据](F:/codist/dispatch/C6/run/03-negatives.out:83) |

**复杂度**

判据可以用三步讲清。先按导入所在的最内层类确定私有名，再用文件索引区分包与子模块。未删除的包自带属性直接记包边。存在同名子模块时，若删除或动态写入使归属不确定，就报 `INPUT`；仅由删除引起的不确定性，对包内未删除的兄弟名有明确例外。本轮无复杂度 P2。

**最小修复面**

无。