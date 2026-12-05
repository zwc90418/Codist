**P0：0；P1：1；保守误拒：4；边界：6。不能作为 AC-104.4 的机器门提交。**

r6 的三个 P1 原例全部关闭。剩余一个 P1 是**命名空间包的越层子模块被判成父包，CLI 退 `0`**。`__cached__.py` 和 `__builtins__.py` 两个反例共用一个根因。以下夹具使用 CPython 3.12.9、内存文件系统和生产 `arch check` 入口，未改文件，未跑全量套件。

| 逐项复核 | 结论与证据 |
|---|---|
| r1 两个 P1 | 均关闭。相对、绝对子模块导入均退 `2 / arch_schema → pkg.store`。重导出退 `2 / pkg → ledger_store`。不同目录的 `same.py` 可区分，未归层源、目标均报 `E_ARCH_LAYER_IMPORT_INPUT`。 |
| r2 一个 P1 | 关闭。`store=42` 无同名子模块时判包边，有同名子模块时退 `2 / E_ARCH_LAYER_IMPORT_INPUT / pkg.store`。 |
| r3 一个 P1、两个 P2 | 绑定漏报关闭。纯注解可走合法子模块，`del` 后的拒绝按 r7 口径计入保守误拒。四个诊断码的文档投影已有定向测试通过记录。 |
| r4 三个 P1、一个 P2 | 动态写入、`__name__`、不可编译初始化器三个原例均关闭。测试模块说明已写明静态检查范围及 R3/R15 分工，原 P2 关闭。 |
| r5 两个 P1 | 均关闭。直接读取再删除，无子模块时报 `pkg.reader → pkg`，有子模块时报 `INPUT / pkg.store`。`__annotations__`、`__class__` 的原例均判包边。 |
| r6 间接读取 | **关闭。** `bridge → reader`、无 `store.py`，实测退 `2 / E_ARCH_LAYER_IMPORT`，`path=pkg.reader → pkg`。 |
| r6 延迟导入 | **关闭。** 函数内读取、有 `store.py`，直接和经 `bridge` 两格均实测退 `2 / E_ARCH_LAYER_IMPORT_INPUT`，`path=pkg.store`。 |
| r6 `__main__` | **关闭。** 空初始化器加 `pkg/__main__.py`，实测退 `2 / E_ARCH_LAYER_IMPORT`，`path=arch_schema → pkg.__main__`。 |
| 普通静态写法 | `if/try/for/while`、`with as`、`match`、星号解包、`except as`、`global`、条件导入及重导出，在同名子模块夹具中均阻塞。仅有 `__all__` 或纯注解时，合法子模块退 `0`。`_private.py` 越层退 `2 / arch_schema → pkg._private`。空普通包的 `from .pkg import __init__` 判包边符合 CPython 语义，`__init__` 确实在 `dir(types.ModuleType)` 中。 |
| 显式导入与失败关闭 | 显式子模块仍判子模块边。读取失败、语法错、初始化器编译错、文件与子包路径冲突、未归层端点均有阻塞路径。**编译保证仅覆盖初始化器**。普通 `pkg/store.py` 只写 `yield 42`，本次实测仍退 `0`，沿用 r6 对非法源码的口径，未计入正常写法 P1。[编译分支](F:/codist/src/codist/arch_layers.py:287) |
| 基线与 Git | 真仓重扫的 49 条越层边与允许清单逐条同序，含源码位置的盘点也逐行相等。真仓 CLI 退 `0`，阻塞 0、stale 0、其他告警 6。两份 ARCH 字节相同，ratchet 对 HEAD 无差异，allowlist 的 SHA-256 与 r2 收据相同。实现 **394/400 行**。`git diff HEAD -- tests` 为空，新增测试文件仍未跟踪。 |
| 历史证据 | `03-negatives.out` 当前为旧段 63 行加 r7 段 15 行，旧的 `exit=0` 仍在原位。r7 收据记载按字节追加。该文件未跟踪，未找到独立的 r6 原件或当时的前缀哈希，故**能确认段落与旧结论保留，不能独立证明前 63 行逐字节未改**。[历史段与新增段分界](F:/codist/dispatch/C6/run/03-negatives.out:64) |

**P1 最小反例**

使用现有 `package_import_check` 夹具。`arch_schema` 与 `pkg` 归 `domain`，`pkg.__cached__` 归 `cli`，`domain` 禁止依赖 `cli`。源码只需两个文件，`pkg/` 下**没有** `__init__.py`。

| 文件 | 完整内容 |
|---|---|
| `src/codist/arch_schema.py` | `from .pkg import __cached__` |
| `src/codist/pkg/__cached__.py` | 空文件 |

**期望**退 `2 / E_ARCH_LAYER_IMPORT`，`path=arch_schema → pkg.__cached__`。**实得**退 `0`，`findings=[]`，扫描器只记录 `arch_schema → pkg`。把文件和导入名同时换成 `__builtins__`，结果相同。

这两格静态可判。目录有无 `__init__.py`、同名 `.py` 是否存在，都已进入扫描索引。用 CPython 标准 `NamespaceLoader` 冷导入，包上起初没有这两个属性，两个 `from` 都取得对应子模块。当前实现却对所有包共用 `_SELF_ATTRIBUTES`，在查询子模块前就返回父包。[属性集合](F:/codist/src/codist/arch_layers.py:131) · [提前返回的位置](F:/codist/src/codist/arch_layers.py:223)

**保守误拒与边界**

- **保守误拒 4 类。** 删除已绑定名后，其他合法成员也可能被拒；未调用函数体里的 `Call`、处理器退出后已清除的 `except … as` 名字、`import pkg.mod as name` 重导出，也可能使合法子模块退 `2 / INPUT`。前三轮收据中的相应原例按 r7 约定接受。
- **边界 6 类。** r5 的五类继续交 R3/R15：运算符或描述符副作用、C 扩展或导入钩子、`sys.modules` 改写、`exec`/`eval`、子模块反写父包。第六类是运行时导入时序，含间接、延迟、循环和并发导入。
- **复杂度 P2：1。** 绑定采集和目标选择仍能简述，但 `bound["*"]` 的缺席、空集合、非空删除集合有三种含义。读取方还会为包内未删除的兄弟名局部撤销 opaque。读者必须把写入和读取两个函数拼起来才能判断具体结果，而且“删除后整包 opaque”没有说出这个例外。值得把这三种含义显式命名。[写入端](F:/codist/src/codist/arch_layers.py:178) · [读取端](F:/codist/src/codist/arch_layers.py:227)

**最小修复面**

用现有索引区分普通包与命名空间包，只让该类包实际提供的属性提前走包边。为 `__cached__`、`__builtins__` 各加一组普通包和命名空间包对照，断言退出码及精确 `path`。修复所需信息都在扫描阶段。