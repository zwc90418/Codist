# DRW-0016 / T04 收据：AC 可解析门 fail-closed + 入口生产者

> 任务：`drawings/DRW-0016.md` T04（REQ-112 / REQ-113；AC-136 / AC-137）。
> 本文件只记**实际跑过**的命令、退出码与证据文件；逐条输出在 `run/*.out`，
> 哈希在 `run/gates.log`。
> 结论：C-01…C-04 全部 exit 0；两个新探针 7 条测试全绿；全量套件 `Ran 2777 / OK`。

## 1 逐条命令 → 退出码 → AC case

命令一律在仓库根、`PYTHONPATH=src` / `PYTHONIOENCODING=utf-8` 下执行。

| # | 命令 | 期望 | 实际 | AC case | 原始输出 |
|---|---|---|---|---|---|
| C-01 | `py -m unittest tests.test_audit_fixes.AcResolvability -v` | 0 | **0**（2 tests OK） | AC-136/c1 c2 | `run/01-ac-resolvability.out` |
| C-02 | `py -m unittest tests.test_audit_fixes.EntryProducer -v` | 0 | **0**（4 tests OK） | AC-137/c1 c2 c3 c4 | `run/02-entry-producer.out` |
| C-03 | `py -m unittest tests.drawing.check_file.no_src.probe -v` | 0 | **0**（3 tests OK） | AC-136/c1 c2 | `run/03-no-src-probe.out` |
| C-04 | `py -m unittest tests.drawing_selfproof.check_selfproof.ghost.probe -v` | 0 | **0**（final：`run/04b-ghost-probe.out` 4 tests OK；`run/04-ghost-probe.out` 是 r1 前的同一命令输出，也 exit 0） | AC-137/c2 c3 c4 | `run/04b-ghost-probe.out` |

`gates.log` 里 `04b` 行是本轮最终行；`04` 行保留为 r1 前历史（见同文件 `ANNOTATION`）。

## 2 两份夹具的拒绝码与点名位置

### 2.1 `tests/fixtures/audit/no-src/`（AC-136/c2 的输入）

夹具是自带 `DRW-0001.md` + `docs/plan.milestones.json` + `prd/PRD-9001.md` 的独立根，
**没有 `src/`**。探针把它复制到 tempfile，并只做两件事：

- 把 `schema` 升到 `codist/drawing@3`（`check_selfproof` 从 `@3` 起才判步骤命令）；
- 把入口 `invoke` 改成已声明模块 `codist.fixture_other`，步骤命令仍指向未声明的
  `codist.no_src_fixture_missing`（“声明不足以判定步骤命令”的形态）。

拒绝（真实 CLI `py -m codist.drawing check <临时图纸> --stage list --root <临时根> --json`）：

| 位置 | 码 |
|---|---|
| 首条 finding `/tasks/0/steps/0/run/cmd` | `E_STEP_CMD_UNRESOLVED` |
| 同一轮 `/acceptance/0/verify/cmd` | `E_AC_UNREACHABLE` |

两条同时成立才证明“缺 `src/` 不再短路”：根上没有源码树，步骤命令与 AC 命令两处都仍被判定
（旧行为是 `root/src` 不存在就整段跳过，见 `done_when.fail` 第一条）。
正例在同一份无 `src/` 的根上只补 `architecture.modules[].path_prefix =
src/codist/no_src_fixture_missing.py`（并补一条到该模块的 wiring、一条 `authority_of`），
CLI **exit 0**、stdout findings 为 `[]`；放行依据是声明，不是目录存在性。

### 2.2 `tests/fixtures/audit/ghost-entry/`（AC-137/c2 c3 的输入）

真实入口是 `drawing_selfproof#check_selfproof`（它末尾调用 `check_entry_producers`）。
两条负例的**首条** finding 都是 `E_ARTIFACT_UNPRODUCED`，点名到具体入口字段：

| 夹具 | 形态 | 拒绝码 | 点名位置 |
|---|---|---|---|
| `DRW-0001.md` | 有任务覆盖（T01 `authority_of: ["ghost_entry#run"]`）但 `modules` 没声明该模块 | `E_ARTIFACT_UNPRODUCED` | `/architecture/entrypoints/0/invoke`（EP-01） |
| `DRW-0002.md` | `modules` 声明了 `src/codist/ghost_entry.py`，但没有任何任务 `created` / `authority_of` 覆盖它 | `E_ARTIFACT_UNPRODUCED` | `/architecture/entrypoints/0/invoke`（EP-01） |

`is_new` 不豁免由两条证据组成：

1. `DRW-0002` 的 `src/codist/ghost_entry.py` 在磁盘上**不存在**（待新建形态），它仍被判
   `E_ARTIFACT_UNPRODUCED`；
2. `ownership#judge_file` 直接判 `is_new=True` 的新文件：非属主任务写别人模块 →
   `E_SCOPE_DRIFT`；同一文件由模块属主写 → 放行；无主新路径 + `repo` → `E_OWNER_UNKNOWN`。

正例：把 `DRW-0002` 的 T01 补上 `ghost_entry#run` 的 `authority_of` 后，
`check_selfproof` 不再报 `E_ARTIFACT_UNPRODUCED`（证明不是“一律拒绝”）。

CLI 两个负例都退 2 且目标码恰好一条；CLI 输出另有 `E_MODULE_UNREACHABLE` /
`E_DECISION_MISSING` / `E_ARCH_PIN_UNKNOWN` / `E_PRD_HASH_MISMATCH` 等噪声，来自夹具根没有
真实账本/注册表，与本轮判定无关，所以 CLI 层断言退出码与目标码条数/位置，首条码断言放在
真实函数入口 `check_selfproof` 上。

## 3 证据与门

- 任务级证据：`run/01`…`run/04b`；`run/gates.log` 每行带 `exit=` 与输出文件 sha256。
- 全量套件（合批门）：`../T04-T06/run/90-unittest-all.out` → `Ran 2777 tests` / `OK`。
  三个探针文件名是 `probe.py`，`unittest discover` 的默认 pattern 是 `test*.py`，所以全量计数
  仍是 2777；探针由上面四条显式命令执行（与既有 `tests/prd/check_file/negative/probe.py` 同一约定）。
- 合批门 `91`–`97` 全部 exit 0（见 `../T04-T06/run/gates.log`）。

## 4 没碰的目录 / 没 Git

- 只写：`tests/drawing/`、`tests/drawing_selfproof/`、`dispatch/DRW-0016/T04*/`。
- 没碰：`src/`、`prd/`、`arch/`、`drawings/`、真实 `ledger/`、`reviews/`、`skills/`；
  没有改任何既有测试文件。
- 没 Git：没有 add / commit / reset / checkout / clean。
