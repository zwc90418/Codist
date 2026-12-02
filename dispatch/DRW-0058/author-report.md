# DRW-0058 rev1 起草回执（M10B 门禁一致性与跨派发前报）

## 结论

**可注册候选已就绪（未签名、未注册、未改 ARCH）。**

- 交付物仅两份：`dispatch/DRW-0058/DRW-0058.rev1.md`（图纸候选：`codist/drawing@7`、钉 `PRD-0001` rev52 / `ARCH-0001` rev67、3 个任务 `T01`→`T02`→`T03`、8 条逐字 PRD case `C-01`–`C-08`）与本回执 `dispatch/DRW-0058/author-report.md`。
- `py -X utf8 -m codist.drawing check dispatch/DRW-0058/DRW-0058.rev1.md --root . --stage list` 仅剩唯一一条预期阻塞 `E_PLACEHOLDER_MISSING`（占位/评审由督导注册前补），其余 **0 finding / 0 warning**（exit 2）。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 退出 **0**。
- R16 优先新建三个模块（`src/codist/closure_policy.py`、`src/codist/gate_pairing.py`、`src/codist/cross_dispatch_prior.py`，各 ≤400 行）；存量文件净增合计 **≤ +48 行**（≤60 行预算；含 `plan_inputs.py` 退役代码 `-58` 行后总净变化 **≤ -10 行**）。

## 任务与 AC / case 逐条覆盖

| 任务 | kind | 依赖 | 认领 REQ / AC | 覆盖的 case（逐条） | 职责摘要 |
| --- | --- | --- | --- | --- | --- |
| `T01` | `build` | 无 | `REQ-195` / `AC-221` | `C-01` → `AC-221/c1`；`C-02` → `AC-221/c2`（`c3`–`c5` 在步骤 `expect` 明确标示移交 `T02` 独立验收） | A1+A2：新建 `closure_policy.py`；`task.accepted` 加性键 `basis` 形状与校验；`submit.accept_code` 钉 `basis`；`closure`/`closure_model` 按 `policy_id` 选纯判定函数并输出「历史 / 当前」两栏。 |
| `T02` | `build` | `T01` | `REQ-195` / `AC-221` | `C-03` → `AC-221/c3`；`C-04` → `AC-221/c4`；`C-05` → `AC-221/c5`（依托 `T01` 的 `AC-221/c1`/`c2` 完成整条 AC 闭环） | A3+A4+A6：新建 `gate_pairing.py`；红绿配对收紧为同任务同断言一次修前红+一次修后绿；`drawing_checks.run_checks` 编写期阻断孤立红探针与伪永久 wiring 负例；删除 `plan_inputs.py` 与 `closure.py` 中的 `replay-basis` 代码过渡件，不动 `docs/closure/replay-basis/` 历史文档。 |
| `T03` | `fix` | `T02` | `REQ-202` / `AC-228` | `C-06` → `AC-228/c1`；`C-07` → `AC-228/c2`；`C-08` → `AC-228/c3` | 跨派发 delta 前报：新建 `cross_dispatch_prior.py`（只读扫描同任务已落盘报告，工具判定最近一份，拒更早报告 `E_FIELD_OUT_OF_RANGE`、拒跳过中间轮次 `E_REVIEW_RECORD_STALE`）；薄接入 `dispatch.py` 与 `submit.py`，不碰 `src/codist/review*.py`。 |

## 8 条 case 命令与 PRD 原文一致性自查表

全部 8 条已通过脚本逐字比对 `prd/PRD-0001.md`（rev52，`AC-221` 行 6735–6759、`AC-228` 行 6933–6947），`run.id` 从 `C-01` 连续编号至 `C-08`，`expect_exit` 全为 `0`，逐字一致率 **8/8**：

