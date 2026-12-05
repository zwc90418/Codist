**rev3 候选已起草，11 条验收命令均与 PRD 逐字一致；自验误触发了注册。** 我执行的 `amend --reason scope --of 2 --json` 没有带 `--apply`，但本仓的 `amend_file` 仍会提交注册。我没有先核对这条写入路径，导致账本新增 `drawing.validated` **seq 1538**，并更新了注册产物。正本仍是 rev2，rev3 未激活。我没有回滚账本，也没有改源码或测试。

**起草回执**（为遵守“只写两个文件”的要求，不另建回执文件）
- [rev3 候选](dispatch/DRW-0057/DRW-0057.candidate3.md)保留 T01–T05、M10A 和 PRD rev52；[评审占位](reviews/DRW-0057.rev3.placeholder.json)由 `make_placeholder` 生成，与候选哈希一致。
- **T06 / AC-211 六例**：`ledger_core.py:63`、`:134` 和 `:414` 对应事件、角色和 payload 校验；`ledger_shapes.py:69` 对应深形状；`closure.py:1041` 对应报告与摘要；`drawing.py:669`、`:1144` 对应注册与关图。新建测试声明为 `tests/test_m10_waiver.py`。接线：`EP-06 → W-06 → ledger_core#validate_payload`。
- **T07 / AC-214 五例**：`ledger_shapes.py:217` 对应 v1/@2 分流；`closure_debt.py:229`、`:255` 是实际 gate 裁决消费者；`review_debt.py:1336`、`:1351` 是现有 v1 fid 消费者。新建测试声明为 `tests/test_m10_adjudication.py`。接线：`EP-07 → W-07 → closure_debt#_disposition`。
- **写集不符**：`drawing.py`、`closure.py` 和 `closure_model.py` 目前不消费 gate 裁决；`closure_debt.py:253` 也仍拒绝性质豁免，但它不在 T06 写集内。T07 的通用注册、关图、收口及简报接线仍需督导确认写权。候选保留相应验收断言，没有把债务对账当作生产接线通过。
- **校验**：`py` 启动器未找到解释器，改用本机 Python 3.12.9 执行同一模块。`amend` 输出 `[]`、退出 0；随后调用真正只读的 `amend_findings`，同样返回 `[]`，账本 HEAD 保持 1538。未运行尚未实现的 11 条用例。
- **`drawing_hash`**：`124591268e6847f5d35d12310bf3a1fc0195fb3e4f43d743c20bcb255e5fdf49`

| 文件 | 实测 / 锚点 | 余量 |
|---|---:|---:|
| `ledger_core.py` | 1104 / 1104 | 0 |
| `ledger_shapes.py` | 580 / 580 | 0 |
| `closure.py` | 1469 / 1476 | 7 |
| `drawing.py` | 1648 / 1650 | 2 |
| `closure_model.py`（不在写集） | 899 / 906 | 7 |
| `review_debt.py` | 1985 / 1985 | 0 |
| `closure_debt.py` | 389 / 400（图纸通用上限，无专锚） | 11 |

**建议先不要激活或派工 rev3**：由督导处置 seq 1538 的提前注册，并确认 T07 缺失接线的写权。