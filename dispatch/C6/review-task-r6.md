# C6 第六轮评审（验收轮）：顺序敏感绑定 / dunder 包边 / 裸装饰器

你是独立评审者。只读，**不许改文件、不许跑全量测试套件**；可以读代码、在临时目录构造夹具跑**真实 CLI**，
也可以用 CPython 冷导入核对运行时绑定。

## 对象

- 实现：`src/codist/arch_layers.py`（`_possible_package_bindings` / `_import_targets` / `scan_imports` / `check_imports`）。
- 测试：`tests/test_arch_layer_imports.py`；基线：`arch/layers-allowlist.json`（49 条）。
- 本轮来源：`dispatch/C6/prompt-r6.md`、`dispatch/C6/report-r6.md`、`dispatch/C6/run/03-negatives.out` 的 `r6/` 段（第 48 行起）。
- 历史：r1 P1×2、r2 P1×1、r3 P1×1+P2×2、r4 P1×3+P2×1、r5 P1×2+边界×5。**逐条判定是否关闭。**

## 验收口径（与 r5 相同，本轮是验收轮）

**P1 只计「正常代码里会出现的写法」被放行或判错目标。** 刻意构造的命名空间副作用（运算符/描述符重载、
C 扩展或导入钩子、别的包改 `sys.modules`、`exec`/`eval`、子模块反写父包）是**已归档边界**，
按边界列出即可，不计 P1，也不要求修。

**保守误拒（fail-closed 方向）不计 P1**：例如初始化器里任何 `Call` 即 opaque、`except ... as`、
`import codist.pkg.store as store` 这类写法被判 INPUT。它们是本门明确选择的取舍。请在报告里列一条，
但不要据此提出扩展要求——本仓要的是简洁可维护的门，不是完整模拟 CPython 导入系统。

## 必须回答

1. r5 的两条 P1 是否关闭：`store=42` / `from . import reader` / `del store` 让 `reader` 读到 `42` 的那格；
   `__annotations__` / `__class__` 那格。给真实退出码与 `path`。
2. 正常写法里还有没有漏（按上面口径）：至少试 `if`/`try`/`for`/`while` 内赋值、`with as`、`match`、
   星号解包、`except as`、`global` 赋值、`from .x import y` 重导出、`__all__`、条件导入、子包
   （`pkg/sub/__init__.py`）与同名文件并存、同一行内"先导入后绑定"的顺序。
3. 显式子模块导入（`import codist.pkg.sub` / `as` / `from codist.pkg.sub import y`）是否仍按子模块判。
4. 失败关闭：读不到/语法错/不可编译/文件与目录同名/未归层端点，是否都阻塞。
5. 不变项：49 条逐条相等（含顺序）；`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 逐字节相同；
   `arch/ratchet.json`、`arch/layers-allowlist.json` 未被改；`arch_layers.py` ≤400 行；`git diff HEAD -- tests` 为空。
6. 边界的写法是否已写进测试模块 docstring，且没有把 docstring 写成第二份设计文档。

## 结论格式

首行：`**P0：n；P1：n；保守误拒：n；边界：n。{能/不能}作为 AC-104.4 的机器门提交。**`
然后逐项复核表（项 / 结论 / 实测证据 / 残留），再列"保守误拒与边界"（每条一句话），最后"最小修复面"（无 P1 就写"无"）。
P1 必须附可复现最小反例（文件内容 + 期望 vs 实得退出码）。
