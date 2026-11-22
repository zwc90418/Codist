# M7B T3-FIX2 回执：按 T3-P0 r3 关闭 4 P1 / 2 P2

`STATUS: partial`

> 代码写集内 4 项 P1 与 2 项 P2 已全部关闭并通过 12/12 离线测试与架构/棘轮门禁；但真实仓 `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json`（位于禁区，由 T0 落盘且禁止本轮修改）仍保存 P1-3 修复前的 `second_order` 与 `sha256`，因此 `impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` 按设计 fail-closed 退出 2（详见「剩余问题」），本回执标 `partial`。

## 改动文件与行数

| 文件 | 行数 | 上限 / 要求 | 说明 |
|---|---:|---|---|
| `src/codist/impact_cone.py` | 382 | ≤ 400 | 限缩 `@1→@2` 原地覆盖到获准 T0 对；新增 `--milestones`；写前复用消费端 `verify_content`；`compute` 兜底检查 `scope` 完整 |
| `src/codist/impact_cone_inputs.py` | 198 | ≤ 200（≤ 300） | `expected_inputs_at` 取消省略 `ledger_seq` 的回退；`_load_one` 强制按版本+哈希读取含 `scope` 的图纸快照 |
| `src/codist/impact_points.py` | 319 | ≤ 350 | `cone.ledger_seq` 升为必填；`reverse_closure` 将 `same_comp_mods` 放入固定点迭代；收口共享纯函数 `diff_blocks`/`registered_arch` |
| `src/codist/arch_impact.py` | 1565 | 净增 ≤ 0（原 1683，净增 -118） | `diff_blocks`/`compute_diff`/`verify_content` 委托至 `impact_cone` 单一权威实现，无环（R2/R4） |
| `tests/test_impact_cone.py` | 1219 | — | 修复 `test_c1` 改读已落盘 rev35/rev26 快照并验 `plan#main → DRW-0001/T06`；新增 5 组 P1/P2 回归用例 |
| `dispatch/M7B/T3-FIX2/report.md` | — | — | 本回执 |

未触碰任何禁区文件（T0/T1/T2 源码、`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、Git）。

## 每条 P1 / P2 修法

### P1-1：`ledger_seq` 必填且复算不得回退
- `src/codist/impact_points.py`（`validate_v2_fields`）：将 `ledger_seq` 从 `opt` 移入 `req`，缺失或非正整数一律报 `E_IMPACT_SHAPE`。
- `src/codist/impact_cone_inputs.py`（`expected_inputs_at`）：取消 `ledger_seq is None` 回退到 `pair_seq` 的分支；`ledger_seq` 缺失或越出 `[pair_seq, max_seq]` 直接拒绝。`load_cone_inputs` 写入记录时刻的账本 `max_seq`。
- 验证：`ImpactCone.test_p1_1_ledger_seq_required_no_fallback`（对注册后、写记录前新增 `DRW-0003`；验证新 `@2` 绑定 `rec_seq` 且包含 `DRW-0003`，省略 `ledger_seq` 被 `validate_v2_fields`/`expected_inputs_at`/`verify_record`/CLI `check` 全拒绝）。

### P1-2：不含 `scope` 的图纸注册 JSON 不得判 `complete`
- `src/codist/impact_cone_inputs.py`（`has_scope`、`_load_one`）：加载图纸快照（`drawings/<id>.md`、`drawings/archive/<id>.rev<n>.md`、`drawings/<id>.rev<n>.md`、`drawings/<id>.rev<n>.json`）时，除校验版本与哈希（及 `json_hash`）外，一律要求 `scope`（含 `req_refs`/`ac_refs` 数组）存在；仅剩不含 `scope` 的注册 JSON 时视为缺快照。
- `src/codist/impact_cone.py`（`compute`）：入口与计算层双重兜底，存在 `missing` 或任一图纸缺 `scope` 时一律标 `degraded_unknown`，不得判 `complete`。
- 验证：`ImpactCone.test_p1_2_drawing_snapshot_without_scope_degrades`（`REQ-01` 仅存在于旧图 `scope`；无旧 `.md` 只剩无 `scope` 的 `.rev1.json` 时判 `degraded_unknown`；直接塞入 `compute` 亦判 `degraded_unknown`；补齐匹配版本+哈希的 `archive` 快照后恢复 `complete` 并捕获旧认领）。

### P1-3：同组件模块进入固定点迭代
- `src/codist/impact_points.py`（`reverse_closure`）：将 `same_comp_mods` 在进入 `while True` 迭代前并入模块集 `am`，不再在返回时才拼入；同组件模块的 `wiring` 反向调用、`consumes` 消费任务及其下游 `produces`/`depends_on` 均在同一迭代中闭包，直到 `(ad, at, am, aep)` 全部不再增长。
- 验证：
  - 单元用例 `ImpactCone.test_p1_3_same_component_module_consumers_in_closure`：验证 `prd_revision` → 同组件 `plan` → `plan#main` → `DRW-0001/T06` → 下游 `DRW-0002/T01` 全进入二阶。
  - 真实仓快照用例 `ImpactCone.test_c1`：在隔离临时根按真实 `PRD-0001.rev34/35`、`ARCH-0001.rev25/26` 与 20 张已注册图纸重算，断言 `DRW-0001/T06` 进入 `second_order.tasks` 且 `check --pair` 退 0。

