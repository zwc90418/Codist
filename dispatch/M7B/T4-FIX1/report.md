# M7B T4-FIX1 回执

**STATUS: partial**

> 结论先行：
> - 原 `dispatch/M7B/T4/review/codex-r2.md` 的 **7 P1 / 4 P2** 中，6 P1 + 4 P2 已完成修复与回归（P1-6 经核对权威 PRD 归入 `rejected-overengineering` 并获 `gpt-6.2-astra` r1/r2 明确背书），随后经 r1→r2→r3→r4 四轮深度静态自审持续收敛了 30+ 项边界与安全加固。
> - 因已达派工单「**最多 4 轮**」自审上限，r4 仍余 **P0=0 P1=8 P2=3 P3=1 (`CONCLUSION: fail`)**，严格遵守「**评审 P0/P1/P2=0 后再提交**」硬约束，**本轮未执行 `git commit`**，`HEAD` 仍为 `e672b80`，全部改动留在工作树中且未触碰任何禁区文件，供下一轮定向收尾。
> - 规模红线全部达标：`alignment.py` **339/340**、`impact_points.py` **400/400**、`arch_impact.py` **1564/1567**、`closure.py` **1438/1440**、`drawing_prd.py` **357/400**。

---

## 一、原 r2（7 P1 / 4 P2）逐条修法与回归用例

