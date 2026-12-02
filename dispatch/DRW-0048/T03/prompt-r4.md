# DRW-0048/T03 · run4（单点收尾）：`ledger_core` 已进写集，把拒绝码按契约透出

图纸已升 **rev10**（`task.activated` 1381 / `drawing.activated` 1382）：`src/codist/ledger_core.py` 已进 T03 写集（D-08，authority `ledger_core#validate_payload`，wiring W-16）。写集现在是**八个路径**。

你 run3 的结论正确：`ledger_shapes` 已拒三种非法组合、零新增事件，但 `ledger_core:296` 把它包装成 `E_SEGMENT_TAMPERED`，于是 C-05 的精确断言 8/9。

## 只做这一件

在 `src/codist/ledger_core.py` 的写入校验路径上：当失败**恰好是** `block_code_table` 的「版本 + 码」契约违规（缺版本 / 未知版本 / `@1` 附第九码 / 非 task scope）时，把 `E_FIELD_OUT_OF_RANGE` **原样透出**；其它形状错误、未知键、分片篡改等仍返回 `E_SEGMENT_TAMPERED`。

- 不许把整条 `E_SEGMENT_TAMPERED` 放宽成 `E_FIELD_OUT_OF_RANGE`（那会让真篡改也变成输入错误）；
- 复用 `ledger_shapes.block_code_table_violations`，不要写第二套判据；
- 既有账本套件必须全绿（尤其断言 `E_SEGMENT_TAMPERED` 的那些用例）。

## 完成判据

```bat
<py> -X utf8 -m unittest tests.test_m10_redispatch -v          # 必须 9/9
<py> -X utf8 -m unittest tests.test_worker_entry -v            # 27/27
<py> -X utf8 -m unittest tests.test_m10_preflight -v           # 28/28
<py> -X utf8 -m unittest tests.test_channel_adapter -v         # 11/11
<py> -X utf8 -m unittest tests.test_ledger_core -v             # 若存在，必须全绿
<py> -X utf8 -m unittest tests.test_event_payload_shapes -v    # 若存在，必须全绿
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/flow_model.py src/codist/supervisor_judge.py src/codist/worker.py src/codist/ledger_shapes.py src/codist/supervisor_converge.py src/codist/ledger_core.py tests/test_m10_redispatch.py dispatch/M9/redispatch-list.json
```

- 只写八个声明路径（+ `draft.md`/`run/`）；不 Git、不碰其它文件。
- 更新 `dispatch/DRW-0048/T03/draft.md`（`STATUS: draft`），写清「透出规则」与「其它错误仍 tampered」的用例证据；不写 `report.md`。
