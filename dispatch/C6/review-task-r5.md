# C6 第五轮评审：初始化器"可编译 + 无动态写入"判据

你是独立评审者。只读，**不许改文件、不许跑全量测试套件**；可以读代码、在临时目录构造夹具跑**真实 CLI**（`python -m codist.arch check <临时 arch md> --root <临时根> --json`），也可以用 CPython 冷导入核对运行时绑定。

## 对象

- 实现：`src/codist/arch_layers.py`（`_possible_package_bindings` / `_binds_child` / `_import_targets` / `scan_imports` / `check_imports`）。
- 测试：`tests/test_arch_layer_imports.py`；基线：`arch/layers-allowlist.json`（49 条）。
- 本轮来源：`dispatch/C6/prompt-r5.md`、`dispatch/C6/report-r5.md`、`dispatch/C6/run/03-negatives.out` 的 `r5/` 段。
- 历史：`review-r1.md`（P1×2）、`review-r2.md`（P1×1）、`review-r3.md`（P1×1,P2×2）、`review-r4.md`（P1×3,P2×1）。逐条判定是否关闭。

## 本轮判据

`absent(name)` 只在下列全部成立时使用：初始化器 `compile()` 通过；`name` 不是解释器预置模块属性；
`name` 没有任何绑定形式；初始化器里没有 opaque 构造（任何 `Call` 含装饰器、属性/下标 Store·Del、`global`/`nonlocal`、
星号导入、模块级 `__getattr__`）。例外：`from . import name` 这类"把子模块绑成属性"的 import 视为子模块边。

## 验收口径（重要，按这个判 P1）

本轮要判的是：**这个门能不能挡住"正常写法"引入的未登记越层依赖**。

- 一个反例算 **P1**，当且仅当它是**正常代码里会出现的写法**（例如普通赋值、导入、循环、条件、重导出、
  常规包初始化器写法），却被门禁放行或判错目标。
- 一个反例算 **边界（不计 P1，但必须列出）**，当它需要**刻意**构造命名空间副作用或依赖运行时黑魔法：
  例如在初始化器里用运算符重载/属性访问副作用（`x = obj + 1` 触发 `__add__` 写包属性）、
  C 扩展或导入钩子从外部改包属性、别的包改写 `sys.modules`、`exec`/`eval` 动态生成代码、
  子模块在被导入时反写父包属性。这些属于"静态门不覆盖"，须由 R3/R15 的人工评审兜住。

请对每个反例明确标注 **P1** 还是 **边界**，并说明理由。

## 必须回答

1. r4 的三条 P1 是否关闭（`setattr` 别名写属性、`__name__` 等预置属性、`yield 42` 不可编译）。给真实退出码与 `path`。
2. 正常写法里还有没有漏（按上面口径判 P1）：至少试 `if`/`try`/`for`/`while` 内赋值、`with as`、`match`、
   星号 unpack、`except as`、`global` 赋值、`from .x import y` 重导出、`__all__`、条件导入、
   子包（`pkg/sub/__init__.py`）与同名文件并存。
3. 正常写法里还有没有**误拒**（合法同层子模块被阻塞）？给最小反例。
4. 显式子模块导入（`import codist.pkg.sub` 等）是否仍按子模块判。
5. 失败关闭：读不到/语法错/不可编译/文件与目录同名/未归层端点，是否都阻塞。
6. 不变项：49 条逐条相等；`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 逐字节相同；`arch/ratchet.json`、
   `arch/layers-allowlist.json` 未被改；`arch_layers.py` ≤400 行；`git diff HEAD -- tests` 为空。
7. 边界是否已写清：测试模块 docstring 的说明是否准确、完整，是否点明"谁兜住这些情况"。

## 结论格式

首行：`**P0：n；P1：n；边界：n。{能/不能}作为 AC-104.4 的机器门提交。**`（P1 只计"正常写法"漏/误判）
然后逐项复核表（项 / 结论 / 实测证据 / 残留），再列"边界清单"（每条：写法 → 为什么静态不可判 → 谁兜住），最后"最小修复面"。
