STATUS: done

# M9-REVIEW-PATH-FIX 报告：更新 `tests/test_agents_config.py:172` 通道阶段断言

## 1. 结论

已按当前 `REVIEW-PATH`（D-CH7）口径修复 `tests/test_agents_config.py` 中因无 `reviewers.json` 仅执行 `probe` 阶段而露出的旧断言，并补强阶段名精确校验。两项验收测试均 `exit=0`，证据已落盘至 `dispatch/M9/REVIEW-PATH/run/05-agents-config-delta.out`。

## 2. 改动明细

- **修改文件**：`tests/test_agents_config.py`（仅此 1 个测试文件，未触碰 `src/**`）
- **改动位置**：`AgentsConfig.test_configured_review_limit_blocks_next_run_before_channel`，原第 **172** 行（改后第 **172–173** 行）
- **改动前后**：
  - 改前（`L172`）：
    ```python
    self.assertEqual(channel.call_count, 2)
    ```
  - 改后（`L172-L173`）：
    ```python
    self.assertEqual(channel.call_count, 1)
    self.assertEqual([call.args[0] for call in channel.call_args_list], ["probe"])
    ```
- **新增的额外断言**：`self.assertEqual([call.args[0] for call in channel.call_args_list], ["probe"])`，精确校验 `review._invoke_channel` 在第二轮仅以 `"probe"` 阶段被调用一次，证明 `"reuse"` 确实未被调用。
- **未改动部分**：该用例主题断言全部保持原样未放松——`max_self_review_rounds=2`、第二轮正常执行并落盘到 `--report` 指定路径（`reviews/RV-delta.json`）、findings 一致、`len(adapter.calls) == 2`，以及第三轮在触达通道前被 `E_FIELD_OUT_OF_RANGE: /self_review_round: max_rounds_reached` 阻断且文件系统无副作用。

## 3. 为什么这不是放松断言

1. **对齐现行契约而非迁就错误**：`REVIEW-PATH`（D-CH7）已将 `codist.review run --type code` 的通道阶段明确收敛为「无 `reviewers.json`、仅有 `agents.json` 时只跑 `("probe",)`；存在旧 `reviewers.json` 时仍跑 `("reuse", "probe")`」。`test_configured_review_limit_blocks_next_run_before_channel` 构造的是仅有 `home/agents.json` 与 `.codist/agents.json`、不存在 `reviewers.json` 的仓库，旧断言 `call_count == 2` 绑定的是改造前无条件调用 `("reuse", "probe")` 的历史实现，而非正确不变量。
2. **语义约束实际变强而非变弱**：原断言只检查调用次数为 `2`，不校验实际调用了哪些阶段；改后除校验次数为 `1` 外，新增 `[call.args[0] for call in channel.call_args_list] == ["probe"]`，直接锁定「必须且只能调用 `probe`，绝不能误调 `reuse` 或其他阶段」，杜绝仅改数字掩盖行为漂移的可能。
3. **跨用例覆盖完整**：有 `reviewers.json` 仍跑 `reuse + probe` 的路径仍由 `tests/test_review_run_path.py`（例 b）与 `tests/test_agents_config.py::test_legacy_layout_readonly_unchanged_after_write` 持续守护；本用例核心主题（自审轮次上限与通道前阻断）一条未改。

## 4. 验收结果

证据文件：`dispatch/M9/REVIEW-PATH/run/05-agents-config-delta.out`

| # | 命令 | 结果 | 退出码 |
|---|---|---|---:|
| 1 | `py -X utf8 -m unittest tests.test_agents_config` | `Ran 6 tests in 0.683s` — `OK` | `0` |
| 2 | `py -X utf8 -m unittest tests.test_review_run_path tests.test_review_channel` | `Ran 37 tests in 1.119s` — `OK` | `0` |

## 5. 纪律核对

- 写范围：仅修改 `tests/test_agents_config.py`，并写入验收输出 `dispatch/M9/REVIEW-PATH/run/05-agents-config-delta.out` 与本报告 `dispatch/M9/REVIEW-PATH-FIX/report.md`。
- 未触碰 `src/**`，未跑全量测试套件，未执行 Git 写操作，未写账本。