| run.id | 任务 | AC / case | `run.cmd`（与 PRD 原文逐字一致） | expect_exit | 一致性 |
| --- | --- | --- | --- | ---: | --- |
| `C-01` | `T01` | `AC-221/c1` | `{python} -m unittest tests.test_m10_gate_consistency.GateConsistency.test_acceptance_pins_basis` | 0 | 逐字一致 |
| `C-02` | `T01` | `AC-221/c2` | `{python} -m unittest tests.test_m10_gate_consistency.GateConsistency.test_closure_two_columns` | 0 | 逐字一致 |
| `C-03` | `T02` | `AC-221/c3` | `{python} -m unittest tests.test_m10_gate_consistency.GateConsistency.test_pairing_unit` | 0 | 逐字一致 |
| `C-04` | `T02` | `AC-221/c4` | `{python} -m unittest tests.test_m10_gate_consistency.GateConsistency.test_negative_blocks_at_authoring` | 0 | 逐字一致 |
| `C-05` | `T02` | `AC-221/c5` | `{python} -m unittest tests.test_m10_gate_consistency.GateConsistency.test_replay_basis_retired` | 0 | 逐字一致 |
| `C-06` | `T03` | `AC-228/c1` | `{python} -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report` | 0 | 逐字一致 |
| `C-07` | `T03` | `AC-228/c2` | `{python} -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report` | 0 | 逐字一致 |
| `C-08` | `T03` | `AC-228/c3` | `{python} -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round` | 0 | 逐字一致 |

## 行数预算表（实测基准 = `arch/ratchet.json` rev67）

实测方法：`len(Path(f).read_text(encoding="utf-8").splitlines())`（与棘轮口径一致）。基线修改、新模块 `arch.module.provisional` / ARCH 登记与所需 `ratchet.allocated` 额度由督导在施工前统一办理；本候选未改动 `arch/**`。

| 文件 | 现状 / 锚点 | 目标上限 | 净增 / 净减 | 为什么不能放进新模块 |
| --- | ---: | ---: | ---: | --- |
| `src/codist/closure.py` | 1500 / 1500 | ≤1512 | ≤ +12（T01 +13、T02 -1） | `_collect_fixed`/`_public`/`_print_text` 是收口主流程与 CLI/JSON 出口，必须在此把已验证事件中的 `task.accepted.basis` 传给 `closure_policy` 并渲染两栏。 |
| `src/codist/closure_model.py` | 930 / 930 | ≤936 | ≤ +6（T01 +3、T02 +3） | `_task_findings` 是 `l1_closure` 既有纯判定入口，需透传 `policy_id` 并将红转绿配对薄委托给 `closure_policy` / `gate_pairing`，不破坏三栏与旧摘要。 |
| `src/codist/drawing.py` | 1676 / 1676 | 1676 | 0（不改） | `validate_machine` 已调用 `drawing_checks.run_checks`，A4 编写期检查无需改 `drawing.py`。 |
| `src/codist/submit.py` | 712 / 712 | ≤726 | ≤ +14（T01 +8、T03 +6） | `accept_code` 是代码受理权威服务入口，需薄调用 `closure_policy.build_acceptance_basis` 与 `cross_dispatch_prior.verify_prior_continuity`。 |
| `src/codist/dispatch.py` | 791 / 791 | ≤799 | ≤ +8（T03 +8） | 新派发准备入口在 `dispatch.py`，需暴露 `select_cross_dispatch_prior` 薄委托给 `cross_dispatch_prior`。 |
| `src/codist/ledger_shapes.py` | 605 / 605 | 605 | 0（行内扩展） | `SHAPES["task.accepted"].optional` 是事件形状唯一权威闭集（R4），行内追加 `basis=dict` 不增行。 |
| `src/codist/ledger_core.py` | 1102 / 1102 | ≤1106 | ≤ +4（T01 +4） | `validate_payload` 是账本写入/回放校验唯一权威，需 4 行分发校验含 `basis` 的 `task.accepted`。 |
| `src/codist/drawing_checks.py` | 2358 / 2358 | ≤2362 | ≤ +4（T02 +4） | `run_checks` 是 `drawing check --stage list/full` 必经校验总控，需 4 行导入并委托 `gate_pairing.check_authoring_negatives`。 |
| `src/codist/plan_inputs.py` | 230 / 通用400 | ≤172 | -58（T02 -58） | 整段删除第 173–230 行 `replay-basis` 代码过渡件。 |
| **存量净增项合计** | — | — | **≤ +48（≤60）** | 计入 `plan_inputs.py` `-58` 行后，存量源码总净变化 **≤ -10 行**。 |
| `src/codist/closure_policy.py`（新建，domain） | 0 | ≤400 | 新建（~200–280） | 独立承载 A1 `basis` 构造/校验与 A2 `policy_id` 分发及两栏投影。 |
| `src/codist/gate_pairing.py`（新建，domain） | 0 | ≤400 | 新建（~180–260） | 独立承载 A3 同任务同断言红绿配对与 A4 编写期负例阻断。 |
| `src/codist/cross_dispatch_prior.py`（新建，service） | 0 | ≤400 | 新建（~200–280） | 独立承载 REQ-202 跨派发最近已落盘报告选择与连续性校验。 |