| 原 r2 项 | 修法摘要 | 对应回归用例（`tests/test_alignment_flow.py` 等） |
|---|---|---|
| **P1-1** `pending` 以普通 build 受理冒充 align | 删除「钉当前 PRD 且无 repair 理由」猜测逻辑；仅按经哈希核验的注册图（`arch_impact._registered_drawing_doc`）内 `kind == "align"` 任务及其受理时序判定；r4 进一步按锥后各修订快照 `drawing_revs` 绑定任务实质内容最后变更顺序 `changed_at` | `test_p1_1_and_p1_2_pending_kind_and_coverage`（普通 build 不清图 + 混合修订独立分两支：仅 build 仍冻 / 仅 align 即解冻）、`test_r3_p1_and_p2_full_regression`（P1-5/P2-1） |
| **P1-2** `pending` 未核对 align 覆盖范围 | 对比锥一阶/二阶需求与验收（合并钉住图 `pdoc` 与最新图 `doc`），仅计覆盖目标变化或针对被删条目原模块路径声明具体退役谓词的 `align` 任务；锥外 align 不清锥内项 | `test_p1_1_and_p1_2_pending_kind_and_coverage`、`test_r1_p1_2_deleted_req_requires_targeted_retirement_not_unrelated_align`、`test_r2_a1_a2_a7_b1_pending_fail_closed_retire_scope_modules_and_precone_align` |
| **P1-3** 非强制 `@2` 版本对上无效 `@2` 记录未全冻结 | `impact_points.alignment_gate` 对 `drawing_register`/`dispatch_request` 只要 `state["missing"]` 或 `state["problems"]` 非空（含 `E_IMPACT_SHAPE` 等不在 `CONE_BLOCK_CODES` 的错误）一律全冻结 `E_IMPACT_HOLD` + `E_ALIGNMENT_REQUIRED`；加载锥图前先拦截畸形记录 | `test_p1_3_invalid_v2_on_non_mandatory_pair_freezes_all`、`test_r1_p1_6_p2_2_p2_3_p2_4_additive_malformed_nul_and_shared_baseline`（P2-2） |
| **P1-4** `complete` 下 grant 提前跳过 pending | `impact_points.alignment_gate` 在 `complete` 分支中先执行 `dispatch_conflicts` / `check_drawing_policy` 判 pending 交集，命中 pending 时即使有 grant 仍拒 `E_ALIGNMENT_REQUIRED`；同步 `tests/test_impact_cone.py` L808–825 区分 `E_IMPACT_HOLD` 与 `E_ALIGNMENT_REQUIRED` | `test_p1_4_grant_cannot_skip_pending_alignment_and_major_not_bypassed`、`tests/test_impact_cone.py::test_p0_four_points_old_cli_and_grants` |
| **P1-5** `drawing_closed=True` 绕过缺记录/非 complete 冻结 | `impact_points.alignment_gate` 将 `missing`/`problems`/`v2_blocked`/`cone.status != "complete"` 冻结判定前置于 `drawing_closed` 检查之前 | `test_p1_5_drawing_closed_cannot_bypass_non_complete_or_missing_freeze` |
| **P1-6** `milestone_confirm` 加入无条件收敛动作 | **不采纳，归入 `rejected-overengineering`**（见第四节；已获 `gpt-6.2-astra` r1、r2 确认） | `test_p1_4_grant_cannot_skip_pending_alignment_and_major_not_bypassed`（`minor+complete` 无 grant 放行具体 `M1`；`major+complete` 仍拒 `M1`） |
| **P1-7** `absent_symbol` 漏检嵌套块定义 | `alignment.ast_has_symbol` 改为按同词法作用域遍历控制流块（`If`/`While`/`For`/`With`/`Try`/`Match`），覆盖导入/赋值/解包/类型别名/定义头部海象绑定/显式点分赋值（`Box.old_fn = ...`），并隔离函数体与无关类体 | `test_p1_7_and_p2_4_closure_nested_symbol_and_dangling_symlink`、`test_ast_has_symbol_covers_defs_classes_assigns_reexports_and_nested_scopes`、`test_r2_a3_a4_a5_a6_a8_a9_b2_hardening`、`test_r3_p1_and_p2_full_regression` |
| **P2-1** 部分对齐后仍冻结全锥模块 | `alignment.pending` 仅保留剩余 pending 图的新旧模块并集（缺失文档时 fail-closed 回退全锥），已对齐图独有新旧模块释放 | `test_pending_requires_all_align_tasks_accepted_and_ignores_regular_accept`、`test_r2_a1_a2_a7_b1_pending_fail_closed_retire_scope_modules_and_precone_align` |
| **P2-2** 既有图升版因历史认领误报错 | `alignment._changed_drawing_refs` 与 `check_drawing_policy` 对比候选块与可信前版 `prior_block`，只针对本次增改/删除的 REQ/AC 校验锥交集（缺候选块或前版则 fail-closed） | `test_p2_2_existing_drawing_keeps_historical_claim_and_adds_outside_req`、`test_r1_p1_3_p1_4_p1_7_p1_9_gate_and_doc_hardening` |
| **P2-3** `retires=[{"kind":[]}]` 抛 `TypeError` | `alignment.validate_retires` 先判 `isinstance(k, str)` 再查 `RETIRE_KINDS` 闭集，返回 `E_ALIGN_RETIRE_REQUIRED` | `test_p2_3_unhashable_retires_kind_returns_error_not_typeerror` |
| **P2-4** `absent_file` 悬空链接漏检 | `closure._retire_predicate_gap` 先检 `raw.parent.resolve().is_relative_to(base)` 与 `raw.is_symlink()`，`absent_file` 对终端链接直接报 gap；其余路径解析异常统一捕获 `(OSError, ValueError, RuntimeError)` 转为 `E_ALIGN_RETIRE_REQUIRED` | `test_p1_7_and_p2_4_closure_nested_symbol_and_dangling_symlink`、`test_r2_a3_a4_a5_a6_a8_a9_b2_hardening` |

---

## 二、逐轮自审记录（4/4 轮）

> **评审通道说明**：在当前 Windows 沙箱下直接让 `codex exec -s read-only` 调用内部 shell 工具会卡死（首轮曾触发 2 次 `gpt-6.2-astra` + 1 次 `gpt-6.2-sol` 15 分钟超时并按规杀进程）；经最小探针定位后，保持原命令 `-m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only` 不变，将完整带行号源码、全量 `git diff HEAD`、行数表、写集授权与前轮评审原文内联写入 `review-task-rN.md` 做纯静态审查，r1–r4 均在 45–60 秒内完整落盘。

| 轮次 | 模型 | 任务文件 | 评审原文 | 计数 | 结论 |
|---|---|---|---|---|---|
| r1 | `gpt-6.2-astra` | `dispatch/M7B/T4-FIX1/review-task-r1.md` | `dispatch/M7B/T4-FIX1/review/codex-r1.md` | `P0=0 P1=9 P2=8 P3=0` | `CONCLUSION: fail` |
| r2 | `gpt-6.2-astra` | `dispatch/M7B/T4-FIX1/review-task-r2.md` | `dispatch/M7B/T4-FIX1/review/codex-r2.md` | `P0=0 P1=9 P2=4 P3=1` | `CONCLUSION: fail` |
| r3 | `gpt-6.2-astra` | `dispatch/M7B/T4-FIX1/review-task-r3.md` | `dispatch/M7B/T4-FIX1/review/codex-r3.md` | `P0=0 P1=10 P2=4 P3=1` | `CONCLUSION: fail` |
| r4 | `gpt-6.2-astra` | `dispatch/M7B/T4-FIX1/review-task-r4.md` | `dispatch/M7B/T4-FIX1/review/codex-r4.md` | `P0=0 P1=8 P2=3 P3=1` | `CONCLUSION: fail` |

