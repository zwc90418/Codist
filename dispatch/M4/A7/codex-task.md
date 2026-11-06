# A7（M4.5 链完整性）codex 只读评审任务

你是**只读评审**（`-s read-only`）。不要修改任何文件、不要写账本、不要提交 Git。
仓库根 `F:\codist`，分支 `main`，基线 `HEAD=d7902b2`（= `745e9a3` + A7 任务书提交），
账本 **175** 条，全量测试 **2140** 条。本轮目标：M5 开工前把四条“链完整性”收紧，
**0 账本事件**；只评 P0/P1/P2，到 `P0=0 / P1=0` 为止。

## 0. 本轮改了什么（先看 diff）

```powershell
cd F:\codist
git status --porcelain
git diff --stat
git diff -- src/codist/prd.py src/codist/ledger_core.py src/codist/drawing.py src/codist/drawing_registry.py
Get-Content src/codist/ledger_shapes.py
```

变更文件：

- 新增 `src/codist/ledger_shapes.py`：36 类事件 payload 形状表。
- `src/codist/ledger_core.py`：`validate_payload` 先过形状表，再跑原有六组深校验。
- `src/codist/prd.py`：`prd check --fail-on CODE`（可重复 / 逗号分隔）。
- `src/codist/drawing_registry.py`：`rebuild_entries` / `write_registry` / `registry_differences`。
- `src/codist/drawing.py`：`drawing registry rebuild [--check] [--json]`。
- 新增 4 个测试文件：`tests/test_prd_fail_on.py`、`tests/test_drawing_registry_rebuild.py`、
  `tests/test_event_payload_shapes.py`、`tests/test_ledger_lock_process.py`。
- 必要修订：`tests/test_ledger*.py`、`tests/test_watermark.py`、`tests/test_milestones*`、
  `tests/test_task_freeze.py`、`tests/test_arch_impact_gate.py`、`tests/test_plan_segments.py`、
  `tests/test_code_capability_trace.py`（新 CLI 能力的冻结基线 + 摘要）。
- `docs/DRAWING-CODES.md` 增 §9.5（重建入口的三个终态码，逐条 fix；不是 8.x 校验器闭集）。
- `docs/capability-baseline.json` 增 4 条新 CLI 能力（`--fail-on`、`registry`、`rebuild`、
  `--check`），`total` 320 → 324，测试里的 `FROZEN_BASELINE_DIGEST` 同步更新。
  **注意**：这是能力棘轮要求，不是“顺手改已注册产物”；`drawings/**`、`prd/**`、`arch/**`、
  `docs/plan.milestones.json` 一个字节都没动，账本仍是 175 条。

## 1. 四件交付物与验收

### 1.1 `prd check --fail-on <CODE>`

要求（任务书 §1）：

- 可重复 / 逗号分隔；命中指定码的 finding 视为 blocking，退出 **3**；
- 不传 `--fail-on` 时行为**逐字不变**（warning 不阻断，`--strict` 语义不变）；
- 未知码 / 空码 → 退出 **2**，stderr 首行 `E_*` 文案，不静默忽略；
- `--strict` 与 `--fail-on` 同时出现取更严（等价于所有 warning 升 error）。

