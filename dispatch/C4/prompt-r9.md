# C4-r9：时钟门最后一条 P1 —— 别名解析要「按调用点可达的绑定」

`dispatch/C4/review-r5.md` 只判 **1 条 P1**（其余全关）：

> 同一作用域里，**后面的导入会遮住前面已经发生的调用**。最小反例（闭包内模块的三行静态源码）：
> ```python
> from datetime import date
> date.today()
> from datetime import timedelta as date
> ```
> 第 2 行执行时 `date` 仍是 `datetime.date`，无登记时应退 2 并指向第 2 行；实测退 0、findings=[]。
> 根因：`_calls` 先收集整个作用域的导入、再用同一张最终别名表解释每个调用。

r5 的合同边界（动态导入不进闭包）**已被评审接受**，本轮不要扩到动态导入。

## 授权与范围

只改：`src/codist/arch_clock.py`、`tests/test_arch_clock_closure.py`、`dispatch/C4/**` 证据与收据。
不改允许清单 11 条、不改 `ARCH-0001.md`、不改其它 `src/`。不注册/签字/rebuild/全量套件/codex。

## 修法

### 1）顺序化别名环境

把 `_calls` 改成**按源码顺序**推进：维护一个当前作用域的 `env`（名字 → 解析后的目标），
逐条语句处理：

- `Import` / `ImportFrom` → 更新 `env`（只影响**之后**的调用）；
- `Call` → 用处理到该位置的 `env` 解析；
- 嵌套作用域（`FunctionDef`/`AsyncFunctionDef`/`ClassDef`）→ 以**当前位置 `env` 的副本**为 enclosing 递归；
- `if`/`for`/`while`/`try` 等复合语句 → 按源码顺序把它们各自的 body 也并入同一条顺序流
  （这是「流不敏感的最坏情形」：分支里的导入按执行顺序视为可能生效，宁可多拒不可漏）。

### 2）绑定歧义 fail-closed

同一作用域内，同一个名字被**绑定到不同目标**（例如两个分支各 `import ... as date`）时，
静态无法判定调用点实际绑定的是哪个 → 该名字的每次调用都报
`E_ARCH_CLOCK_READ`，message 写「同一作用域内 name 被绑定到多个目标，无法静态判定」。
（这是 fail-closed，不是放宽。）

### 3）回归（都要走真实 `arch check` 入口）

- r5 的最小反例：先 `from datetime import date`、调用、再 `from datetime import timedelta as date`
  → 退 2 且指向**调用那一行**（不是第三行）。
- 函数内同样的「先调用后重绑」→ 退 2 指向调用行。
- 类体里未执行分支内的导入不得遮住方法/类体里的真实调用 → 退 2。
- 绑定歧义：两个分支把 `date` 绑到不同目标，之后调用 `date.today()` → 退 2（message 含「绑定」）。
- 保留已有全部用例（双向计数 1/1、2/2、1/2、0/2、2/1；作用域不外溢；闭包含 `__init__.py`；
  过期/缺文件/清单外新行）。

### 4）真实仓库必须仍然绿

`arch check arch/ARCH-0001.md` 必须仍是 **0 阻塞**（20 条告警不变）；闭包仍 71 个模块；
11 条登记仍逐位置对应 11 次命中（若顺序化后某条不再匹配，说明判据变严了，按实际改，
但**不许为了让它是 0 而删登记或改 `ARCH-0001.md`**，若真冲突写 `blocked.md`）。

## 证据（覆盖旧文件）

- `run/05-clock-scan.out`：新增四行（模块级先调用后重绑、函数级同样、类体分支、绑定歧义），
  保留原有各行。
- `run/02-gate-probes.out`、`run/03-arch-check-after.out`、`run/04-target-tests.out`：全部重跑。
- `run/04` 的模块集合与 r8 相同（32 个），必须 `OK`、exit 0。

## 收据

- `dispatch/C4/receipt.md`：时钟门那行改成「按调用点顺序解析 + 绑定歧义 fail-closed」；
- `dispatch/C4/report-r9.md`：`STATUS: done|blocked`、退出码、`arch_hash`/字节/sha256、闭包数与命中数、
  四类新负例的实测结果。
