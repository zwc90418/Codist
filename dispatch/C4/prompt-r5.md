# C4-r5：复评 r2 的 4 条未关 + 1 条新 P1 + 1 条新 P2

`dispatch/C4/review-r2.md` 判 **P0=0 / P1=5 / P2=1，仍不能签字注册**。r1 的 P1-2/3/5/8 已关，
本轮修剩下这 6 条。**不许用散文解释代替判据**。

## 授权（比 r4 多两个文件）

可写：`src/codist/arch_*.py`、`src/codist/milestones.py`、`src/codist/drawing_arch_pin.py`、
`src/codist/drawing_codes.py`、`src/codist/code_registry.py`、`arch/ARCH-0001.md`、
`arch/ratchet.json`、`arch/clock-allowlist.json`、`tests/` 里相关夹具与测试、`dispatch/C4/**`。
不可写：`ledger/`、`prd/`、`reviews/`、`drawings/`、`docs/PROGRESS.md`、`confirmation` 字段。
不注册、不签字、不 rebuild、不跑全量套件、不起 codex。

## 逐条修法

### 1）P1-1 minimal 的**推进门**（r2 说只做了字段门）

`@4` 的 `mode` / `minimal_waiver` 字段门已在 `arch_contract._check_mode`。本轮把它接到
**两个真实推进入口**，用同一份判定，不许复制第二套规则：

- `src/codist/milestones.py` 的 `arch_gate`（里程碑确认）：载入被钉 ARCH 机器块后，
  跑 `arch_contract._check_mode(block)`；有 blocking finding → 拒（`E_ARCH_MINIMAL_LIMIT` /
  `E_ARCH_MINIMAL_WAIVER`，path 指 `/arch`）。
- `src/codist/drawing_arch_pin.py` 的 `check_arch_pin`（图纸注册/升版）：同样跑一次。

**要证的三种情况**（各一条测试，走真实入口）：
1. 项目 ARCH 是 `mode=minimal` 且 4 组件 → 里程碑 `confirm` 与图纸 `check` 都拒；
2. `mode=minimal` 缺 `minimal_waiver.reason` → 两处都拒；
3. `mode=standard`（含 rev20 真实块）→ 两处都不受影响。
另外：`@4` 块缺 `mode` 时 schema 已报 `E_ARCH_MODE`（见第 4 条），推进门要把这条透出来。

### 2）P1-4 时钟闭包漏 `drawing_task`

`arch_clock.scan` 的 import 解析没处理 `from .drawing_task import check_task_contracts`
（相对模块名）。修法：

1. 解析 `ImportFrom` 时用 `node.module` + `node.level` 还原成 `codist.<mod>`，再把
   `from .X import y` 的 `X` 也纳入闭包（不只 `import`）。
2. 修好后 `drawing_task` 必进闭包；把它的两处 `date.today()`（`drawing_task.py:61`、`:379`）
   写进 `arch/clock-allowlist.json`，`reason` 写明「独立图纸任务检查的默认日期，迁入
   CheckContext 后撤销」，`owner=supervisor`、`due=20`。
3. 证据要能看出：闭包模块数（≥53）、`drawing_task` 在闭包内、清单外新增命中被拒、过期被拒、
   缺文件被拒。
4. ctx 整体迁移仍只记 G-3，不许写成已绿。

### 3）P1-7 三条具体层依赖要登记（不是「将来做扫描」）

r2 指出候选自己的规则被这三条边违反：

- `drawing_checks`（service）→ `code_registry`（cli）
- `review_channel`（io）→ `code_registry`（cli）
- `arch_clock`（io）→ `drawing`（cli）

处置：在 `ARCH-0001` 的 `gaps[]` 里逐条点名这三条边（`id` 用 `G-LAYER-EDGE-1/2/3`，
`from` 写实际边与 import 行号，`to` 写「按 §3 层规则收敛：把码表聚合下沉到非 CLI 的共享模块，
或让消费方改从 registry 读」；`owner=supervisor`、`retire_at=M3`）。
`code_registry` 保持 `cli`（它 import service/cli 两层的既有事实）。**别把 gap 写成泛泛的「将来扫描」**。

### 4）新 P1：三条 minimal 码不在权威码表

`is_known_reject_code('E_ARCH_MODE'|'E_ARCH_MINIMAL_LIMIT'|'E_ARCH_MINIMAL_WAIVER')` 目前是 `False`，
图纸拿它们当 wiring 负例会反被 `E_WIRING_NEGATIVE_CODE_UNKNOWN` 拒。