实跑收据（只读）：

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'; $env:PYTHONIOENCODING='utf-8'
py -3 -m codist.prd check prd/PRD-0001.md;                                      # exit 0（11 条 warn）
py -3 -m codist.prd check prd/PRD-0001.md --fail-on E_AC_UNREACHABLE;           # exit 3（预期）
py -3 -m codist.prd check prd/PRD-0001.md --fail-on E_NOPE;                     # exit 2 + E_FAIL_ON_UNKNOWN
py -3 -m codist.prd check prd/PRD-0001.md --strict;                             # exit 2（既有语义）
py -3 -m unittest tests.test_prd_fail_on -v
```

### 1.2 `drawing registry rebuild`

要求（任务书 §2）：

- `rebuild_entries(root, events)` 只认已校验的 `drawing.validated`、按 seq；同 `(id, rev)`
  重复只取第一条且哈希一致；产物必须存在，`sha256(raw)==json_hash`，产物
  `drawing_hash`/`prd.hash` 与 payload 一致；否则 `E_REGISTRY_ARTIFACT`，不写。
- 默认写回 `drawings/REGISTRY.json`（复用 `registry_bytes` + 原子替换）；
  `--check` 只对比，有漂移退 3 并逐条打印。
- 现有条目有、事件没有 → `E_REGISTRY_ORPHAN`（不静默删）；事件有、条目值不同 →
  `E_REGISTRY_DRIFT`（不静默覆盖）。
- 幂等；真实仓库 `--check` 0，默认跑完 `git diff -- drawings/REGISTRY.json` 为空。
- 不改 `_commit` 写序，不改 `merged_registry` 语义。

实跑收据：

```powershell
py -3 -m codist.drawing registry rebuild --check;      # exit 0，95 条
py -3 -m codist.drawing registry rebuild;              # exit 0，"已一致"
git diff -- drawings/REGISTRY.json                     # 空
py -3 -m unittest tests.test_drawing_registry_rebuild -v
```

### 1.3 剩余事件 payload 形状（36 类全覆盖）

要求（任务书 §3）：

- `ledger_shapes.SHAPES` 对 `EVENT_TYPES` 36 类逐类声明 required/optional 键与类型；
- 未知键一律拒，不从真实事件猜默认值；
- `validate_payload` 先查表再跑原有深校验；表与 `EVENT_TYPES` 的 totality 由测试锁住；
- 175 条真实事件逐条通过，`ledger verify --full` 0；
- 每类有正例 + 缺键/多键/类型错反例；变异删一类 / 放宽成“只查对象”后反例必须失败；
- 既有测试里 `{}` 之类最小 payload 按真实契约补键（收紧，不是放宽）。

实跑收据：

```powershell
py -3 -m codist.ledger verify --full;                  # exit 0
py -3 -m unittest tests.test_event_payload_shapes -v
```

### 1.4 跨进程锁测试

要求（任务书 §4）：真起两个进程（`sys.executable -c`），子进程持
`Ledger(root).locked()` 打印 `locked` 后 sleep 2s；父进程等到 `locked` 后 append 必须
`LedgerBusy`（`E_LEDGER_BUSY`），账本可 verify；子进程退出后 append 成功；
`terminate()` 后 OS 释放锁，父进程 append 成功；10s 超时上限；不碰真实账本。

```powershell
py -3 -m unittest tests.test_ledger_lock_process -v
```

## 2. 重点判什么（逐条给结论）

1. **`--fail-on` 是否真只在指定码上收紧**：默认路径是否与改前逐字一致（含 `--strict`
   的 2 与“所有 warning 升 error”）；有没有顺手改默认退出码或 findings 输出；
   未知/空码是否真的退 2 且首行带 `E_*`；`--strict` + `--fail-on` 的“更严”解释是否成立。
2. **registry rebuild 是否可能静默覆盖/静默删孤儿**：`--check` 与默认写回的分支是否
   fail-closed；缺条目（可安全补）与孤儿（不可静默删）是否被分开处理；产物被改时是否
   拒绝写；幂等是否真做到字节相同；`_commit` 写序与 `merged_registry` 是否未动。
3. **payload 表是否 36 类全覆盖、历史 175 条是否逐条过、未知键有没有放宽**：
   `SHAPES` 的 required/optional 是否与真实 producer 代码一致（`prd.py` / `drawing.py` /
   `dispatch.py` / `closure.py` / `milestones.py` / `arch_register.py` /
   `_ledger_recover.py` / `ledger_store.py`）；`dispatch.ended` 的 nullable 键是否必要；
   有没有为了过 175 条而把某类写成“只查对象”；测试是否真逐条跑而不是抽样。
4. **跨进程锁测试是否真起两个进程、是否可能假绿**：是否只有 mock/超时；父进程是否
   真的在子进程持锁期间 append；`terminate()` 后是否重试到成功；有没有 10s 超时；
   是否用临时账本根。
5. **有没有借机改账本/已注册产物**：`git status` 是否只有允许文件；
   `git diff -- drawings/ prd/ arch/ docs/plan.milestones.json` 是否为空；账本仍是 175。

## 3. 已知取舍（请判断是否可接受，若不可接受按 P1/P0 提）

- `--fail-on` 命中的退出码用 **3**（任务书明确要求）；`--strict` 沿用既有 **2**。
  两者同时出现时按 strict 的“全量升 error”走 2。
- 账本码闭集 `ledger_codes.py` 没有 `E_PAYLOAD_SCHEMA`，本轮不允许改它；形状拒绝
  继续用既有 `E_SEGMENT_TAMPERED`（`LedgerError` 默认码），文案里带
  `E_PAYLOAD_SCHEMA` 便于定位。请判断这是否够“可区分”。
- `E_REGISTRY_ARTIFACT / ORPHAN / DRIFT` 只由重建入口发出，不进
  `drawing_codes.DRAWING_CODES` 的校验器闭集（那套码由 `drawing_finding` 发）；
  已在 `docs/DRAWING-CODES.md` §9.5 用非表格段落登记 fix。请判断文档投影测试与
  码表闭集是否仍自洽。
- `loop.started` / `loop.stopped` / `system.recovered` / `note.recorded` 的既有
  测试夹具原先写 `{}` 或最小键；本轮按真实 producer / 文档契约补键
  （`degraded`、`reason`、`head_seq/head_last_hash/chain_len`、`note_id/kind/affects_current/text`）。
- 旧口径 `dispatch.requested.payload.task_id` 现在**不能写进新账本**（形状表只收
  producer 的键）；只读解析层 `drawing._frozen_task_id` 仍兼容，`test_task_freeze`
  改成“只读解析 + append 必拒”。
- `docs/capability-baseline.json` 与 `tests/test_code_capability_trace.py` 的冻结摘要
  同步更新：新 CLI 能力必须进基线，否则 REQ-63 棘轮会拒绝。请确认这是唯一必要改动。

## 4. 输出格式

按严重度给 `P0 / P1 / P2`，每条包含：

- `file:line` 或 `命令 + 输出`；
- 问题（是“违反任务书哪条”或“会造成什么假绿/静默行为”）；
- 必改项（可执行的一句话）。

最后给一行结论：`ACCEPT`（P0=0 且 P1=0）或 `REVISE`（列出必须修的 P0/P1）。
不要复述 diff，不要给泛泛的建议；只判可机器复核的事实与上面五条重点。
