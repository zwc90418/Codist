# C6：源码越层增量门（AC-104.4 / `G-ARCH-LAYER-SCAN`）

A② 迁移 `DRW-0008` 时第二轮又卡住，原因很具体：**AC-104.4「allowlist 外新增违反拒」没有真门**。
现在 `check_block` 只拒「候选自己在 `violations[]` 里自报的新增」，**不比对真实源码导入**。
这条缺口在 ARCH rev20 的 `gaps` 里叫 `G-ARCH-LAYER-SCAN`（owner=supervisor，retire_at=M3）。
本轮把它做出来——做完 DRW-0008 才能诚实地认领 AC-104.4。

## 授权与范围

可写：`src/codist/arch_layers.py`（或新增 `src/codist/arch_imports.py`）、`src/codist/arch_register.py`
（接线一行）、`src/codist/drawing_codes.py`（新码文案）、`arch/layers-allowlist.json`（新建）、
`tests/test_arch_*.py`（新增/相关）、`arch/ARCH-0001.md`（**只**把 `G-ARCH-LAYER-SCAN` 从 gap 改成
「已接线，存量违反见 `arch/layers-allowlist.json`」，不动机器块的其它字段）、`dispatch/C6/**`。
**不改**：schema、其它 gaps、既有 12 条时钟允许清单、`ledger/`、`prd/`、`reviews/`、`drawings/`。

## 判据（按这个实现）

1. 对 `src/codist/**/*.py` 里每个模块（模块 id = 文件名去 `.py`）解析 AST 的导入：
   - `import codist.x` / `from codist.x import y` / `from .x import y` / `from ..x import y`
     → 边 `本模块 → x`；`from . import y` 且 `y.py` 存在 → 边 `本模块 → y`；
   - 解析不到的自定义导入 → 跳过（不是本门职责；模块完整性门已覆盖文件集）。
2. 用 ARCH 机器块的 `modules[]` 得到每个模块的 `layer`；`layers[]` 的 `depends_on` 是该层允许依赖的层集合。
   边 `A(layer L1) → B(layer L2)` 若 `L2 ∉ L1.depends_on`（且 `L1 != L2`）→ **越层**。
3. 基线 `arch/layers-allowlist.json`：`[{from, to, owner, due, reason}]`（`from`/`to` 用模块 id）。
   - 越层边在基线内、且 `due >= 当前 revision` → 放行（**不**产生 finding）；
   - 基线内但 `due < 当前 revision` → `E_ARCH_LAYER_IMPORT_OVERDUE`（block）；
   - 越层边不在基线内 → `E_ARCH_LAYER_IMPORT`（block），path 写 `模块A → 模块B`；
   - 基线里有、源码里已消失的条目 → `W_ARCH_LAYER_IMPORT_STALE`（warn，提示可以删）。
4. 接进 `check_block`（`@4` 分支），与 `arch_clock` 同层位置；新增码进 `drawing_codes.OTHER_CODES`。
5. 真仓必须先量一遍：把**当前所有**越层边列出来；它们全部进基线（`owner=supervisor`、`due=M3`、
   `reason` 写「ARCH rev20 存量，`G-ARCH-LAYER-SCAN` 收敛项」），基线之外一条都不许留。
   已知至少三条：`drawing_checks → code_registry`、`review_channel → code_registry`、
   `arch_clock → drawing`；**以你实测为准**，数量与清单写进报告。

## 证据（落盘 `dispatch/C6/run/`）

- `run/01-inventory.out`：逐条列出越层边、所在源码行、目标层、允许层集合（这就是基线的来源）。
- `run/02-arch-check.out`：`python -m codist.arch check arch/ARCH-0001.md`（0 阻塞；warn 里应有
  `W_ARCH_LAYER_IMPORT_STALE` 的条数说明或 0 条）。
- `run/03-negatives.out`：临时根里的成对负例，每行 `<case>: exit=<n> findings=<codes>`：
  ① 合法边放行 ② 新增未登记越层边被拒（`E_ARCH_LAYER_IMPORT`）③ 基线内但过期被拒
  （`E_ARCH_LAYER_IMPORT_OVERDUE`）④ 基线内且未过期放行 ⑤ 基线条目源码已消失 → 只 warn。
- `run/04-target-tests.out`：`python -m unittest tests.test_arch_layers tests.test_arch_layers_declared
  tests.test_arch_register tests.test_arch_v4_gates tests.test_arch_progression tests.test_arch_models_declared`
  + 你新增的测试模块，全部 OK。

## 收据

`dispatch/C6/receipt.md`：判据 → 代码位置 → 证据；基线清单（逐条 from→to、行号、reason）；
`report.md`：`STATUS: done|blocked`、退出码、越层边总数、基线条数、新码是否全部进 `KNOWN_REJECT_CODES`、
以及「ARCH rev20 的 `gaps` 里 `G-ARCH-LAYER-SCAN` 现在怎么写」的一句话。

## 硬规矩

- 不许放宽既有断言；不许把越层门做成「只看候选自报」。
- 不许改 ARCH 的其它字段、不许注册/签字/rebuild、不许跑全量套件、不许起 codex。
- 做不到就写 `blocked.md` 指到行号。
