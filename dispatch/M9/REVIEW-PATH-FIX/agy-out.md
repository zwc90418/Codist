已完成 `M9-REVIEW-PATH-FIX`，两项验收测试均 `exit=0`，证据与报告已落盘。

### 改动明细

- 文件：[test_agents_config.py](file:///F:/codist/tests/test_agents_config.py#L172-L173)（`test_configured_review_limit_blocks_next_run_before_channel` 原第 172 行）
  - 将 `self.assertEqual(channel.call_count, 2)` 更新为 `self.assertEqual(channel.call_count, 1)`。
  - 新增断言：`self.assertEqual([call.args[0] for call in channel.call_args_list], ["probe"])`，精确锁定仅调用 `"probe"` 阶段、未调用 `"reuse"`。
  - 用例主题断言（`max_self_review_rounds=2`、第二轮照跑、`--report` 路径绑定、`len(adapter.calls) == 2`、第三轮通道前阻断）全部保持不变。

### 为什么这不是放松断言

- 该用例夹具仅有 `agents.json`、无 `reviewers.json`，按现行 `REVIEW-PATH`（D-CH7）口径 `type=code` 只应跑 `("probe",)`；旧断言 `call_count == 2` 反映的是改造前无条件跑 `("reuse", "probe")` 的历史实现。
- 改后不仅验证调用次数为 `1`，还新增阶段名列表精确等于 `["probe"]` 的强校验，相比原来仅核对计数更具约束力；存在 `reviewers.json` 时仍走 `reuse + probe` 的路径由 `tests/test_review_run_path.py` 与 `test_legacy_layout_readonly_unchanged_after_write` 继续守护。

### 验收与回执

| 项目 | 结果 / 路径 |
|---|---|
| `py -X utf8 -m unittest tests.test_agents_config` | `Ran 6 tests in 0.683s` — `OK`（`exit=0`） |
| `py -X utf8 -m unittest tests.test_review_run_path tests.test_review_channel` | `Ran 37 tests in 1.119s` — `OK`（`exit=0`） |
| 验收证据 | [05-agents-config-delta.out](file:///F:/codist/dispatch/M9/REVIEW-PATH/run/05-agents-config-delta.out) |
| 施工报告（`STATUS: done`） | [report.md](file:///F:/codist/dispatch/M9/REVIEW-PATH-FIX/report.md) |

未触碰 `src/**`，未跑全量套件，未执行 Git 或账本写操作。
