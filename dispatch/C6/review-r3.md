**P0：0；P1：1；P2：2。不能作为 AC-104.4 的机器门提交。**

r1 的两个原始反例和 r2 的 `store = 42` 反例都已关闭。**剩余 P1 是同一条越层依赖仍能退 0**：把包里的 `store = 42` 换成 `for store in [42]: pass`，CPython 冷导入仍得到整数 `42`，仍未加载子模块，门禁却从退 `2` 变成退 `0`、无 finding。两个 P2 分别是合法子模块导入被误拒，以及四个新码未同步到文档。

| 项 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| 1. r2 包属性遮蔽 | **原反例关闭** | 独立跑了下列五格；赋值换成 `def store`、`class store` 后，同名子模块存在时也都退 `2`。与 `dispatch/C6/run/03-negatives.out:12` 起的四格一致。 | 只证明了扫描器认识的绑定形式。 |
| 2. 模块级绑定 | **P1 漏报；P2 误拒** | `for` 目标、`with ... as`、`match` 捕获、`:=`、被调用函数里的 `global` 赋值、`globals()["store"]=42`、外部星号导入均实测退 `0`。反方向上，只有 `store: int` 或 `store=42; del store` 时，CPython 加载合法同层子模块，门禁却退 `2`。见 `src/codist/arch_layers.py:189`、`src/codist/arch_layers.py:239`。 | “没收集到名字”不等于“包上没有属性”；“出现过名字”也不等于“导入时仍有属性”。 |
| 3. 失败处理 | **读错、解析错均阻塞** | 注入 `PermissionError` 和语法错误，有引用、无引用四格都退 `2`。同名赋值两次，无子模块报包越层，有子模块报歧义，两格也都退 `2`。见 `src/codist/arch_layers.py:292`、`src/codist/arch_layers.py:307`、`src/codist/arch_layers.py:373`。 | 未发现这两类异常被吞后退 `0`；P1 发生在**解析成功**之后。 |
| 4. r1 精确路径 | **两条原 P1 均关闭** | 纯子模块报 `arch_schema → pkg.store`；重导出报 `pkg → ledger_store`，定位 `src/codist/pkg/__init__.py:1`。把两个 `same.py` 都置于违规层，同时报 `a.same → sibling` 和 `b.same → sibling`；只改一方为合法层，仅余另一方。未归层的源、目标也各报 INPUT。见 `src/codist/arch_layers.py:269`、`src/codist/arch_layers.py:305`、`src/codist/arch_layers.py:382`。 | 未见 basename 合并或未归层端点静默放行。 |
| 5. 基线与测试 | **未放宽** | 真仓重扫 49 条，按序比较 `(from,to,owner,due)` 全等，均为 `supervisor/M3`；含源码位置的盘点也逐行相等。当前 ARCH 与 rev20 逐字节相同。`git diff HEAD -- tests` 为空，唯一未跟踪测试为 `tests/test_arch_layer_imports.py`。见 `arch/layers-allowlist.json:1`、`dispatch/C6/verify-r2.py:19`。 | 真仓独立进程退 `0`：阻塞 `0`、stale `0`、其他告警 `6`。真仓绿灯不覆盖新反例。 |
| 6. 新码登记 | **P2：代码已登记，文档未同步** | 四码均在 `OTHER_CODES` 和 `KNOWN_REJECT_CODES`。单独运行文档投影测试退 `1`，差集恰好就是这四码。见 `src/codist/drawing_codes.py:685`、`src/codist/drawing_codes.py:707`、`src/codist/code_registry.py:48`、`tests/test_drawing_codes_have_fix.py:80`。 | `docs/DRAWING-CODES.md:3` 声明它是常量投影，当前不成立。 |
| 7. 同族导入 | **所列直接导入均按预期阻塞** | `from codist.pkg.sub import x`：子模块报 `pkg.sub.x`，`sub.py` 内符号报 `pkg.sub`，包属性与子模块并存报 INPUT `pkg.sub.x`；若磁盘上是 `sub.py` 与 `sub/` 并存，则报 INPUT `pkg.sub`。`from ...pkg import *` 定位导入行；`import codist.pkg.sub` 命中 `pkg.sub`；`TYPE_CHECKING` 命中第 3 行；`try/except` 同时报第 2、4 行；相对层级越界报 INPUT。全部退 `2`。见 `src/codist/arch_layers.py:217`、`src/codist/arch_layers.py:273`、`src/codist/arch_layers.py:300`。 | 包内的**外部**星号导入不同：它能向包引入属性，却被绑定索引忽略，属于上述 P1。 |

