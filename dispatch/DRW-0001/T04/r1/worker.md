T04 主路径已实现并验证，待评审。Python 3.12.9，`PYTHONPATH=src`；基线 323 条测试通过。

| 步骤 | 实跑命令 | 退出码 |
|---|---|---:|
| C-01 | `python -m unittest tests.test_plan_segments` | 1 |
| C-02 | `python -m codist.plan --write` | 0 |
| C-03 | `python -m unittest tests.test_plan_segments` | 0 |
| C-04 | `python -m codist.plan --check` | 0 |
| C-05 | `python -m codist.plan --check --root tests/fixtures/stale-plan` | 2 |
| C-06 | `python -m unittest discover -s tests -t .` | 0 |

C-01 两条失败均因归档事件漏读：切段后 PRD 注册状态由 `True` 变为 `False`，跨段事件列表少一条。修复后专项 **11 条通过**，全量 **334 条通过**。

交付物及改动：

- D-01：[plan_model.py](../../../../src/codist/plan_model.py:47) 的 `load_events` 改为仅调用 `ledger_store.events(root)`，保留签名和返回形状。
- D-02：新增 `tests/fixtures/stale-plan/` 五个文件，含合法 PRD、完整注册事件和故意过期的进度表。
- D-03：[test_plan_segments.py](../../../../tests/test_plan_segments.py) 新增跨段一致性、CLI 出口和全仓扫描断言；白名单逐文件登记。
- D-04：[plan.py](../../../../src/codist/plan.py:50) 补齐无事件退出 3、带码账本拒绝退出 2 的出口。

X-01～X-04 均有验证证据：切段前后派生内容逐字一致；过期夹具退出 2；全量零失败；半账本退出 2，首行 `E_SEGMENT_TAMPERED: current.jsonl seq=1: 当前段缺失`，stderr 无 Traceback，干净根退出 0。

收尾复测：专项、`--write`、`--check` 均退出 0；过期夹具 2；no-ledger 夹具 3；半账本 2。重新生成的 `docs/PROGRESS.md` 与原文件字节一致，真实账本未变。临时根及其锁文件已清理，无本任务新增残留。未运行 Git、联网或安装依赖。

风险：派生读取按合同不验证哈希链；未发现阻塞项。

T04 回执结束。