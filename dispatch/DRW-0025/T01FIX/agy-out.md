**结论：`STATUS: blocked`（`PROPOSE: repair`）—— Part B 已修绿，Part A 卡在 `existing → planned` 静态顶层导入冲突，已落 [blocked.md](file:///F:/codist/dispatch/DRW-0025/T01FIX/blocked.md) 并停手等待督导裁决。**

### 进展与证据

| 项 | 状态 | 说明与收据 |
|---|---|---|
| Part B：[test_agents_config.py](file:///F:/codist/tests/test_agents_config.py#L305-L343) | **已修绿（6/6 OK）** | 在 `test_config_cli_resolves_current_to_project_root_from_other_cwd` 中隔离临时沙箱之上的宿主机祖先 `.git`/`.codist` 探测，原断言一字未改；收据见 [01-test-agents-config.out](file:///F:/codist/dispatch/DRW-0025/T01FIX/run/01-test-agents-config.out) |
| Part A：`MilestoneCheckOnCopyTest` 副本剔除 | **阻塞** | 按 ARCH rev34 + 未收口里程碑 `M9` 推导剔除副本内 `supervisor.py` / `supervisor_config.py` 后，`arch_model.check_completeness` 清零（`[]`），但 M6 证据执行 `codist.ledger` / `codist.review` 时立刻报 `ImportError`；收据见 [02-m6-prune-blocker.out](file:///F:/codist/dispatch/DRW-0025/T01FIX/run/02-m6-prune-blocker.out) |
| 禁区核对 | **零改动** | 未碰 `src/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、Git；未创建 `report.md` |

### 卡点详情（对象 + 规则）

- **卡在对象**：[agents_config.py](file:///F:/codist/src/codist/agents_config.py#L17)（ARCH rev34 `status: "existing"`）在模块顶层无条件 `from . import ..., supervisor_config, ...`，且 [ledger.py](file:///F:/codist/src/codist/ledger.py#L9) 与 [review.py](file:///F:/codist/src/codist/review.py#L22) 顶层导入 `agents_config`；而 [closure.py](file:///F:/codist/src/codist/closure.py#L615) 将证据子进程 `PYTHONPATH` 设为 `<copy>/src`。
- **卡在规则**：在“不改 `src/` / `arch/` + 删除副本 `src/codist/supervisor_config.py` + 保留 `code == 0` / `gaps == []` 全部硬断言”三者同时约束下，M6 证据命令无法避免 `ImportError: cannot import name 'supervisor_config' from 'codist'`。

### 运维提醒（`~/.codist/agents.json`）

- 复核 Part B 失败时定位到原未修用例在 Windows 上存在 `%TEMP% ⊂ $HOME` 泄漏：`project_root("current", None)` 沿 `start.parents` 越出临时目录命中真实 `~/.codist`，原未修用例运行时曾向真实 `~/.codist/agents.json` 写入 `{"max_self_review_rounds":5}\n`（29 字节）。
- 本轮遵守硬规矩 #3 **未触碰 `~/.codist/agents.json`**（修复后复跑前后时间戳与大小均不变，见 [01-test-agents-config.out](file:///F:/codist/dispatch/DRW-0025/T01FIX/run/01-test-agents-config.out)）；请操作员复核并恢复真实的 `~/.codist/agents.json`。

### 可执行的下一步（请督导拍板）

1. **方案 A（推荐）**：按 M7/M8 惯例（如 ARCH rev30）升一版 ARCH（rev35），将已落盘且被 `existing` 模块强依赖的 `supervisor` / `supervisor_config` 转正为 `existing`，`MilestoneCheckOnCopyTest` 在未删文件的真实副本上直接通过。
2. **方案 B**：扩展 `write=` 授权改 [agents_config.py](file:///F:/codist/src/codist/agents_config.py)，把 `supervisor_config` 改为缺失时可回退的延迟/可选导入，再配合 `tests/closure_copy_support.py` 删副本 `planned` 模块与反向证明。
3. **方案 C**：扩展 `write=` 授权调整 [closure.py](file:///F:/codist/src/codist/closure.py) 对已收口历史里程碑复跑时的 `check_completeness` 门禁口径。
