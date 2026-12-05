STATUS: draft

## run6 · rev12：r3 验链封套 P1

- `verify_chain` 把真实 `object.kind` 传给 `validate_payload(..., for_write=False)`。错封套不再由 `verified_events()` 交付，读取端返回普通 `LedgerError`，码为 `E_SEGMENT_TAMPERED`；写入校验与既有断言不变。
- 回归先验证 `task` 封套的 `@2/BLOCK_NO_ROUTE` 正常交付，再把同一记录改为 `system` 封套、重算末条哈希并写回测试段。`run/r6-before-fix.out` 记录修复前误放行；修复后精确断言读取端的篡改错误码。

Python 3.12.9，`PYTHONPATH=src;.`。指定七套测试、图纸检查与只读路径检查均退出 0：

| 验证 | 结果 | `run/` 收据 |
|---|---|---|
| 重派 / 账本 core / payload 形状 | 13、17、18 个方法通过 | `r6-redispatch.out`、`r6-ledger-core.out`、`r6-event-payload-shapes.out` |
| worker 入口 / 预检 / 督导收敛 | 27、28、14 个方法通过 | `r6-worker-entry.out`、`r6-preflight.out`、`r6-supervisor-converge.out` |
| worker 合同 | 182 个方法，`OK`；1 个 symlink 子例因环境跳过 | `r6-worker-contract.out` |
| 图纸 `check --stage list` / 声明路径 | 通过 / 九条 | `r6-drawing.out`、`r6-status.out` |

本轮只改 `src/codist/ledger_core.py`、`tests/test_m10_redispatch.py`、本草稿及 `run/` 收据。未改图纸、未写 Git、未写 `report.md`。

## run5 · rev12：r2 三条 P1

三条 P1 已修，指定七套测试 **127/127**，图纸 `check --stage list` 通过。

- P1-1：`--dispatch-target` 在 `judge_redispatch` 通过后、探测通道前调用同一个 `guard_dispatch`。`@2/BLOCK_NO_ROUTE` 后只有 `task.activated`、没有合法 `task.unblocked` 时，CLI 返回档四守卫的 `E_AMEND_OUT_OF_SCOPE`；零探测、零通道执行、零进程、零新增账本事件。
- P1-2：写入与档四回放共用任务阻塞码判据，省略版本按 `BLOCK_CODE_TABLE@1` 并检查 task scope。无版本 `BLOCK_LEDGER_UNRECOVERABLE` 返回 `E_FIELD_OUT_OF_RANGE`，账本无新增；合法无版本任务码仍可写入与回放。
- P1-3：`Ledger.append` 将封套 `object.kind` 交给同一判据；`system` 封套加第九码返回 `E_FIELD_OUT_OF_RANGE`，账本无新增；相同 payload 配任务封套仍能写入并被档四回放识别。
- 从 rev12 图纸重算 `redispatch-list.json` 的九条路径和摘要；跨 revision 受理、整表校验、简报归属及既有账本负例保持通过。

使用 Python 3.12.9、`PYTHONPATH=src;.`。`run/r5-before-fix.out` 记录三条新用例在修复前均复现；修复后收据如下：

| 验证 | 结果 | `run/` 收据 |
|---|---|---|
| 重派 / worker 入口 | 12/12、27/27 | `r5-redispatch.out`、`r5-worker-entry.out` |
| 预检 / 通道 | 28/28、11/11 | `r5-preflight.out`、`r5-channel-adapter.out` |
| 账本 core / payload 形状 | 17/17、18/18 | `r5-ledger-core.out`、`r5-event-payload-shapes.out` |
| 督导收敛守卫 | 14/14 | `r5-supervisor-converge.out` |
| rev12 图纸 / 声明路径 | 检查通过、9/9 | `r5-drawing.out`、`r5-status.out` |

本轮只改声明路径中的七条及本草稿与 `run/` 证据；Git 仅执行指定只读状态检查。未改图纸、未启动实际派工、未写 `report.md`。

## run4 · rev10：P1-2 错误码收尾

C-05 已转绿，重派套件 **9/9**。`src/codist/ledger_core.py:296` 只在写入且唯一问题是 `task.blocked` 的版本化任务码契约时，透出 `PayloadSchemaError(code=E_FIELD_OUT_OF_RANGE)`。`ledger_shapes.partition_violations` 复用 `block_code_table_violations`，分别返回普通形状问题和版本化任务码问题，不从文案推断错误码。普通形状错误（包括与契约问题并存）及读链篡改继续报 `E_SEGMENT_TAMPERED`；`drawing.activated` 原有 `E_LEDGER_SCHEMA` 不变。