### P1-4（r1 P1-5）：`record --write` 支持显式里程碑并执行消费端 `verify_content`
- `src/codist/impact_cone.py`：`record` 子命令新增 `--milestones`（逗号分隔、排序去重写入 `affected.milestones`）；复用同一 `compute_diff` / `verify_content`（`arch_impact.py` 委托到此，消除重复且无导入环 R2），`record` 落盘前执行 `validate_v2_record_common + verify_record + verify_content`，任一失败退 2 且不写盘。
- `src/codist/impact_points.py`（`validate_v2_record_common`）：补齐 `affected.*` 非空字符串与 `evidence.verified_content` 布尔校验。
- 验证：`ImpactCone.test_p1_5_record_milestones_and_verify_content`（ARCH 新增模块产生 `flags=["modules"]`：缺 `--milestones` 报 `E_IMPACT_AFFECTED_NARROW` 拒写；篡改 `ARCH rev5` 或仅改 PRD 时篡改 `ARCH rev4` 机器块均被消费端 `verify_content` 报 `E_IMPACT_EVIDENCE` 拒写；补齐 `--milestones M7B,M3` 后写盘通过并过消费端 `validate_record`/`validate_against_record`/`verify_content` 与 CLI `check`）。

### P2-1：原地覆盖 `@1/revision=1` 限定在获准 T0 对
- `src/codist/impact_cone.py`（`_T0_INPLACE_UPGRADE_PAIRS`、`write_record`、`_next_revision`）：仅对获准的 `PRD-0001.rev35__ARCH-0001.rev26` 与 `PRD-0001.rev36__ARCH-0001.rev27` 允许 `@1/revision=1` 原地升级为 `@2/revision=1`；任意其他对的 `write_record(..., revision=1)` 抛 `FileExistsError`，CLI `record --write` 走 `revision=2`（`.r2.json`）而不覆盖原 `@1`。
- 验证：`ImpactCone.test_p2_1_inplace_v1_upgrade_restricted_to_t0_pairs`。

### P2-2（r1 P2-3）：单列 `423 != 402` 的 21 个 T3 CLI 能力差异（不混入 T0/T1/T2 既有失败）
旧全量收据 `dispatch/M7B/T3/run/03-unittest-discover.out:631` 中 `tests.test_capability_claim_binding.MigratedBaselineRatchetTest.test_real_inventory_of_393_has_no_unclaimed_capability` 报 `423 != 402`，差额 **21** 全部来自 T3 新增的 `codist.impact_cone` CLI 能力（1 模块入口 + 2 子命令 + 18 选项）：

1. `cli:codist.impact_cone`
2. `cli:codist.impact_cone#check`
3. `cli:codist.impact_cone#record`
4. `cli:codist.impact_cone#opt:--arch-id`
5. `cli:codist.impact_cone#opt:--arch-rev`
6. `cli:codist.impact_cone#opt:--at`
7. `cli:codist.impact_cone#opt:--base-arch-rev`
8. `cli:codist.impact_cone#opt:--base-prd-rev`
9. `cli:codist.impact_cone#opt:--capability-ref`
10. `cli:codist.impact_cone#opt:--decided-by`
11. `cli:codist.impact_cone#opt:--defenses`
12. `cli:codist.impact_cone#opt:--json`
13. `cli:codist.impact_cone#opt:--level`
14. `cli:codist.impact_cone#opt:--pair`
15. `cli:codist.impact_cone#opt:--prd-id`
16. `cli:codist.impact_cone#opt:--prd-rev`
17. `cli:codist.impact_cone#opt:--rationale`
18. `cli:codist.impact_cone#opt:--root`
19. `cli:codist.impact_cone#opt:--schema`
20. `cli:codist.impact_cone#opt:--summary`
21. `cli:codist.impact_cone#opt:--write`

