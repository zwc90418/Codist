# M7B T2-FIX5 验收回执

STATUS: partial

r3 的 3 P1 / 2 P2 已修复，指定切片与历史回填测试全过。M6 的四条写集外夹具失败在修改前后均复现，未改夹具或放宽门禁。

## 评审项与证据

| 项 | 验证结果 |
| --- | --- |
| P1-1 跨图 pin | `DRW-0002.rev23` 的 `EP-09/EP-10` 仍钉 `DRW-0001.rev25`；报告钉 rev30 时，原图以及删 `ref`、删 `ref.revision`、损坏 `depends_on` 后重算报告材料摘要的变体均拒绝。`depends_on` 复用 `drawing_schema.dependency_ref`。临时仓中的四种残缺投影均能从与登记哈希匹配的正文恢复，恢复出的 pin 和订阅都通过检查。 |
| P1-2 入口摘要 | 摘要前按图纸版本和本地/引用形状校验订阅行；真实 `EP-01` 缺 `kind`（或 `limits`、`invoke`、`created_by`）时，相同残本仍返回 `missing_subscribed_item`，无导出摘要。`EP-09` 缺 `ref` 或 `revision` 同样拒绝。 |
| P1-3 未知 schema | 真实 PRD rev34、ARCH rev25 改为 `@999` 后，切片和 `pin_only` 都返回 `incomplete_snapshot`，摘要函数不出值；历史回填 golden 不变。 |
| P2 枚举错型 | `origin`、`role`、`status` 分别置为 `[]`，均返回 `missing_subscribed_item`，不抛异常。 |
| P2 后置否定 | `portalocker; flock/fcntl rejected` 仅识别 `portalocker`。只改 `reason` 时，订阅 `flock` 或 `fcntl` 均为 `slice_equal`，订阅 `portalocker` 为 `slice_changed`。 |

## 实跑

- Python 3.12.9；临时目录置于本任务写集内。
- `python -m unittest tests.test_slice_digest tests.test_slice_digest_backfill -v`：11/11 通过，退出 0（15.438s）。
- `python -m unittest tests.test_m6_review`：62 通过、4 失败、0 错误，退出 1（3.908s）；与修改前四个失败用例完全一致。
- `src/codist/slice_digest.py`：PowerShell 行数与 Python `splitlines()` 均为 350 行。未跑全量，未更改 Git 或禁区文件。

## 写集外未决

- `tests/test_m6_review.py:3390`：`ReviewGates.test_c12_required_pins_cannot_be_omitted`。
- `tests/test_m6_review.py:1472`、`tests/test_m6_review.py:1587`、`tests/test_m6_review.py:1622`：`ReviewInput.test_c2`、`ReviewInput.test_c3`、`ReviewInput.test_c4`。
- 下一步：另开写集修正 `tests/test_m6_review.py:758` 的 `_seed_registries` 骨架夹具，补齐 PRD schema、ARCH 必需结构与图纸依赖字段或匹配正文，再复跑 M6。
