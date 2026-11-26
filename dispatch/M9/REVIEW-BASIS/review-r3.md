| 级别 | 位置 | 发现 |
|---|---|---|
| P1 | `src/codist/review_schema.py:772` | 自动报告已会把未核销 P1 写成 `fail`，但签字副本仍可只把 `conclusion` 改为 `pass`。`src/codist/review_report.py:260` 允许副本改变结论，而 `check_release_basis` 不复核 `findings`。因此，对新端到端用例生成的报告，仅改结论就能消除唯一的 `/conclusion` 拒绝，原 P1 仍在。 |
| P1 | `src/codist/review_inputs.py:114` | 第 4 项未完全关闭。有效图纸下，显式传入 `traces["prd"] = None` 会被当作未提供，仍返回锚点；比较 `rev` 时也会把 `2.0` 与 `2` 判为相同。反过来，图纸自身缺少或错填 `rev` 时，`src/codist/review_inputs.py:122` 会传入 `None`，使 Markdown 回退跳过版本核对。 |
| P2 | `src/codist/review_schema.py:898` | 新结论函数只认 `resolved`，但 `src/codist/review.py:2003` 也把 `cleared`、`closed`、`fixed` 认作已清。同一条 `status="fixed"` 的 P1 会被争议入口判为已清，却被自动报告写成 `fail`。 |
| P2 | `tests/test_review_schema.py:263` | 第 5 项的实现已拒绝混合类型，但 `req_refs=["REQ-170", 1]` 的测试不能证明这一点：执行到这里时，JSON 已删除，Markdown 已换成哈希不匹配的正文。即使恢复旧逻辑、静默丢弃 `1`，断言仍会通过。混合损坏 `req_id` 的用例则有独立的匹配哈希夹具。 |

第 2、3 项的两条派发路径及指定反例已核对。四个生产文件均未超限：`review.py` 2099/2102、`review_schema.py` 971/976、`review_inputs.py` 143/400、`review_report.py` 399/400。C-01 收据记录 `run`、`check` 均退出 0，原报告仅在 `/at` 被拒，补入时点后通过。本次未修改文件，未运行测试套件。

SUMMARY: P0=0 P1=2 P2=2 P3=0 VERDICT=fail