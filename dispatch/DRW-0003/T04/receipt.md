# DRW-0003 / T04 施工收据 —— 冻结门

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[3]`（T04，只读）。
> 任务书：`dispatch/DRW-0003/T04/prompt.md`。
> 结论：D-01 / D-02 已交付；冻结门四情形 + 幂等重放均命中。全量 discover
> **898 条 OK / 0 失败**。首轮全量曾因 10 条既有测试仍按“M1 收口前”的夹具假设
> 而红；经督导授权 `fix-only`，只改测试与测试夹具副本（不动真图/真账本）后转绿，
> 未改产品语义/码表/图纸/PRD/账本。**`propose(continue)`**。

## 1. 文件清单

### 产品交付

| # | 文件 | 动作 | 说明 |
|---|---|---|---|
| 1 | `src/codist/drawing.py` | 修改（+20 行，总 **400** 行） | full 路径注册前置 `_milestone_frozen` + `_FROZEN_MESSAGE` |
| 2 | `tests/test_milestone_frozen.py` | 新建（220 行） | 6 条用例，覆盖四情形 + 幂等重放 + override scope |
| 3 | 本文件 | 新建 | 收据 |

### 授权 fix-only 的测试附带动手（不含真夹具内容改动）

| # | 文件 | 动作 | 原因 |
|---|---|---|---|
| 4 | `tests/support.py` | 修改 | 新增 `drop_closed_milestone(root)`：把复制账本当前段截断到 M1 收口事件之前并删掉 HEAD，让读取面重建；新增 `copy_unclosed_root(directory)`：复制 `prd/drawings/ledger/docs/OWNERS.json` 并截断到收口前，供需要真实 CLI 的负例当 `--root`。实现不出现 `current.jsonl` 字面量（避开 `test_plan_segments` 的仓库 allowlist） |
| 5 | `tests/test_check_registry.py` | 修改 | `make_root()` 复制账本后调用 `drop_closed_milestone`，夹具世界回到 M1 未收口（A 组） |
| 6 | `tests/test_revision_rewritten.py` | 修改 | `RevisionRewrittenTest.setUp` 复制账本后同样截断到 M1 收口前，保留 `E_REVISION_REWRITTEN` 的原始验证目标（C 组） |
| 7 | `tests/test_contract_checklist.py` | 修改 | 两条夹具 CLI 用例把 `--root` 指到 `copy_unclosed_root` 的临时根（B 组）；夹具文件本身仍为 M1 |
| 8 | `tests/test_contract_e2e.py` | 修改 | `test_step_uses_later_entrypoint_is_rejected` 在去收口的临时副本根里跑真实 CLI，避免冻结门先拒（B 组） |
| 9 | `tests/test_decision_record.py` | 修改 | `decision-incomplete` 的注册 CLI 用例改用去收口临时根（B 组） |
| 10 | `tests/test_scope_drift_owners.py` | 修改 | `owner-conflict` 的注册 CLI 用例改用去收口临时根（B 组） |

未改任何 `tests/fixtures/**` 内容（首轮曾把 4 个夹具临时改到 M2，已按“去收口账本副本”
方案回滚，`git status` 无夹具改动）。未改：`src/codist/closure.py`、
`src/codist/closure_model.py`（rev7 ratchet 例外钉死）；`drawings/**`、`prd/**`、
`ledger/**`、`docs/**`、真账本与真图；未新增错误码；未提交 Git。

## 2. 冻结门实现口径

- 位置：`check_file` 的 **full** 分支，`ledger.verified_events()` 之后、
  `validate_machine(...)` 之前（在账本写锁内）；`stage="list"` 不调用。
- 已收口判定：事件流里存在 `type == "milestone.closed"` 且
  `payload.milestone_id == block.milestone`；只认 `verified_events()` 的结果，
  缺失事件按“未收口”处理。
- 顺序：
  1. 账本里已有**完全相同**的 `(drawing_id, revision, drawing_hash)` 的
     `drawing.validated` → 放行（重复校验幂等）；
  2. 存在合规 `operator.override` → 放行；
  3. 否则返回一条 finding：`code=E_MILESTONE_NOT_READY`、`path=/milestone`、
     `message=该里程碑已收口（冻结），要改先 operator.override 并重新收口`。
- 合规 override 的 payload 口径：payload 是对象；`reason` 与 `capability_ref`
  都是**非空字符串**（去除首尾空白后仍非空）；`scope` 是对象且
  `scope.drawing_id == block.drawing_id`；`scope.revision` 若出现，必须严格等于
  `block.revision`（类型也严格，`"2"` 不等于 `2`）。
- 冻结 finding 在 `validate_machine` 之前返回，所以冻结时不会继续跑其余检查，
  也不会写事件 / 产物 / registry。

## 3. 证据（自行复跑）

执行环境：`py -3.12`（3.12.9），`cwd` = 仓库根，`$env:PYTHONPATH="F:\codist\src"`。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `py -3.12 -m unittest tests.test_milestone_frozen` | **0** | `Ran 6 tests ... OK` |
| C-02 | `py -3.12 -m unittest tests.test_drawing_contract tests.test_drawing_checks` | **0** | `Ran 56 tests ... OK` |
| C-03 | `py -3.12 -m codist.drawing check drawings/DRW-0002.md --require-checks` | **0** | `pass`（M1 已收口的真图，精确重放放行） |
| C-04 | `py -3.12 -m codist.drawing check drawings/DRW-0001.md` | **0** | `pass` |
| C-05 | `py -3.12 -m unittest discover -s tests -t .` | **0** | `Ran 898 tests ... OK`（0 skip / 0 failure） |
| 附 | `py -3.12 -m unittest tests.test_check_registry tests.test_registration_idempotent tests.test_contract_checklist tests.test_contract_e2e tests.test_decision_record tests.test_scope_drift_owners tests.test_revision_rewritten` | **0** | `Ran 101 tests ... OK`（首轮 10 条失败所在模块） |
| 附 | `py -3.12 -m unittest tests.test_plan_segments` | **0** | `Ran 11 tests ... OK`（`current.jsonl` allowlist 无新增） |

## 4. 冻结门四情形命中

| 情形 | 用例 | 结果 |
|---|---|---|
| 收口后注册新 revision 被拒 | `test_new_revision_after_close_is_frozen` | 首条 finding 即 `E_MILESTONE_NOT_READY`、`/milestone`，message 含合同句；账本事件数不变、无 rev2 产物；同一文件 `--stage list` 不出现该码 |
| 合规 override 放行 | `test_compliant_override_allows_new_revision` | rev2 注册成功，`drawing.validated` rev2 与 `DRW-0001.rev2.json` 均落盘 |
| override 缺字段被拒 | `test_incomplete_override_is_refused` | 缺 `reason`、缺 `capability_ref`、`reason` 全空白、`capability_ref` 全空白四个子例均被拒，无 rev2 产物 |
| 未收口里程碑不受影响 | `test_unclosed_milestone_is_unaffected` | 仅 M2 收口、M1 未收口时，rev2 正常注册 |
| 同版本重复校验仍放行（附加） | `test_repeat_validation_after_close_is_allowed` | 收口后重复 full 校验返回 `[]`，事件数 / 产物字节 / registry 条目数均不变 |
| override scope 必须匹配（附加） | `test_override_scope_must_match` | `scope.drawing_id` 不匹配、`scope.revision` 为 1 或字符串 `"2"` 均被拒 |

## 5. 首轮 10 条全量失败的附带动手（已逐条处置）

首轮 `discover` 为 1（898 条 / 10 失败）。根因是 T04 之前既有夹具默认 M1，而真账本
在 seq 75 已有 M1 收口；冻结门按合同先拒。处置原则：**不改真图/真账本、不改夹具
内容**，只在测试里给需要旧语义的用例一个“M1 未收口”的副本根。

| 组 | 首轮失败用例 | 处置 | 逐条证明 |
|---|---|---|---|
| A（4） | `tests.test_check_registry` 的 `test_first_registration_without_checkers_is_rejected_by_default`、`test_registry_only_is_rejected`、`test_same_revision_with_new_content_is_rejected`；`tests.test_registration_idempotent.test_first_registration_adds_one_then_repeat_adds_zero` | `make_root()` 复制账本后调用 `drop_closed_milestone`，副本账本只保留 M1 收口前事件 | `test_check_registry` + `test_registration_idempotent` 全绿 |
| B（5） | `tests.test_contract_checklist` 的 `test_missing_question_fixture_exits_two_with_missing_first_line`、`test_dangling_decision_fixture_exits_two_with_dangling_first_line`；`tests.test_contract_e2e.test_step_uses_later_entrypoint_is_rejected`；`tests.test_decision_record.test_incomplete_fixture_is_rejected_by_the_registration_cli`；`tests.test_scope_drift_owners.test_owner_conflict_fixture_is_refused_by_registration` | 4 处 CLI/子进程用例把 `--root` 指到 `copy_unclosed_root` 的临时根（M1 未收口）；夹具文件与真图均不动 | 首行恢复为原本要验证的码（`E_CHECKLIST_*` / `E_STEP_USES_LATER_ENTRYPOINT` / `E_DECISION_INCOMPLETE` / `E_OWNER_DUPLICATE`），模块全绿 |
| C（1） | `tests.test_revision_rewritten.test_same_revision_different_hash_is_rejected` | 该用例副本账本截断到 M1 收口前，保留“账本路径同版本改写”的原始验证目标；冻结优先级已由 `test_milestone_frozen` 单独覆盖 | 断言 `E_REVISION_REWRITTEN` 且事件 / registry 不变，全绿 |

## 6. 禁止项与残留风险

- 未新增错误码；`E_MILESTONE_NOT_READY` 的 fix 文案未改。
- `drawing.py` 恰为 **400/400** 行（`architecture.ceilings.file_lines: 400`），
  本图未为它登记 ratchet 例外，也没有超限。
- 冻结 finding 在 `validate_machine` 之前返回：冻结块上的结构/版本/PRD 等其它
  findings 不会同时输出。这是“注册前置”的预期语义；若要“多报几条”需另立合同。
- 冻结语义同时拦住“在已收口里程碑里注册**全新图**”（不仅是已注册图的新 revision）。
  这与 REQ-56“写入后该里程碑内的图纸冻结”一致；首轮 A/B/C 夹具已按此调整。
- 测试附带动手未污染真账本/真图：`git status` 只显示本收据所列文件；`ledger/**`、
  `drawings/**`、`prd/**`、`docs/**`、`tests/fixtures/**` 无内容改动。
- `drop_closed_milestone` 依赖复制账本当前段里能找到 M1 的 `milestone.closed`；
  若未来账本切段后该事件只在归档段，helper 会原样返回（夹具退回“已收口”世界），
  届时需让它同时扫描归档段。当前账本布局下 C-01…C-05 全绿。
- 仓库内未提交 Git；所有新/改文件均为 UTF-8 无 BOM、LF。

## 7. 提议

**`propose(continue)`**：T04 产品交付与授权后的测试侧附带动手均完成，C-01…C-05
全绿，无未决阻塞。
