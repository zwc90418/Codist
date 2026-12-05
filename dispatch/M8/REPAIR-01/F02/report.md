# F02 施工回执

**结论：F02 已完成。** `check` 与 `amend` 共用一次取值的判定时钟；`list` 校验传入候选图纸上下文；上一版已受理任务的块实质变更或被删时，`amend` 列出任务及原因，未确认则阻塞。`--ack-drop-accepted` 只解除这条新门禁，成功后 stdout 单行输出 `dropped=<ids>`，不重放 `task.*` 事件。

**三处红证据**

用 `HEAD`（`99298ed`）的生产模块运行本单三个回归夹具：`Ran 3 tests`，`FAILED (failures=3)`，退出 `1`。原文节选：

```text
test_amend_passes_clock_to_impact_gate
AssertionError: 'E_IMPACT_GRANT_SHAPE' unexpectedly found in ['E_IMPACT_HOLD', 'E_IMPACT_GRANT_SHAPE', 'W_ARTIFACT_UNUSED_EXEMPT']
存在独立任务授权但没有注入时钟：过期判定不可做，授权按不可用处理

test_list_stage_wraps_impact_context
AssertionError: {'E_ALIGNMENT_REQUIRED'} is not false
缺少候选图纸 DRW-0002 内容，无法证明不跨图依赖或引用待对齐集合

test_amend_reports_dropped_acceptances
AssertionError: 'E_AMEND_DROPS_ACCEPTED' not found in [] : []
```

补第九项人工门禁前，存活用例另实测 `AssertionError: 9 != 8`；补齐后通过。

**改动与行数**

| 文件 | 增删 | 内容 |
|---|---:|---|
| `src/codist/drawing.py:330` | +71 / −25 | 时钟与 list 上下文透传；按事件发生时的图纸 revision 识别受理，用去除 cosmetic 键后的 canonical bytes 比较任务块。**1473 → 1519 行，上限 1533。** |
| `src/codist/drawing_codes.py:321` | +6 / −1 | 只新增 `E_AMEND_DROPS_ACCEPTED`，登记到 8.18 闭集（`:629`），归属 `REPAIR-01/F02`（`:693`）。 |
| `docs/DRAWING-CODES.md:340` | +1 / −0 | 契约行与码表投影一致：触发条件、归属与 remedy。 |
| `tests/gate_remedies.py:110` | +7 / −0 | 在 `STATE_GATES` 登记 `HUMAN`、`human_decision_only=True`；操作员核对清单后用 `--ack-drop-accepted` 重跑原命令。 |
| `tests/test_drawing_amend.py:163` | +137 / −0 | 覆盖受理丢失、确认、账本不重放及 list 上下文。 |
| `tests/test_audit_impact_grant_gate.py:131` | +35 / −0 | 只新增 amend 独立 grant 用例。 |
| `tests/test_gate_liveness.py:2183` | +26 / −2 | 人工门禁断言固定为 **9**；真实 CLI 未确认退出 `2`，执行登记的 remedy 后退出 `0`、输出 `dropped=T01` 并生成 rev2 产物。 |

**五条必测用例**

1. `test_amend_passes_clock_to_impact_gate`：无 grant 时仍报 `E_IMPACT_HOLD`；注入同一时钟后，生效 grant 使 `E_IMPACT_GRANT_SHAPE` 和 `E_IMPACT_HOLD` 消失，退出 `0`。
2. `test_list_stage_wraps_impact_context`：同一候选块的 `list` 不再出现 `E_IMPACT_HOLD` 或 `E_ALIGNMENT_REQUIRED`。
3. `test_amend_reports_dropped_acceptances`：改动已受理 T01 的 deliverable、不加旗标，返回阻塞码，消息包含 `T01` 和「块变了」，未提交。
4. `test_amend_ack_lets_dropped_acceptances_through`：函数级确认后不阻塞，清单为 `["T01"]`；JSON 模式下 stdout 仍只输出 `dropped=T01`。
5. `test_amend_does_not_write_task_events`：成功后原账本前缀逐事件不变，新增事件只有 `drawing.validated`，无新增 `task.*`。

**验证与真仓对照**

- `py -X utf8 -m unittest tests.test_drawing_amend`：30 条通过，退出 `0`。
- `py -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_drawing_arch_pin`：31 条通过，退出 `0`。
- `tests.test_gate_liveness` 的九项人工 remedy 用例定向运行通过；相邻的 `tests.test_alignment_flow`、`tests.test_drawing_relations`、`tests.test_m5b_checks`、`tests.test_artifact_closure` 共 158 条通过，均退出 `0`。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md`：退出 `0`，无阻塞；`W_ARCH_RATCHET_APPROVED` 确认 `drawing.py` 为 1519 行、审批上限 1533。`git diff --check` 退出 `0`。

| `DRW-0024` 检查 | 改前 | 改后 |
|---|---|---|
| `--stage list` | 退出 `0`，两个 warning，无 impact/alignment 阻塞 | 退出 `0`，同两码 |
| `--stage full` | 隔离副本退出 `0`，两个 warning，零阻塞 | 独立隔离副本退出 `0`，同两码 |

两条检查改前、改后的输出原文一致：

```text
W_ARTIFACT_UNUSED_EXEMPT /tasks/3/deliverables/0/not_consumed: 交付物 D-01 的产物无人消费已豁免：owner=supervisor，reason=review_report 服务只由同任务的 review.py CLI 入口调用；仓内没有第二个模块消费该符号，T05 骨架不再等报告
  fix: 豁免已记录：确认 owner 与 reason 仍然成立；产物有消费者后删掉 not_consumed
W_ORDER_DECLARED_ONLY /tasks/2/depends_on/0: 任务 T03 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
```

当前真仓数据没有复现预期的改前 `list` 假红；离线夹具用同一候选块复现了红→绿。`full` 可能注册修订，故只在同一真仓快照的两份隔离副本上执行，未改真仓账本或图纸。

**自评审**

- [R1] `review-r1.json:1`：`revise`，1 个 P1、1 个 P2；修正旧格式受理的事件时 revision 解析，以及对象与 payload 的任务身份冲突。
- [R2] `review-r2.json:1`：`pass`，确认上述两项清零；仍待补码表文档与第九项实跑。
- [R3] `dispatch/M8/REPAIR-01/F02/review-r3.json:1`：`pass`，补齐后复审全部七个文件，`findings: []`，无 P0/P1/P2。

**未做与存量问题**

- 不自动重放受理，不改 `ledger_view.py`、影响面判定、干跑记录或 `arch/ratchet.json`；未写 Git 索引、提交或真仓账本。调度目录只新增授权的 R3 评审产物，本回执由 `run_worker` 落盘。
- 扩展套件仍有两项基线失败：`test_drawing_codes_have_fix` 的全量投影缺 18 个既有码；`test_gate_liveness.test_c5` 有 34 个既有码未分类。逐集合比较确认改前改后完全一致；F02 新码的投影、分类和实际解阻均已单独验证。

STATUS: done