## 自证命令与实际输出

### 1. `drawing check --stage list`

命令：

```powershell
$env:PYTHONPATH='F:\codist\src'
py -X utf8 -m codist.drawing check dispatch/DRW-0058/DRW-0058.rev1.md --root . --stage list
```

退出码：`2`（仅余 1 条预期阻塞 `E_PLACEHOLDER_MISSING`，其余零 finding）：

```text
E_PLACEHOLDER_MISSING /: DRW-0058 rev1 既没有占位（DRW-0058.rev1.placeholder.json）也没有评审记录（DRW-0058.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
```

### 2. `arch check`

命令：

```powershell
$env:PYTHONPATH='F:\codist\src'
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
```

退出码：`0`：

```text
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

### 3. `forbidden` 零重叠与 PRD 8 条 case 逐字复核

通过只读脚本复核：

- `C-01`–`C-08` 共 8 条 `run.cmd` 与 `prd/PRD-0001.md`（`AC-221` c1–c5、`AC-228` c1–c3）逐字相等，`expect_exit == 0`；
- `T01`–`T03` 的全部 `writes` / `created` / `modified` 与 `forbidden`（含 `src/codist/review*.py`、`src/codist/supervisor_*.py`、`channel_adapter.py`、`worker.py`、`process_tree.py`、`docs/closure/replay-basis/**`、受保护目录）**0 重叠**。

## 回填 / 退役计划位置

位于 `dispatch/DRW-0058/DRW-0058.rev1.md` 散文节 **`## 回填与退役计划（A6：replay-basis 过渡件退役）`**（紧接 `## T03` 之后），明确：

1. 只删除 `plan_inputs.py` 与 `closure.py` 中的 `replay-basis` 代码过渡件，不留回退开关（R9）；
2. `docs/closure/replay-basis/M9.json`、旧 `docs/closure/*.json`、历史无 `basis` 的 `task.accepted` 与既有 `milestone.closed` 只读保留、零改写、无历史回填；历史任务在「历史」栏按 `legacy@1` 解释、旧摘要经 `legacy_evidence_digest` 可核，但不得冒充「当前」栏通过；
3. 新收口完全不依赖 `replay-basis/`，依托 `task.accepted.basis` 与两栏纯判定运行，个别历史纪律性缺口统一走 `REQ-185`（`evidence.waived`）。

## `git status --porcelain`

实测原样输出（其中 `dispatch/DRW-0058/` 下的两份文件为本班唯一写入，其余条目为同工作区并行督导/并行起草会话产生，本班未触碰）：

```text
 M dispatch/M10/status.md
 M drawings/REGISTRY.json
?? dispatch/DRW-0058/DRW-0058.rev1.md
?? dispatch/DRW-0058/author-report.md
?? dispatch/DRW-0059/DRW-0059.rev1.md
?? drawings/DRW-0056.rev1.json
?? drawings/archive/DRW-0056.rev1.md
```

本班精确写集核对（`git status --porcelain dispatch/DRW-0058/`）：

```text
?? dispatch/DRW-0058/DRW-0058.rev1.md
?? dispatch/DRW-0058/author-report.md
```
