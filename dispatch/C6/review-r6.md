**P0：0；P1：3；保守误拒：3；边界：5。不能作为 AC-104.4 的机器门提交。**

r5 的两个原例均已关闭，r6 的 16 格退出码和路径均与收据一致。阻塞提交的是三个新反例：经中间模块读取包属性、函数延迟导入、导入真实的 `__main__.py`。三格都存在未登记的越层边，生产 CLI 均退 `0`，`findings=[]`。

| 项 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| r1 P1×2 | 两条原例均关闭 | 相对、绝对嵌套导入均退 `2 / arch_schema → pkg.store`。不同目录的 `same.py` 可区分，未归层源、目标均退 `2` | 无原例残留 |
| r2 P1×1 | 原例关闭 | `store=42` 无子模块时报 `arch_schema → pkg`，有同名子模块时报 `INPUT / pkg.store`，均退 `2` | 无原例残留 |
| r3 P1×1、P2×2 | 三条原例均关闭 | `for` 等绑定已阻塞。纯注解、赋值后直接删除，均可放行合法子模块。四个诊断码的文档投影测试本次 12 项全过 | 已接受的误拒另列 |
| r4 P1×3、P2×1 | 四条原例均关闭 | 动态写入和裸装饰器受阻，`__name__` 判包边，不可编译的初始化器退 `2`。测试模块 docstring 用 7 行交代静态范围、误拒及 R3/R15 分工 | 编译保证限于初始化器 |
| r5 P1×2 | 两条原例均关闭 | `store=42` → 直接导入 `reader` → `del store`，有、无子模块及同一行三格均退 `2 / E_ARCH_LAYER_IMPORT / pkg.reader → pkg`。`__annotations__`、`__class__` 有、无同名子模块四格均退 `2 / E_ARCH_LAYER_IMPORT / arch_schema → pkg` | 推广到其他导入时序和 dunder 名时，出现下列三个 P1 |
| 普通绑定与顺序 | 点名各格通过 | `if/try/for/while` 内赋值、`with as`、`match`、星号解包、`except as`、`global`、重导出和条件导入，有同名子模块均退 `2 / INPUT / pkg.store`。仅设 `__all__` 退 `0`，扫描到 `arch_schema → pkg.store`。同一行先导入后绑定再删除，退 `0`，目标为 `pkg.store` | 函数内导入的执行时刻仍会判错 |
| 显式子模块与路径冲突 | 通过 | 即使父包有 `sub=42`，`import codist.pkg.sub`、带 `as`、`from codist.pkg.sub import y` 均退 `2 / arch_schema → pkg.sub`。`store.py` 与 `store/__init__.py` 并存退 `2 / INPUT / pkg.store` | 无原例残留 |
| 失败关闭 | 初始化器通过，普通模块有例外 | 初始化器读失败、语法错误、顶层 `yield` 均退 `2 / INPUT / pkg.store`。未归层两端分别报 `arch_schema → pkg.incoming`、`pkg.outgoing → sibling` | 普通 `pkg/store.py` 仅写 `yield 42` 实退 `0`。按本轮“正常写法”口径未计 P1 |
| 不变项 | 通过 | 真仓重扫 49 条边，顺序、源码位置和盘点逐行相等，全部为 `supervisor/M3`。两份 ARCH 字节相同，ratchet 和 allowlist 的 SHA-256 与 r6 开工记录相同。实现恰为 400 行。真仓 CLI 退 `0`，阻塞 0、stale 0、其他告警 6 | `git diff HEAD -- tests` 为空。新增测试模块与 allowlist 均未跟踪，allowlist 的比对依据是哈希 |

**三个 P1 的最小反例**

以下文件均相对 `src/codist/`，使用 `package_import_check` 的空允许清单夹具。夹具仅将文件读写和目录枚举放在内存中，执行生产 `codist.arch` 的 `__main__`。实际绑定另用 CPython 3.12.9 冷导入核对。真仓检查使用独立 CLI 进程，全程只读，未跑全量套件。

**1. 中间模块使已发生的包属性读取丢边。** `pkg` 属于 `io`，`pkg.bridge`、`pkg.reader` 属于 `domain`，禁止 `domain → io`。没有 `store.py`。

```text
pkg/__init__.py  | store=42
                 | from . import bridge
                 | del store
pkg/bridge.py    | from . import reader
pkg/reader.py    | from . import store
```

期望 `2 / pkg.reader → pkg`，实得 **`0`**。冷导入后 `reader.store == 42`。扫描结果只有 `pkg → pkg.bridge` 和 `pkg.bridge → pkg.reader`。初始化器只记录直接导入的 `bridge`，漏掉同一时段执行的 `reader`。见 [arch_layers.py:193](F:/codist/src/codist/arch_layers.py:193)。

**2. 模块在删除前加载，函数却在删除后才执行导入。** `pkg`、`pkg.reader` 属于 `domain`，`pkg.store` 属于禁止依赖的 `cli`。

```text
pkg/__init__.py  | store=42
                 | from . import reader
                 | del store
pkg/reader.py    | def get():
                 |     from . import store
                 |     return store
pkg/store.py     | pass
```

期望 `2 / pkg.reader → pkg.store`，实得 **`0`**。包初始化完成后调用 `reader.get()`，返回 `pkg.store` 模块。扫描器却把函数体中的导入判为 `pkg.reader → pkg`。提前绑定证据只标记来源模块，无法区分导入语句何时执行。见 [arch_layers.py:234](F:/codist/src/codist/arch_layers.py:234)。

**3. 真实的 `__main__.py` 被判成父包。** `arch_schema` 和 `pkg` 属于 `domain`，`pkg.__main__` 属于禁止依赖的 `cli`。

```text
arch_schema.py   | from .pkg import __main__
pkg/__init__.py  | （空文件）
pkg/__main__.py  | value=1
```

期望 `2 / arch_schema → pkg.__main__`，实得 **`0`**。冷导入得到 `pkg.__main__` 模块，扫描结果却只有 `arch_schema → pkg`。现行规则在查看同名子模块之前，就按名称两端的双下划线选定了父包。见 [arch_layers.py:233](F:/codist/src/codist/arch_layers.py:233)。

**保守误拒与边界**

- **保守误拒共 3 种。** 未执行函数体中的 `Call`、处理器退出后已清除的 `except … as store`、初始化器内的 `import codist.pkg.store as store`，都可能让合法导入退 `2 / INPUT`，按约定接受。
- **边界 1。** 运算符或描述符重载产生的隐式包属性写入，交 R3/R15；裸装饰器已由机器门覆盖。
- **边界 2。** C 扩展或导入钩子修改命名空间，交运行时验证。
- **边界 3。** 其他包改写 `sys.modules`，交运行时验证。
- **边界 4。** `exec`、`eval` 动态生成的绑定，交人工评审和运行时验证。
- **边界 5。** 子模块主动反写父包，交人工评审和运行时验证。反例 1 的 `bridge` 和 `reader` 都只导入，均未反写父包。

**最小修复面**

- 对 `del` 前后的读取，只在能定位到**具体导入语句及其执行阶段**时选定唯一目标。间接导入或函数延迟执行无法确定时，保留可能越层的边，或返回 `E_ARCH_LAYER_IMPORT_INPUT`。用反例 1、2 锁住两个相反方向，同时保留同一行先导入后绑定的合法对照。
- 对存在同名文件的 dunder 成员，同时检查子模块候选。保留 `__annotations__`、`__class__`、`__name__` 的包边回归，并用反例 3 锁住 `__main__.py` 的禁止层。