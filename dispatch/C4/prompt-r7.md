# C4-r7：修复评 r4 的两条 P1（仍在时钟门，别扩大范围）

`dispatch/C4/review-r4.md`：r3 的两条已关，但同一处代码又露出两条：

1. **未消费的允许清单条目不报错**：一次调用 + 两条登记 → 退 0；零调用 + 两条登记 → 退 0。
   结果是「提前登记」可以给未来新增调用留后门。实测：`single-two` 与 `no-hit-duplicates` 都是 0。
2. **函数内局部导入污染模块级别名表**：`_calls` 把整棵 AST 的 import 合成一张别名表；在未调用的函数里写
   `from datetime import timedelta as date`，模块级 `date.today()` 就被漏报（实测 `scope-local` 退 0）。

## 授权与范围

只改：`src/codist/arch_clock.py`、`tests/test_arch_clock_closure.py`、`dispatch/C4/**` 的证据与收据。
不改 `arch/clock-allowlist.json` 的现有 11 条（它们都是一行一次）、不改 `ARCH-0001.md`、不改其它 `src/`。
不注册、不签字、不 rebuild、不跑全量套件、不起 codex。

## 修法

### 1）清单双向计数

- 对每个 `(path, line)`：实际命中数必须**等于**登记数。
  - 命中数 > 登记数 → 现有 `E_ARCH_CLOCK_READ <path>:<line>`（「同一行第 N 次调用，未登记」）。
  - 登记数 > 命中数 → `E_ARCH_CLOCK_READ /clock-allowlist/<index>`，message 写「同一 (path,line)
    登记了 N 条但只命中 M 次：多余登记会给未来调用留后门」。要指到**具体那条**未消费的登记下标。
- 现有 11 条必须仍然一次一行、全部放行（`arch check` 仍 0）。
- 测试补三格：单调用单登记 → 0；单调用双登记 → 拒（指到 /clock-allowlist/N）；
  零调用双登记 → 拒（同样指到未消费条目）。保留已有的「双调用双登记 → 0」。

### 2）别名解析按作用域

- 不再用一张全局别名表解释所有调用。按「调用所在的作用域」解析：
  - 模块级 import 只作用于模块级与**没有本地同名 import** 的函数；
  - 函数（或类体）里的 import 只覆盖该作用域内部，不能污染模块级或兄弟函数。
- 实现建议：递归遍历 `Module`/`FunctionDef`/`AsyncFunctionDef`/`ClassDef`，每层收集本层 import 形成
  作用域链；对每个 `ast.Call` 自内向外查别名。别用 `ast.walk` 一次性合并。
- 测试补一条真实入口回归：保留模块级未登记的 `date.today()` 不动，在一个**未调用**的函数里加
  `from datetime import timedelta as date`，`arch check` 仍退 2 且 path 指模块级那一行。
- 同时保留原有各例（含 `injected-today`、`missing-imported-file`、`expired-*`）全绿。

## 证据（覆盖旧文件）

- `run/05-clock-scan.out`：闭包 71、11 条命中全放行、rev21 全过期；新增 `single-two`、
  `no-hit-duplicates`、`scope-local`、`scope-control` 四行。
- `run/02-gate-probes.out`：全部重跑（49 旧负例 + 推进门 + 时钟各例）。
- `run/03-arch-check-after.out`：`arch check` 0、`--placeholder` 只 `E_PLACEHOLDER_MISSING`。
- `run/04-target-tests.out`：`tests/test_arch_*` 全量 + `test_milestone_arch_gate` +
  `test_drawing_arch_pin` + `test_flow_note_codes` + `test_code_registry`（与 r6 同集合 + 新模块），全部 OK。

## 收据

- `dispatch/C4/receipt.md`：时钟门那两行改成「双向计数」「按作用域解析别名」；
- `dispatch/C4/report-r7.md`：`STATUS: done|blocked`、退出码、`arch_hash`、字节/sha256、闭包数、
  允许清单条数、四格计数的实测结果。

## 硬规矩

- 不许为变绿删断言；不许把「未消费登记」降级成 warning（它必须是 block，否则后门仍在）。
