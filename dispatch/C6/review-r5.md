**P0：0；P1：2；边界：5。不能作为 AC-104.4 的机器门提交。**

r4 的三个原例均已阻塞，但另有两类正常 Python 导入实测退 `0`、`findings=[]`。其中一类只用普通赋值、相对导入和 `del`，不依赖特殊属性或运行时改写。

| 项 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| **P1：初始化中途读取** | 越层边漏报或判错目标 | `pkg` 属于 `io`，`pkg.reader` 属于禁止依赖 `io` 的 `domain`。父包依次执行 `store=42`、`from . import reader`、`del store`；`reader.py` 执行 `from . import store`。冷导入得到整数 `42`。无 `store.py` 时门禁退 `0`，漏掉 `pkg.reader → pkg`；加同层 `store.py` 仍退 `0`，错记为 `pkg.reader → pkg.store`，实际子模块未加载。 | [arch_layers.py:193](F:/codist/src/codist/arch_layers.py:193) 用最后的 `del` 抹掉了早先可见的绑定。子模块只**读**父包，不是反写父包的边界情形。 |
| **P1：解释器属性漏项** | 空包也能漏掉越层边 | `arch_schema` 属于 `domain`，空包 `pkg` 属于禁止依赖的 `io`。`from .pkg import __annotations__` 冷导入得到 `dict`；换成 `__class__` 得到模块类型。两种名字各测有、无同名子模块，四格均退 `0`，实际均未加载子模块。应报 `arch_schema → pkg`。 | [arch_layers.py:133](F:/codist/src/codist/arch_layers.py:133) 的十项清单不是完整的模块属性集合。读取标准元数据不需要制造副作用。 |
| r4 三条 P1 | **原例全部关闭** | `setattr` 别名：有子模块退 `2 / INPUT / pkg.store`，无子模块退 `2 / IMPORT / arch_schema → pkg`。`__name__` 有无同名子模块均退 `2 / IMPORT / arch_schema → pkg`。初始化器 `yield 42` 退 `2 / INPUT / pkg.store`。 | `__name__` 原例关闭，不等于预置属性整类关闭。 |
| 普通绑定及重导出 | 所列绑定未见静默放行 | `if`、`try`、`for`、`while` 内赋值，以及 `with as`、`match`、星号解包、`except as`、`global` 赋值、条件导入，有同名子模块均退 `2 / INPUT / pkg.store`。`from .x import y as store` 无同名子模块退 `2 / IMPORT / arch_schema → pkg`。仅 `__all__=["store"]` 时合法子模块退 `0`。 | `except as` 有误拒，见下。 |
| 正常写法误拒 | **存在，不计入上述两条漏放 P1** | 最小例：初始化器仅有 `def size(x): return len(x)`，函数从未调用。外部 `from .pkg import store` 冷导入得到合法同层模块，门禁却退 `2 / INPUT / pkg.store`。`except … as store` 退出处理器后名字已清除，也得到同样误拒。 | 前例是“任意嵌套 `Call` 即 opaque”的合同代价，不是越层。另测全同层的 `import codist.pkg.store as store` 重导出也报同一 INPUT；[arch_layers.py:201](F:/codist/src/codist/arch_layers.py:201) 只识别 `ImportFrom` 自绑定。 |
| 显式子模块、子包、同名冲突 | 所测路径正确 | 即使父包 opaque，`import codist.pkg.store as x`、`from codist.pkg.store import value` 均退 `2 / IMPORT / arch_schema → pkg.store`。子模块换成 `pkg/store/__init__.py` 仍命中 `pkg.store`；与 `pkg/store.py` 并存则退 `2 / INPUT / pkg.store`。 | 显式导入本身判对，不代表其他模块从父包读取重导出时也判对。 |
| 失败关闭 | **初始化器范围内成立** | 初始化器注入读拒绝、语法错、不可编译，均退 `2 / INPUT / pkg.store`。未归层源、目标退 `2 / INPUT`，分别定位 `pkg.outgoing → sibling`、`arch_schema → pkg.incoming`。 | 普通 `pkg/store.py` 若只写 `yield 42`，实测退 `0`。[arch_layers.py:294](F:/codist/src/codist/arch_layers.py:294) 只编译初始化器，不能宣称所有源码不可编译都阻塞。 |
| 不变项 | 49 条及 ARCH 已核实 | 真仓重扫：49 条 `(from,to)` 顺序逐条相等，均为 `supervisor/M3`，含位置的盘点逐行相等；两份 ARCH 逐字节相同。真仓 CLI 退 `0`、无 finding；实现 399 行；ratchet 无 Git 差异；`git diff HEAD -- tests` 为空。 | allowlist 和新增测试均未跟踪。allowlist 大小、修改时间与 r4 记录一致；没有历史哈希，不能用 Git 证明其历史字节未变。 |