处置：把 `@4` 本轮新增的**全部** arch 码与 warning 码加进 `src/codist/drawing_codes.py` 的
`OTHER_CODES`（含 `E_ARCH_MODE`、`E_ARCH_MINIMAL_LIMIT`、`E_ARCH_MINIMAL_WAIVER`、
`E_ARCH_MODULE_UNREADABLE`、`E_ARCH_RATCHET_NEW`、`E_ARCH_RATCHET_GROWTH`、`E_ARCH_RATCHET_OVERDUE`、
`E_ARCH_CLOCK_READ`、`E_ARCH_EVIDENCE_KIND`、`E_ARCH_PLAN_ONLY_CLAIM`、`E_ARCH_TARGET_MISSING`、
`E_ARCH_GAP_MISSING`、`E_ARCH_GAP_INCOMPLETE`、`E_ARCH_MIGRATION_STEP`、`E_ARCH_MIGRATION_ORDER`、
`E_ARCH_BOUNDARY_MISSING`、`E_ARCH_MODULE_STATUS`、`E_ARCH_MODULE_GHOST`、`E_ARCH_MODULE_DUPLICATE`、
`E_ARCH_MODULE_MISSING_FILE`、`E_ARCH_MODULE_UNMAPPED`、`W_ARCH_BUDGET_UNCALIBRATED`、
`W_ARCH_RATCHET_APPROVED`——以你实际新增的为准，一个不漏）。
补一条测试：遍历 `arch_contract`/`arch_model`/`arch_clock`/`arch_ratchet`/`arch_register` 源码里的
`"E_ARCH_*"`/`"W_ARCH_*"` 字面量，断言都在 `KNOWN_REJECT_CODES` 里（与 `tests/test_flow_note_codes.py`
同款做法）。

### 5）新 P2：注册文本 CLI 丢 warnings

`src/codist/arch.py` 的 `register` 分支：成功与失败两条文本路径都要打印 `result["warnings"]`；
JSON 不变。补测试：带预算告警的块注册成功后，文本输出里有 `W_ARCH_BUDGET_UNCALIBRATED`。

### 6）P1-6 旧债：改基线口径，撤掉越权审批

r2 已确认 `ownership.py` 在 HEAD 就是 1207 行、本轮增量 0。你把 `lines` 写 898 是为了保留
rev19 正文的历史上限，但这让「本轮获批增长」与「历史债」混在一起。

改成：

- `arch/ratchet.json` 里 **所有** 条目的 `lines` = 本轮改动前 `HEAD` 的实测行数
  （`ownership.py` 就是 1207，不是 898）；
- `approval` 只给**本轮真正增长**的文件（`arch_register.py`→实际行数、`arch_schema.py`、
  `drawing_codes.py`，逐个核；没增长的不要写 approval）；
- `ownership.py` 的历史债（rev19 记 898、已逾期 M2）改为一条 gap：
  `id=G-DEBT-OWNERSHIP-SIZE`，`from` 写「HEAD 已 1207 行，超 400 上限的存量债（rev19 记为 898，M2 已逾期）」，
  `to` 写「M8 前降到 400；在那之前只许降不许增（机器基线 1207）」，
  `owner=supervisor`、`retire_at=M8`；
- `due` 保持能表达逾期：`ownership.py` 的 `due` 写 20（下一个 ARCH revision 起报 `E_ARCH_RATCHET_OVERDUE`，
  这是棘轮本意，不是本轮阻塞）。

修完后 `arch check` 的 `W_ARCH_RATCHET_APPROVED` 条数应从 4 降到 3（或按实际增长数）。

## 证据（全部重跑，覆盖旧文件）

- `run/02-gate-probes.out`：新增——minimal 三例（4 组件 / 缺 reason / standard 不受影响）在
  **里程碑 confirm 与图纸 check 两个入口**的实测；`E_ARCH_MODE` 缺失例。
- `run/05-clock-scan.out`：闭包模块数、`drawing_task` 在闭包内、清单外/过期/缺文件各一例。
- `run/10-ratchet-baseline.out`：逐文件 `HEAD / 基线 lines / 实测 / approval`；
  `ownership.py` 一行必须显示 1207/1207/无 approval。
- `run/07-pair-through-entry.out`：既有 49 个负例 + 新增 minimal/推进门负例的双入口结果。
- `run/11-code-registry.out`：新码全部 `is_known_reject_code=True` 的清单。
- `run/03-arch-check-after.out`：`arch check` 0 + `--placeholder` 只 `E_PLACEHOLDER_MISSING`。
- `run/04-target-tests.out`：r4 的 19 个模块 + `tests.test_milestone_arch_gate` +
  `tests.test_drawing_arch_pin` + `tests.test_flow_note_codes` + 你新增的模块，全部 OK。

## 收据

- `dispatch/C4/receipt.md`：6 条逐条「判据 → 代码位置 → 证据」；旧数字改对。
- `dispatch/C4/report-r5.md`：`STATUS: done|blocked`、退出码、新 `arch_hash`、字节数/sha256、
  组件/模块计数、剩余「记一笔」的分句清单。

## 硬规矩

- 不许删既有断言；只许因契约升级修夹具。
- 某条做不到就写 `blocked.md` 指到具体行号。