- `tests/test_m10_redispatch.py:208`：第九码缺版本、`@1` 携带第九码、未知版本、仅 loop 可用的 `BLOCK_LEDGER_UNRECOVERABLE` 四例均精确断言 `E_FIELD_OUT_OF_RANGE`；未知键、版本字段类型错误、未知键与缺版本并存均精确断言 `E_SEGMENT_TAMPERED`。七例均走 `Ledger.append`，账本无新增；同一违规 payload 写入模拟历史链并重算封套哈希，读链仍报 `E_SEGMENT_TAMPERED`。旧格式回放与 `@2` 正例通过。
- `tests/test_event_payload_shapes.py:328` 锁定缺必填键的既有拒绝码；`tests/test_event_payload_shapes.py:433` 直接改动测试段字节，仍断言 `E_SEGMENT_TAMPERED` 且不是 `PayloadSchemaError`。
- `dispatch/M9/redispatch-list.json` 按 rev10 图纸重算八条路径和摘要；清单一致性测试通过。指定只读 `git status` 输出八条声明路径，见 `run/r4-status.out`；未暂存、未提交。

使用 Python 3.12.9、`PYTHONPATH=src;.` 和默认仓外临时目录；以下命令均退出 0，详细输出在 `run/`。

| 验证 | 结果 | 证据 |
|---|---|---|
| 重派 / worker 入口 | **9/9、27/27** | `r4-redispatch.out`、`r4-worker-entry.out` |
| 预检 / 通道 | **28/28、11/11** | `r4-preflight.out`、`r4-channel-adapter.out` |
| 账本 core / payload 形状 | **17/17、18/18** | `r4-ledger-core.out`、`r4-event-payload-shapes.out` |
| 账本回归（含上述两套，共九套） | **132/132** | `r4-ledger.out` |
| 图纸 `check --stage list` | 通过；保留既有 `W_WIRING_NEGATIVE_REUSED`（8/14） | `r4-drawing.out` |

本轮只改 `ledger_core.py`、`ledger_shapes.py`、`test_m10_redispatch.py`、`redispatch-list.json` 及本草稿和 `run/` 证据；未改图纸、未起实仓派工、未写 `report.md`。

## run3 历史记录（rev9）

四项通过；P1-2 的组合校验已挡住非法写入，但账本错误码尚未达标，不能验收。清单已按 rev9 注册任务重算全部七条路径及摘要。

## 五条逐条处置

- **P1-1**：`judge_redispatch` 按账本归属的 `(drawing, task)` 保留 `task.accepted`；`task.activated` 仍绑定候选 revision。`test_accepted_task_cannot_be_redispatched_in_a_new_revision` 先确认 rev8 是当前任务，再验证 rev7 受理使 CLI 拒绝，零探测、零通道执行、零子进程、账本无新增。
- **P1-2（部分）**：账本形状入口与裁决复用显式「版本 + 任务码」判定。`@1` 不认第九码，`@2` 才认；账本级 `BLOCK_LEDGER_UNRECOVERABLE` 不属于任务码。显式校验拒缺版本；通用形状仍兼容无版本的旧格式，绝不把第九码当旧记录。C-05 `test_v1_readable_and_unversioned_ninth_code_rejected` 逐条比对旧记录回放原样，并通过 `Ledger.append` 验证缺版本、`@1`、未知版本三例均拒且零新增；随后三个精确错误码断言均失败：外层仍为 `E_SEGMENT_TAMPERED`。
- **P1-3**：回放按事件的版本和任务码选档四阻塞，并保留旧码兼容。C-03 `test_block_no_route` 写入真实裁决计划产生的 `@2` 事件；`guard_dispatch` 写入前放行、写入后以 `BLOCK_NO_ROUTE` 拒绝。C-05 逐条验证旧任务码进入回放。
- **P2-4**：worker 先验整个清单的数组形状、三个必含键的类型和值、坐标顺序及唯一性，再选目标。`test_invalid_unrequested_rows_reject_the_whole_manifest` 覆盖非数组、坏行、非目标行缺键、错误版本类型、跨版本重复和乱序；拒绝发生在裁决、通道、进程和账本写入前；干净清单仍走 fake 通道。
- **P2-5**：简报按事件 seq 在校验过的账本链上定位，解析并精确匹配图、任务、revision，不替缺失的 `drawing_id` 补候选图号。`test_brief_requires_verified_matching_block_event` 覆盖异图同任务、缺图号、旧 revision、被篡改的事件；C-03 保留匹配事件的字段逐项比较。

