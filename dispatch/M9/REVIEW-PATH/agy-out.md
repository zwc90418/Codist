root agent idle; waiting up to 2h0m0s for 1 background task(s)
正在运行验收测试并记录到 `dispatch/M9/REVIEW-PATH/run/` 与 `gates.log`，等待完成后整理结果并落盘报告。
已完成 **M9-REVIEW-PATH（修缺口 D-CH7）**，仅改动合同白名单内的三个文件并落盘报告与验收证据（未触碰 `docs/`、`prd/`、`arch/`、`drawings/`、`reviews/`、`ledger/`，未创建 `reviewers.json`，未写 Git/账本、未跑全量套件）。

### 改动汇总

- [review_channel.py](file:///F:/codist/src/codist/review_channel.py#L929-L985)（`1401` 行 ≤ 棘轮 `1415`）：
  - 新增只读函数 `legacy_config_present(root)`，检查 `Path(root)/CONFIG_NAME` 或 `Path(CODIST_HOME)/CONFIG_NAME`（未设时 `Path.home()/".codist"/CONFIG_NAME`）任一存在即为真。
  - `probe()` 在 `type=="code"` 且 `not legacy_config_present(root)` 时通过 `_agents_probe_data` 从 `agents_config.resolve(root, include_legacy=False)` 读取 `review["code"]` 组，并走同一套 1–5 组上限、提示词哈希、退避冷却、串行探针（[default_transport](file:///F:/codist/src/codist/review_channel.py#L509-L524) 对 `_agent_group` 复用 `channel_adapter.probe(group)` / `local`）与全失败 `review.failed` 逻辑；有旧 `reviewers.json` 或非 `code` 类型时行为逐字节不变；`reuse()` 一字未动。
- [review.py](file:///F:/codist/src/codist/review.py#L829-L847)（`2101` 行 ≤ 棘轮 `2102`）：
  - `args.type == "code"` 时按 `review_channel.legacy_config_present(args.root)` 选阶段：旧文件存在仍为 `("reuse", "probe")`，不存在为 `("probe",)`；`L843` 摘要比对加 `"reuse" in channel` 保护。
- [test_review_run_path.py](file:///F:/codist/tests/test_review_run_path.py)（新建，全部离线、隔离 `CODIST_HOME` / `Path.home` / `socket.socket`）：
  - **a**：仅 `agents.json`（覆盖项目层与全局层）→ `review run --type code --task DRW-0001/T01` 退 `0`，`reuse` 未被调用，报告 `input.artifact` 的 `sha256`/`bytes_len` 等于 `code-bundle.json` 实际字节，`input.materials` 含 `task.diff` 的 SHA-256，且过 `review check`。
  - **b**：有 `reviewers.json` → 仍走 `reuse + probe`（二者均被调用 1 次、摘要一致），且 `CODIST_HOME/reviewers.json` 同样触发 `legacy_config_present=True`。
  - **c**：`agents.json` 的 `review` 组与探针结果不一致 / 缺 `read_only` / 缺 `review` 组均被拒（退出 `2`、适配器未调用、无报告落盘）。

### 验收结果

全部证据落盘在 [gates.log](file:///F:/codist/dispatch/M9/REVIEW-PATH/gates.log) 与 [report.md](file:///F:/codist/dispatch/M9/REVIEW-PATH/report.md)（`STATUS: done`）、[receipt.md](file:///F:/codist/dispatch/M9/REVIEW-PATH/receipt.md)：

| 命令 | 结果 | 退出码 |
|---|---|---:|
| `py -X utf8 -m unittest tests.test_review_run_path` | `Ran 3 tests` — `OK` | `0` |
| `py -X utf8 -m unittest tests.test_review_channel tests.test_review_report tests.test_review_lenses` | `Ran 47 tests` — `OK` | `0` |
| `py -X utf8 -m unittest tests.test_review_record tests.test_review_record_gate tests.test_review_policy tests.test_review_gate_roots` | `Ran 64 tests` — `OK` | `0` |
| `py -X utf8 -m unittest tests.test_m6_review tests.test_code_bundle tests.test_submit_review_report` | `Ran 85 tests` — `OK` | `0` |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 无 error（棘轮与层依赖均通过） | `0` |

### 需督导注意的两条事实

1. 仓库中不存在 `tests/test_review.py`（直接传 `tests.test_review` 会报 `ModuleNotFoundError`），已按实际存在的模块运行并补跑 `tests.test_m6_review`、`tests.test_code_bundle`、`tests.test_submit_review_report` 均绿。
2. **全量套件预警（未越权修改）**：[test_agents_config.py](file:///F:/codist/tests/test_agents_config.py#L172) 的 `test_configured_review_limit_blocks_next_run_before_channel` 在无 `reviewers.json`、仅 `.codist/agents.json` 的夹具里硬编码了旧行为断言 `self.assertEqual(channel.call_count, 2)`；按 D-CH7 改为仅跑 `("probe",)` 后该处为 `1 != 2`。该文件不在本任务写白名单内未修改，建议督导在全量验收前将该行更新为 `1`。
