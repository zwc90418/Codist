# DRW-0049 / T01 第四轮回执

**结论：P0-2 的继承语义已在追加和回放两端生效，四组验证全部通过。判据的物理位置未迁移，原因见下。**

没有改 `tests/test_m10_grant.py`。修改前后该文件的 SHA-256 一致：`6c33d4cb57c8b814adbccc82ca0d19ce092e53e277bb5e9011287f04e733725f`。

## 行为与范围

- 分配省略 `milestone` 时继承授权范围；两边都省略时同为不限范围。继承只在判定时生效，不回填事件字段。
- 分配显式指定里程碑时，授权必须同样指定且同值。回归用例用同一 `M10A` 授权验证省略里程碑可取得额度，而显式 `M10B` 无法追加、回放也不给额度；较新的无效分配不会掩盖较早的继承额度。
- **判据位置偏差**：`ledger_store` 的追加路径和 `arch_ratchet` 经 `arch_headroom` 的消费路径仍复用 `ledger_core.ratchet_grant_scope`，判据只实现一处。用 rev54 的 `arch_layers.forbidden_imports` 复核：`ledger_store`（`io`）和 `ledger_core`（`domain`）均不允许反向依赖 `arch_headroom`（`service`）；`arch_headroom` 还通过 `grant` 依赖 `ledger_store`，反向调用会成环。本轮按禁改 `arch/` 的要求保留领域层单点，未绕过门禁；若必须迁移物理位置，需先确认新的分层方案。
- P0-1 的 `allowed_to`、P1-3 的坏引用跳过及追加引用校验、P1-4 的 45 类与扣除清单保持不变。未写生产账本、未改 `arch/`、未运行 `scripts/review.py`、未启用宿主 Goal。

## 指定证据

系统启动器未识别已安装的 Python；仅在验证会话内将 `py` 转发到本机 Python 3.12.9，`PYTHONPATH` 指向工作区 `src`。独立测试发现复核得到 18、43、54 项。

| 命令 | 实测结果 |
| --- | --- |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine` | 18 项，0 failures，退出码 0 |
| `py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure` | 43 项，0 failures，退出码 0 |
| `py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | **54 项，0 failures**，退出码 0 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | `findings: []`，退出码 0；保留 `W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED` |