## 两个新符号的实现位置

- `block_code_table_violations`：`src/codist/ledger_shapes.py:440`。
- `active_block_codes`：`src/codist/supervisor_converge.py:203`。

## 关联套件数字

使用 Python 3.12、`PYTHONPATH=src;.`；`run/r3-*.out` 保存输出。

| 套件 / 门禁 | 实测 | 输出 |
|---|---|---|
| `tests.test_m10_redispatch` | 9 个方法；8 通过，C-05 的 3 个错误码子例失败；无跳过 | `run/r3-redispatch.out` |
| `tests.test_worker_entry` / `tests.test_m10_preflight` / `tests.test_channel_adapter` | **27/27、28/28、11/11**，无跳过 | `run/r3-worker-entry.out`、`run/r3-preflight.out`、`run/r3-channel-adapter.out` |
| 账本及形状 | **132/132**，含 `test_event_payload_shapes`、`test_m10_grant`、`test_ledger_schema`、`test_ledger_core`、`test_ledger_core_closure`、`test_ledger`、`test_ledger_e2e`、`test_ledger_view`、`test_ledger_codes` | `run/r3-ledger.out` |
| 督导收敛、裁决、授权 | **29/29**：`test_supervisor_converge`、`test_supervisor_judge`、`test_supervisor_authority` | `run/r3-supervisor.out` |
| 流程模型 | **56/56**：`test_flow_model`、`test_flow_ladder`、`test_flow_integration`、`test_flow_dependency_gate`、`test_flow_note_codes` | `run/r3-flow.out` |
| worker 扩展回归 | 202 个方法，200 通过；`test_worker_contract` 一个用例报 12 个子例错误，现有 symlink 能力检查跳过 1 个子例 | `run/r3-worker-related.out` |
| `codist drawing check --stage list drawings/DRW-0048.md` | 退出 0；有 `W_WIRING_NEGATIVE_REUSED`（wiring 索引 8/14 共用同一负例命令） | `run/r3-drawing.out` |

worker 扩展组另含 `test_worker_budget`、`test_worker_notifier`、`test_worker_report_order`、`test_worker_status`、`test_m10_preflight_margin`。红灯出在旧 M9 夹具的非显式路由：图纸声明为 `modified` 的 `drawing_relations.py`、`drawing_inputs.py`、`supervisor_preview.py`、`supervisor.py` 在夹具中缺失。未修改既有断言或添加跳过。

## 写集原始输出

```text
 M src/codist/flow_model.py
 M src/codist/ledger_shapes.py
 M src/codist/supervisor_converge.py
 M src/codist/supervisor_judge.py
 M src/codist/worker.py
?? dispatch/M9/redispatch-list.json
?? tests/test_m10_redispatch.py
```

只运行了指定的只读 `git status`（`GIT_OPTIONAL_LOCKS=0`）；退出 0。stderr 的全局 ignore 权限告警另存 `run/r3-status-stderr.out`。`flow_model.py` 是 run2 已有的改动，本轮未再写该文件。

## 还没做

- **P1-2 外层码**：`src/codist/ledger_core.py:296` 固定把 `ledger_shapes.violations` 返回的问题包装为 `E_SEGMENT_TAMPERED`；`ledger_shapes` 不能反向依赖它抛异常而形成生产依赖环。请扩写集或派给账本 owner：在账本入口用既有 `PayloadSchemaError` 单独映射版本化组合错误到 `E_FIELD_OUT_OF_RANGE`，保留一般形状错误的码；如要在封套层约束 `object.kind`，也须在能看到封套的账本入口处理。然后复跑 C-05 和账本套件。
- **实仓预检/派工**：未启动。按源码静态计数，`flow_model` 413、`ledger_shapes` 531、`supervisor_converge` 417、`supervisor_judge` 506、`worker` 453 行；均高于默认 400 行。run2 已记录实仓额度阻塞；本轮未改规则、棘轮基线或配置。旧 M9 夹具缺失声明和图纸 wiring 告警亦未越界修改。
- 未发起评审、未写 `report.md`、未验收。