---

## 三、实跑验收命令与结果

Python：`C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`$env:PYTHONPATH='src'`：

| 命令 | 退出码 | 关键输出 / 备注 |
|---|---:|---|
| `python -m unittest tests.test_alignment_flow tests.test_arch_impact_gate tests.test_milestone_hold tests.test_drawing_amend tests.test_layers` | `0` | `Ran 67 tests in 14.599s` / `OK` |
| `python -m unittest tests.test_alignment_flow tests.test_impact_cone tests.test_arch_impact_gate tests.test_arch_unblock tests.test_milestone_hold tests.test_drawing_amend tests.test_layers tests.test_code_capability_trace` | `0` | `Ran 130 tests in 46.387s` / `OK` |
| `python -m codist.arch check arch/ARCH-0001.md` | `0` | `alignment.py` 339/340、`impact_points.py` 400/400、`arch_impact.py` 1564/1567、`closure.py` 1438/1440；仅既有施工期告警 `W_ARCH_PLANNED_MATERIALIZED` 与既有 ratchet 审批告警 |
| `python -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` | `0` | `impact@2 校验通过（PRD-0001.rev36__ARCH-0001.rev27）` |
| `python -m codist.impact_cone check` | `2` | 仅卡在 `HEAD=e672b80` 既有历史记录 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 的 `E_IMPACT_CONE_MISMATCH`（`arch/**` 属本轮禁区，未修改） |
| `python -m unittest discover -s tests -t .` | `1` | **全量汇总行**：`Ran 3442 tests in 1156.972s` / `FAILED (failures=1, skipped=3)`；唯一失败为 `tests.test_s12fix2_write_isolation.test_m6_check_adds_no_prd_resigned_to_copy_ledger`，原因系禁区文件 `arch/ARCH-0001.md` 中 `src/codist/alignment.py` 仍标 `planned` 触发实仓 M6 `closure check` 报 `E_ARCH_MODULE_UNMAPPED`（3,441 条其余用例全绿） |

---

## 四、提交信息

- **提交哈希**：**未提交**（工作树停留在 `HEAD=e672b80` 之上；因 r4 评审结果为 `P0=0 P1=8 P2=3 P3=1 fail`，未满足「评审 P0/P1/P2=0 后再提交」条件）。
- 工作树中属于本轮写集的改动文件：`src/codist/alignment.py`、`src/codist/impact_points.py`、`src/codist/arch_impact.py`、`src/codist/closure.py`、`src/codist/drawing_prd.py`、`src/codist/drawing.py`、`src/codist/drawing_schema.py`、`src/codist/declarations.py`、`docs/DRAWING-CODES.md`、`tests/test_alignment_flow.py`、`tests/test_impact_cone.py`、`dispatch/M7B/T4-FIX1/**`。禁区文件（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、`dispatch/M7B/OPS-LOG.md` 等）零修改。

---

## 五、`rejected-overengineering`

### 原 r2 P1-6：`milestone_confirm` 不得加入 `is_converging_action` 无条件放行名单

- **权威 PRD 依据（`prd/PRD-0001.rev36.json`）**：
  1. `REQ-98` / `AC-119`：明确规定 `major` 阻塞四个点位（含「里程碑确认」），且缺记录按 `major` 处理。
  2. `REQ-153` / `AC-179 c5`：要求存在 REQ/AC 修改或删除的版本对在缺合规 `impact@2` 记录时四个阻塞点（含 `milestone_confirm`）一律拒绝，且四条解除通道与 grant 均不可绕过。
  3. `REQ-155` / `AC-181 c1`：列举的收敛动作豁免白名单仅含 `impact_cone record`、`drawing amend --reason align`、`kind:align` 派工与对齐后收口，**不包含 `milestone_confirm`**。
- **真实反例**：若将 `milestone_confirm` 加入无条件 `is_converging_action`，则缺记录或 `major` 判定下 `check_hold(root, "milestone_confirm", ...)` 直接返回空 `hold`，直接击穿 `test_arch_impact_gate.py`、`test_milestone_hold.py`、`test_impact_cone.py` 中 8 条锁定 `AC-119`/`AC-179 c5` 的既有测试；而在合规 `minor + complete` 下即使 `pending` 非空，`milestone_confirm` 已通过既有 `point_hold` 放行（已由 `test_p1_4` 正反双向验证）。
- **评审确认**：`gpt-6.2-astra` 在 `codex-r1.md`（“r2 P1-6 的 `rejected-overengineering` 归类成立：不应把 `milestone_confirm` 加入无条件放行名单”）与 `codex-r2.md`（r1 P1-1 复核行）均明确认可该驳回。

---

## 六、未决项（供下一轮 T4-FIX2 / 收尾直接承接）

1. **r4 残留 8 P1 + 3 P2（详见 `dispatch/M7B/T4-FIX1/review/codex-r4.md`）**：
   - **F1** (`src/codist/alignment.py:95-96`)：未知模块名（不在 `pmap` 中）不应回退构造默认猜测路径 `src/codist/{m}.py`，应区分旧文档明确文件与表外未知模块名。
   - **F2 & Q1** (`src/codist/alignment.py:98`)：无扩展名具体文件（如 `bin/worker`）不应按无 `.` 当作目录允许子路径匹配；显式目录前缀 `src/codist/pkg/` 同时接受目录本身 `src/codist/pkg` 与其后代。
   - **F3** (`src/codist/alignment.py:45`)：普通任务收缩 `req_refs`/`ac_refs` 时须核对被撤出的认领已交由候选 `align` 任务承接（或有可核验条款退役依据），不能撤掉无人接手的有效认领。
   - **F4** (`src/codist/alignment.py:154`)：`pending` 按修订滚动比对 `prev_sub` 时，应从 `prev_sub` 剔除在某修订中消失或已非 `align` 的 task_id，防止「消失后原样重建」继承旧受理。
   - **F5** (`src/codist/alignment.py:101`)：当 `pdoc` 已有具体符号/字面量/文件路径证据时，删除项的退役匹配应绑定该目标而不仅绑定所在文件。
   - **F6** (`src/codist/drawing_prd.py:109-118`)：`prior_drw` 分支先选最近的前版 `drawing.validated` 事件，再判定其 PRD pin 是否可信或走既定回退，不因缺 pin 跳过 rev2 回退到 rev1。
   - **F7** (`src/codist/alignment.py:181-196`)：混合锥在所有锥内图均对齐后，仍须保留无任何已对齐图归属的独立锥模块（`cone_m - al_m`），不能随最后一张图清零。
   - **F8** (`src/codist/closure.py:916,921`)：`actual_exit` 须显式排除 `bool`（`isinstance(x, int) and not isinstance(x, bool)`），防止 `False == 0` 冒充成功退出码。
   - **Q2** (`src/codist/arch_impact.py:1296-1297,1337`)：为 `_cone_drawing_docs` 建单次事件索引、仅加载 pin/当前头/锥后所需版本，且在非 `pending` 分支避免预加载历史。
   - **Q3** (`tests/test_alignment_flow.py:1603`)：当前头后继回归改用带实质新增 `align` 的同一候选，仅改 `revision` 成对断言「当前 rev 拒 / 当前 rev+1 放行」。
2. **P3 记录（C1）**：`src/codist/drawing.py:811` 为兼容旧事件契约将 `reason="align"` 折叠为 `"scope"`/`None`，后续如扩展事件 schema 可另记原始操作理由。
3. **禁区依赖项（非 T4-FIX1 写集）**：
   - `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 存在 `HEAD=e672b80` 既有的 `E_IMPACT_CONE_MISMATCH`（导致无 `--pair` 的 `impact_cone check` 退 2）。
   - `arch/ARCH-0001.md` 将 `src/codist/alignment.py` 从 `planned` 转正为 `existing` 后，`test_s12fix2_write_isolation.test_m6_check_adds_no_prd_resigned_to_copy_ledger` 与实仓 M6 收口即可恢复全绿（3,442/3,442）。
