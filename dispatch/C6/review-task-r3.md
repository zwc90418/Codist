# C6 第三轮评审：源码越层导入门（AC-104.4）

你是独立评审者。只读，**不许改任何文件、不许跑全量测试套件**（会挂死）；可以读代码、可以在临时目录里构造夹具跑**真实 CLI**（`python -m codist.arch check <临时 arch md> --root <临时根> --json`）。

## 对象

- 被测实现：`src/codist/arch_layers.py`（`scan_imports` / `check_imports`）、接线点 `src/codist/arch_register.py`（`check_block`）、错误码登记 `src/codist/drawing_codes.py` 与 `docs/DRAWING-CODES.md`、基线 `arch/layers-allowlist.json`（49 条）、测试 `tests/test_arch_layer_imports.py`。
- 本轮改动来源：`dispatch/C6/prompt-r3.md`、`dispatch/C6/report-r3.md`、`dispatch/C6/run/03-negatives.out:12-15`。
- 前两轮结论：`dispatch/C6/review-r1.md`（P1×2）、`dispatch/C6/review-r2.md`（P1×1）。**本轮必须逐条判定它们是否真的关闭。**

## 必须逐条回答（每条写出你核了什么、怎么核的、引用 文件:行号）

1. **r2 的那条 P1 是否关闭**：`pkg/__init__.py` 里 `store = 42`（或 `def store` / `class store`），同时存在 `pkg/store.py`，调用方 `from .pkg import store`。分别构造（a）只有包属性无子模块、（b）包属性+同名子模块、（c）只有子模块、（d）`pkg/__init__.py` 有 `__getattr__`、（e）`pkg/__init__.py` 语法错误。每种给出真实 CLI 的退出码与 `path`/`message`，并说明"Python 实际绑定的是什么"。
2. **绑定集合本身是否可绕过**：`pkg/__init__.py` 的模块级绑定抽取覆盖了哪些语法（赋值/注解赋值/`def`/`class`/`import`/`from ... import`/`global`/`del`/`if`/`try`/`for`/`with`/`match`/星号导入/`__all__`）？给出你认为**没覆盖但能让门禁判错**的写法，并实测；实测不了就写明不能静态判的依据。
3. **失败是否 fail-closed**：初始化文件读不到、解析失败、多次同名绑定、子模块与包属性并存时，是阻塞还是静默放行？有没有"解析异常被 except 吞掉退 0"的路径？
4. **精确路径断言没退化**：纯子模块导入仍报 `arch_schema → pkg.store`；`from .. import ledger_store` 仍定位到 `pkg/__init__.py`；两个 `same.py` 不合并。
5. **基线没有放宽**：重新扫描真仓，49 条越层边与 `arch/layers-allowlist.json` 是否逐条相等（含 from/to/owner/due 顺序）；`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 是否逐字节相同；`git diff HEAD -- tests` 是否为空（只许新增未跟踪的 `tests/test_arch_layer_imports.py`）。
6. **新码登记**：`E_ARCH_LAYER_IMPORT` / `_OVERDUE` / `_INPUT` / `W_ARCH_LAYER_IMPORT_STALE` 是否在 `OTHER_CODES` 与 `KNOWN_REJECT_CODES` 里，`docs/DRAWING-CODES.md` 是否同步。
7. **新洞扫描（同族）**：`from pkg.sub import x`（x 是子模块 / x 是 `sub.py` 里的符号 / 两者都有）、`from ...pkg import *`、`import pkg.sub`、条件导入（`if TYPE_CHECKING` / `try/except`）、相对层级越界。逐项给实测结论。

## 结论格式

首行结论：`**P0：n；P1：n；P2：n。{能/不能}作为 AC-104.4 的机器门提交。**`
然后一张逐项复核表（项 / 结论 / 实测证据 / 残留），最后给"最小修复面"（若无 P1 则写"无"）。
P1 必须附可复现的最小反例（文件内容 + 期望 vs 实得退出码）。空结论视为未评审，按 P1 记。