**T3-FIX2 增量与当前树分离说明**：
- 上述 21 项已由后续基线登记（当前 `docs/CAPABILITY-BASELINE.json` 为 423 项）；
- 本轮因关闭 P1-5 在 `impact_cone record` 新增 1 项选项能力：`cli:codist.impact_cone#opt:--milestones`；
- 另 T3 新增 2 个公开拒绝码：`code:E_IMPACT_CONE_MISMATCH`、`code:E_IMPACT_CONE_UNANSWERED`；
- 当前 `checklist.enumerate_inventory(ROOT)` 共 428 项（= 基线 423 + T3 新增 3 项 `--milestones`/`E_IMPACT_CONE_MISMATCH`/`E_IMPACT_CONE_UNANSWERED` + 非 T3 的对齐码 2 项 `E_ALIGNMENT_REQUIRED`/`E_ALIGN_RETIRE_REQUIRED`）；`tests/test_capability_claim_binding.py` 与 `docs/CAPABILITY-BASELINE.json` 均不在本轮写集内。

## 测试命令与退出码

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `PYTHONPATH=src py -m unittest tests.test_impact_cone -v` | `0` | 12/12 OK（含 c1..c5、P0、P1-1×2、P1-2、P1-3、P1-5、P2-1） |
| `PYTHONPATH=src py -m unittest tests.test_arch_impact_diff tests.test_arch_impact tests.test_impact_matrix tests.test_impact_prd_readonly tests.test_layers` | `0` | 61/61 OK（定向回归，未跑全量套件） |
| `PYTHONPATH=src py -m codist.arch check arch/ARCH-0001.md` | `0` | 0 block（无新棘轮超行、无导入环、无层级违规） |
| `PYTHONPATH=src py -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` | `2` | `E_IMPACT_CONE_MISMATCH /cone/sha256`（记录 `777a708eed65...`，重算 `ea9ba2261da0...`；见下） |

## 剩余问题

1. **禁区内的 T0 `@2` 影响面记录需按 P1-3 修复后的闭包重生成**：
   - `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json`（与 `PRD-0001.rev35__ARCH-0001.rev26.json`）在禁区 `arch/**` 内，是 P1-3 修复前落盘的；修复 P1-3（把同组件模块放进同一轮迭代）后，真实仓重算发现原本漏掉的二阶对象：
     - `rev36__ARCH27` 新增 6 张图（`DRW-0008/0010/0011/0015/0019/0021`）、9 个任务（含 `DRW-0001/T06`、`DRW-0001/T03`、`DRW-0015/T02/T03/T05/T06/T07/T08`、`DRW-0021/T06`）、4 个模块（`closure`/`dispatch`/`evaluate`/`flow`），重算 `sha256 = ea9ba2261da0dc1566795489a3f98c9c82d4a17752b2ddad7c33cac41ebe1ced`。
     - `rev35__ARCH26` 新增 1 张图（`DRW-0019`）与 1 个任务（`DRW-0001/T06`）。
   - 下一步（需督导 / T0 执行）：用 `python -m codist.impact_cone record --prd-rev 36 --arch-rev 27 --level minor --milestones M3,M5C,M6,M7B ... --defenses <补齐上述二阶条目答复> --write` 生成合规 `.r2.json`（或由 T0 原地更新），之后 `check --pair PRD-0001.rev36__ARCH-0001.rev27` 即可退 0。
2. **能力基线与测试数字同步（非本轮写集）**：
   - 需将 T3 新增的 `cli:codist.impact_cone#opt:--milestones`、`code:E_IMPACT_CONE_MISMATCH`、`code:E_IMPACT_CONE_UNANSWERED` 登记入 `docs/CAPABILITY-BASELINE.json` 并同步 `tests/test_capability_claim_binding.py`。
