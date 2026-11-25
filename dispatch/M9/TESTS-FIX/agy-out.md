正在运行四条验收命令并将原始输出落盘到 `dispatch/M9/TESTS-FIX/run/` 与 `gates.log`，待执行完成后整理回执报告。
**结论：已完成（`STATUS: done`）**。仅修改 `tests/` 下三个目标文件，F1/F2/F3 三条失败全部修复，四条验收命令全部 `exit=0`，未触碰 `src/`、宿主 `~/.codist/agents.json`、Git 或账本。

### 修改清单

| # | 文件 | 改动 |
|---|---|---|
| F1 | [test_review_debt.py](file:///F:/codist/tests/test_review_debt.py#L55-L78) | `len(rows)` 硬编码期望 `34 → 35`；`outstanding(ROOT)` 末尾按实测顺序补 `("ARCH-0001", 35, "placeholder")`；注释追加 rev35 来源（M9a：`supervisor` / `supervisor_config` 转 `existing`）。 |
| F2 | [test_review_debt_retro.py](file:///F:/codist/tests/test_review_debt_retro.py#L1101-L1110) | `outstanding(ROOT)` ID 期望列表末尾补 `"ARCH-0001"`（8 → 9 项）；注释写明「ARCH-0001 rev35（M9a：两个 supervisor 模块转正）」。 |
| F3 | [test_review_lenses.py](file:///F:/codist/tests/test_review_lenses.py#L21-L26) | 在 `ReviewLenses.setUp` 中创建隔离临时目录并注入 `CODIST_HOME`，同时 patch `Path.home` 抛 `AssertionError("real home accessed")`（参照 [test_agents_config.py](file:///F:/codist/tests/test_agents_config.py#L20-L26)）。 |

### F3 隔离说明与未放宽断言说明

- **根因与隔离**：`test_baseline_rejects_each_missing_lens` 在 [L270-L273](file:///F:/codist/tests/test_review_lenses.py#L270-L273) 将临时项目 `.codist/agents.json` 写成仅含 `defaults.review.read_only`（无项目级 `review` 段）以测旧版 `reviewers.json` 回落；此前未隔离 `CODIST_HOME`，导致开发机真实 `~/.codist/agents.json` 的 `review` 段泄入夹具并与假探针冲突。现由 `CODIST_HOME` 指向空临时目录 + `Path.home` 硬阻断彻底隔离（所有调用均显式传 `--root`，不走祖先目录探测）。
- **未放宽断言**：F1/F2 保留硬编码精确 `assertEqual` 顺序与数量；F3 原有断言一条未改、未删，且新增了 `Path.home` 不可访问的严格约束。

### 验收与回执

- [report.md](file:///F:/codist/dispatch/M9/TESTS-FIX/report.md)（`STATUS: done`）、[receipt.md](file:///F:/codist/dispatch/M9/TESTS-FIX/receipt.md)、[gates.log](file:///F:/codist/dispatch/M9/TESTS-FIX/gates.log)
- 四条验收全部 `exit=0`：
  1. `tests.test_review_debt tests.test_review_debt_retro tests.test_review_lenses`：58 tests OK（[01-unittest-f1-f2-f3.out](file:///F:/codist/dispatch/M9/TESTS-FIX/run/01-unittest-f1-f2-f3.out)）
  2. `tests.test_agents_config`：6 tests OK（[02-unittest-agents-config.out](file:///F:/codist/dispatch/M9/TESTS-FIX/run/02-unittest-agents-config.out)）
  3. `tests.test_review_record tests.test_review_record_gate tests.test_review_policy`：59 tests OK（[03-unittest-review-record-policy.out](file:///F:/codist/dispatch/M9/TESTS-FIX/run/03-unittest-review-record-policy.out)）
  4. `py -X utf8 -m codist.review_debt check`：35 条、未清 9 条（[04-review-debt-check.out](file:///F:/codist/dispatch/M9/TESTS-FIX/run/04-review-debt-check.out)）