`INPUT`、`IMPORT` 分别指 `E_ARCH_LAYER_IMPORT_INPUT`、`E_ARCH_LAYER_IMPORT`。夹具使用内存文件系统，执行生产 `codist.arch` 的 `__main__`、参数解析和判据；运行时绑定另用 CPython 3.12.9 冷导入核对。真仓检查使用独立 CLI 进程。未改文件，未跑全量套件。

**历史销项**
- **r1 P1×2：原例关闭。** 嵌套目标保留完整模块名；不同目录的同名源不合并；已识别边的未归层端点不再静默放行。
- **r2 P1×1：原例关闭。** `store=42` 与同名子模块并存不再错放。**r3 P1×1：原例关闭。** `for` 等绑定不再漏报。
- **r3 P2×2：原例关闭。** 纯注解、顺序赋值再删除，合法同层子模块均退 `0`；四个新码已进入文档，独立运行码表测试 12 项全过。其他误拒不能据此销项。
- **r4 P1×3：原例关闭；P2：部分关闭。** [测试模块说明:1](F:/codist/tests/test_arch_layer_imports.py:1) 已写编译、opaque 规则和人工评审，但未写全隐式调用、子模块反写，也未点名 R3/R15。裸 `@decorator` 会执行调用，却不一定存在 `ast.Call`；现有说明容易让人误以为所有装饰器都已覆盖。

**边界清单**
- **边界 1：** 运算符、描述符或裸装饰器刻意改包属性 → 调用不一定表现为 `ast.Call`，效果取决于被调用对象 → R3 人工检查写入归属，R15 用冷导入验证。
- **边界 2：** C 扩展或导入钩子改包属性 → 写入不在被扫描的 Python 初始化器里 → R3 审查扩展或钩子，R15 验证实际导出。
- **边界 3：** 别的包改写 `sys.modules` → 运行时模块对象可被替换，磁盘路径不足以决定对象身份 → R3 审查替换点，R15 验证模块身份。
- **边界 4：** `exec`/`eval` 动态生成绑定 → 可见调用会触发 opaque，但静态门不能证明生成了哪些名字 → R3 审查生成逻辑，R15 验证导出。
- **边界 5：** 子模块导入时反写父包 → 写入发生在另一模块，结果依赖加载顺序 → R3 审查反写，R15 覆盖冷启动顺序。此项不包括第一条 P1 的只读反例。

**最小修复面**
1. 不把初始化结束时的 `del` 当成整个执行期间都未绑定。先保留“赋值与删除之间发生内部导入”的不确定性；用有、无同名子模块两格锁住 `pkg.reader → pkg`，同时保留无中间导入时合法 `del` 退 `0` 的对照。
2. 用受支持解释器的空包验证模块属性判据，至少锁住 `__annotations__`、`__class__`、`__name__` 各自有无同名子模块的结果；不要靠再补两个字符串宣告整类关闭。
3. 区分确定的绝对子模块重导出与真正歧义；在测试说明中写清保守误拒及 R3/R15 的职责。**不需要改 rev20、ratchet 或扩充 49 条基线。**