**r2 五格明细**

夹具使用内存文件系统，执行 `codist.arch` 的实际 `__main__`、参数解析和 `check_block`，未替换扫描器或判据；另用 CPython 3.12 冷导入核对绑定对象。真仓检查使用独立 `python -m codist.arch check` 进程。未改文件，未跑全量套件。生产接线见 `src/codist/arch_register.py:231`。

| 场景 | 退出码、`path` | 导入门的 `message` | CPython 实际绑定 |
|---|---|---|---|
| a. 只有包属性 | `2`，`arch_schema → pkg` | `src/codist/arch_schema.py:1：目标层 io 不在允许层 [] 中；未列入越层允许清单` | 整数 `42` |
| b. 包属性＋同名子模块 | `2`，`pkg.store` | `包属性与子模块同名，无法静态判定` | 整数 `42`，子模块未加载；`def`、`class` 变体分别得到函数、类 |
| c. 只有子模块 | `2`，`arch_schema → pkg.store` | `src/codist/arch_schema.py:1：目标层 io 不在允许层 [] 中；未列入越层允许清单` | `pkg.store` 模块 |
| d. `__getattr__` 返回 42 | `2`，`pkg.store` | `包用 __getattr__ 动态导出` | 整数 `42`，子模块未加载 |
| e. 初始化器语法错 | `2`，`pkg.store` | `无法解析包初始化文件：SyntaxError` | 初始化抛 `SyntaxError`，没有绑定；另报 `E_ARCH_CLOCK_READ`，定位初始化器第 1 行 |

**P1 最小反例**

沿用 `tests/test_arch_layer_imports.py:47` 的夹具：`arch_schema` 和 `pkg.store` 属于 `domain`，`pkg` 属于 `io`，`domain.depends_on=[]`，无例外。只需以下三个文件：

```text
src/codist/arch_schema.py   | from .pkg import store
src/codist/pkg/__init__.py  | for store in [42]: pass
src/codist/pkg/store.py     | pass
```

**期望 `2`，实得 `0`，`findings=[]`。** CPython 得到的是包属性 `42`。删掉 `pkg/store.py` 后仍实得 `0`，此时连可供误选的子模块都不存在。原因在 `src/codist/arch_layers.py:205`：遍历会进入 `for`、`with`、`match` 的语句体，却不收集循环目标、上下文目标和模式捕获。普通赋值、带值注解赋值、解包、`def`/`class`、显式 `import`/`from ... import` 别名会被收集；`if`/`try` 体内的普通赋值也会被收集。`global` 声明和 `del` 不更新绑定状态；`__all__` 只绑定它自身，不会为显式导入创建列表中点名的属性。

**最小修复面**

在 `src/codist/arch_layers.py:189` 区分“已绑定、确认未绑定、无法确定”：收集模块作用域的绑定目标；纯注解不作赋值，明确的 `del` 撤销绑定；外部星号导入或无法分析的命名空间写入不能默认为“没有属性”。无法确定时在 `src/codist/arch_layers.py:238` 报 INPUT，不猜子模块，也不丢边。用上述三文件锁住漏报，再用纯注解和 `del` 锁住误拒。最后同步四行码表，复跑文档投影测试。**无需修改 rev20 或扩充 49 条基线。**