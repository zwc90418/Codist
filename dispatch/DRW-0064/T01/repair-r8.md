# DRW-0064/T01 rev3 r8 修补索引

派工 `D-ad80e9acde734685b485e5fc0c2a24f7` · 运行 `2313bf9c1e274c8ea4fe2da25792bbf4`

| Finding | 实现位置 | 修法 | 回归位置¹ | 原始输出与退出码 |
|---|---|---|---:|---|
| F-01 | `dispatch.py:520、supervisor_wake.py:389` | 一次派工与常驻派工均在持锁有效时刻检查 review 和 impact 门。 | 169、231 | [F01-F02-F07-unittest.out](run/r8-F01-F02-F07-unittest.out) · 0 |
| F-02 | `dispatch.py:742` | 结束预算和 ended 基于同一锁内时刻，时钟回退时可按原 dispatch_id 幂等查询。 | 200 | [F01-F02-F07-unittest.out](run/r8-F01-F02-F07-unittest.out) · 0 |
| F-03 | `supervisor_authority.py:159` | 地基激活后按裁决有效时刻拒绝到期 PRD grant。 | 477 | [F03-F05-unittest.out](run/r8-F03-F05-unittest.out) · 0 |
| F-04 | `supervisor.py:244` | pending 拒绝在首条事件缺失时恢复原裁决。 | 501 | [F03-F05-unittest.out](run/r8-F03-F05-unittest.out) · 0 |
| F-05 | `supervisor.py:257、supervisor_resume.py:47` | 保留原裁决和已落账事件，在追加前持久化剩余事件的有效时刻。覆盖两次中断与后续重放。 | 504 | [F03-F05-unittest.out](run/r8-F03-F05-unittest.out) · 0 |
| F-06 | `drawing.py:1167、drawing.py:1226` | 生效后豁免核验与关图共用 gate_at，旧夹具仍按最后核验时刻拒绝到期授权。 | 272 | [F06-F08-focused-unittest.out](run/r8-F06-F08-focused-unittest.out) · 0 |
| F-07 | `dispatch.py:775` | CLI 允许省略 --at，激活服务按真实激活边界决定参数有效性。 | 248 | [F01-F02-F07-unittest.out](run/r8-F01-F02-F07-unittest.out) · 0 |
| F-08 | `submit.py:666` | 生效后评审请求的幂等重试也拒绝显式 at，账本字节保持一致。 | 317 | [F06-F08-focused-unittest.out](run/r8-F06-F08-focused-unittest.out) · 0 |
| F-09 | `tests/test_ledger_time_view.py:120` | AST 门递归扫描 src/codist 与 scripts，用同名脚本的直接比较作反例。 | 627 | [C-04-unittest.out](run/r8-C-04-unittest.out) · 0 |
| F-10 | `tests/test_ledger_time_view.py:37、tests/test_ledger_time_view.py:783` | 完整摘要与改动前提交 `2246982d` 的规范字节对比。 | 706 | [C-05-unittest.out](run/r8-C-05-unittest.out) · 0 |

¹ 回归行号对应 [test_ledger_time_view.py](../../../tests/test_ledger_time_view.py)。

F-05 的 journal 保留原裁决时间和原计划，另记补写事件的锁内有效时刻。恢复以事件内容、时刻与 seq 顺序匹配，已追加的事件和 ops 记录均可重放。

F-10 的固定字节来自提交 `2246982d25847e6772893d561e75bcba52f85963` 的收口折叠与规范序列化，对应夹具账本 seq 1–8。[基线输出](run/r8-closure-pre-t01-baseline.out)

额外运行的 `tests.test_m10_waiver.Waiver.test_t13_snapshot_and_seven_counterexamples` 在旧夹具第 1529 行登记新豁免时返回授权拒绝。使用正式 r7 bundle 摘要核对过的源码在同一行复现。F-06 的新定向用例覆盖生效前到期拒绝和生效后回拨关图，均通过。证据见[当前诊断](run/r8-waiver-current-diagnostic.out)和[r7 对照](run/r8-waiver-pre-r8-baseline.out)。

原 [正式 astra @1](../../../reviews/D-214306301b024832bbbf64de2ecb6d7d.json) 结论为 fail，P0=0、P1=7、P2=3，报告 SHA-256 为 `9dfaee92213de8a7872899fdad3ddc3cac6ce57dd303d9d105765caf7361eb8c`。本轮修补记录见 [repair-r8.md](repair-r8.md)。独立 astra @2 由督导接续，正式受理由督导裁定。
