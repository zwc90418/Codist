# DRW-0064/T01 rev3 r10 修补记录

派工 `D-efd14a9758d64066b3e33f19e8597ee8`，运行 `04e24ea74f8b461da7df9c8bad2242fb`。

| Finding | 实现 | 修法 | 回归与退出码 |
|---|---|---|---|
| F-01 | [supervisor_adhoc.py:247](../../../src/codist/supervisor_adhoc.py#L247) · [supervisor_adhoc.py:330](../../../src/codist/supervisor_adhoc.py#L330) | 临时派工只读与写入两条收尾都在账本锁内选择盖章策略。夹具分别验证生效前显式时间、生效后有效盖章及写入确认。 | [回归](../../../tests/test_ledger_time_view.py#L200) · [F-01.out](../../../run/workers/04e24ea74f8b461da7df9c8bad2242fb/F-01.out) · 退出 0 |
| F-02 | [worker.py:408](../../../src/codist/worker.py#L408) · [ledger_time_view.py:129](../../../src/codist/ledger_time_view.py#L129) | 完成时间以账本 started.at 为下界，完成信封与收据共用该终点。真实派工夹具验证正常的 60 秒耗时，以及墙钟回拨时成功发布零秒信封。 | [回归](../../../tests/test_ledger_time_view.py#L255) · [F-02.out](../../../run/workers/04e24ea74f8b461da7df9c8bad2242fb/F-02.out) · 退出 0 |
| F-03 | [ledger_task_event.py:36](../../../scripts/ledger_task_event.py#L36) | 生命周期脚本保留图纸激活 dry-run，写入会引导走正式激活入口。生效前后、带或省略 --at 的写入请求均退出 2，账本和夹具文件字节一致。 | [回归](../../../tests/test_m10_rituals.py#L117) · [F-03.out](../../../run/workers/04e24ea74f8b461da7df9c8bad2242fb/F-03.out) · 退出 0 |
| F-04 | [supervisor_authority.py:159](../../../src/codist/supervisor_authority.py#L159) | 生效后按 PRD 对象和版本匹配 grant，再用锁内有效时间判到期。相同授权字符串下的其他对象或版本均无法掩盖当前授权过期。裁决重放的正例夹具补齐了已绑定的 PRD 版本。 | [回归](../../../tests/test_ledger_time_view.py#L650) · [F-04.out](../../../run/workers/04e24ea74f8b461da7df9c8bad2242fb/F-04.out) · 退出 0 |
| F-05 | [drawing.py:1139](../../../src/codist/drawing.py#L1139) · [drawing.py:1142](../../../src/codist/drawing.py#L1142) | 宿主复跑以已验证前缀和时钟读数推导 UTC 日，写入时继续在锁内复验。夹具覆盖前驱进入次日后墙钟回拨、显式时间拒绝零追加、宿主真实复跑与盖章同日。 | [回归](../../../tests/test_ledger_time_view.py#L415) · [F-05.out](../../../run/workers/04e24ea74f8b461da7df9c8bad2242fb/F-05.out) · 退出 0 |
| F-06 | [review.py:1530](../../../src/codist/review.py#L1530) · [review.py:1831](../../../src/codist/review.py#L1831) · [review.py:1373](../../../src/codist/review.py#L1373) | CLI 与 API 保留显式空字符串，交给账本拒绝。省略时间走锁内盖章。CLI 的反证发布步骤拆出为函数，保留路径、文件身份和无覆盖检查。 | [回归](../../../tests/test_ledger_time_view.py#L454) · [F-06.out](../../../run/workers/04e24ea74f8b461da7df9c8bad2242fb/F-06.out) · 退出 0 |
| F-07 | [supervisor_wake.py:386](../../../src/codist/supervisor_wake.py#L386) | 常驻派工在持锁通过门禁后创建运行目录、写入 inflight 和登记 managed dispatch。真实宿主状态夹具验证拒绝零写入，按原 run ID 重试后登记与派工均完成。 | [回归](../../../tests/test_ledger_time_view.py#L271) · [F-07.out](../../../run/workers/04e24ea74f8b461da7df9c8bad2242fb/F-07.out) · 退出 0 |

## 定向测试命令

- F-01 `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_adhoc_readonly_and_write_end_obey_active_stamp_policy`
- F-02 `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_resident_worker_publishes_nonnegative_duration_after_clock_regression`
- F-03 `{python} -m unittest tests.test_m10_rituals.Rituals.test_lifecycle_script_cannot_activate_an_unregistered_drawing`
- F-04 `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_expired_prd_grant_cannot_authorize_at_effective_time`
- F-05 `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_waiver_host_run_uses_effective_utc_day_when_wall_clock_regresses`
- F-06 `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_review_argue_preserves_explicit_empty_at_in_cli_and_api`
- F-07 `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_wake_gate_refusal_leaves_no_preparation_and_same_run_can_retry`

注册门禁与对照证据见 [receipt.md](receipt.md)。正式验收评审交督导接续。
