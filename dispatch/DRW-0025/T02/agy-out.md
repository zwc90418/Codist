**结论**：`DRW-0025/T02` 已核对前置（`codist.next --json` 返回 `DRW-0025/T02`），因发现**必红的写集外既有测试冲突**，按硬规矩 1「只申请不自裁」落盘 [blocked.md](file:///F:/codist/dispatch/DRW-0025/T02/blocked.md)（`STATUS: blocked`，`PROPOSE: repair`）并停手等待裁定；未改动任何仓库源码/测试/文档，未创建 `report.md`，未写 Git/账本。

### 阻塞点与规则

| # | 对象 | 触发规则 / 冲突事实 | 建议处置 |
|---|---|---|---|
| 1（硬阻塞） | [test_supervisor_budget.py](file:///F:/codist/tests/test_supervisor_budget.py#L255-L263) | T01 的 `SupervisorCli.test_unknown_subcommand_rejected` 断言 `("run", "logs", "queue", "wait", "intervene")` 全部返回 `code=2` 且 stderr 含 `"not implemented"`。T02 实现 `run`/`logs` 后，该用例会在必跑定向回归 `05-targeted.out` 必红，而该文件不在本轮 3 文件写集内（[prompt.md](file:///F:/codist/dispatch/DRW-0025/T02/prompt.md#L17-L23)）。 | 授权定向将 L255 收缩为 `("queue", "wait", "intervene")`，其余断言不动。 |
| 2（提前并请裁定） | [capability-baseline.json](file:///F:/codist/docs/capability-baseline.json#L1804-L1830)、[test_code_capability_trace.py](file:///F:/codist/tests/test_code_capability_trace.py#L47)、[test_capability_claim_binding.py](file:///F:/codist/tests/test_capability_claim_binding.py#L59-L60) | [checklist.py](file:///F:/codist/src/codist/checklist.py#L389-L400) 按 AST 枚举 `supervisor.py` 的 `add_parser` 与 `add_argument("--...")`。T02 为 `logs` 新增 `--tail/--since/--level`（及 `run` 若加 `--max-ticks`）会增能力条目，督导侧全量套件将命中这两条冻结基线测试。 | 请明确：**选项 A**（本轮不碰基线，留督导/收口批）或 **选项 B**（授权本轮同步追加并指定 `claimed_by` 与是否暴露 `--max-ticks`）。 |

### 下一步

请督导对 [blocked.md](file:///F:/codist/dispatch/DRW-0025/T02/blocked.md) 给出裁定（必须项：是否授权改 `tests/test_supervisor_budget.py:255`；可选项：能力基线口径）。收到裁定后立即从 `C-01` 真红开工交付。
