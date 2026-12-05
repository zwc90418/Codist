# DRW-0022/T02 任务收据：切片摘要、订阅集与真实历史回填（REQ-154，AC-180）

**结论**：已完成并提交（`2f0fba7` + `e672b80`，与 T03 及 GREEN1 回归收口合并）；`gpt-6.2-astra` 终轮复审 `P0=0 P1=0 P2=0 P3=0`（pass）；全量 3,423 tests OK。

## 1. 任务目标

- 新建 `src/codist/slice_digest.py`（domain，≤ 350 行），提供全仓上游 pin 等价判定唯一入口 `verify_upstream_pin(kind, pinned_block, latest_block, subscription)` 与唯一 PRD diff 实现（迁出 `prd_revision.py` 相关函数并留再导出）；
- 写死四类消费方订阅集（图纸、ARCH、PRD、里程碑），禁止用评审报告 `coverage` 代替；修复 `out_of_scope` 与未引用 `glossary` 词条对全量 REQ 的污染；
- 接入 `review_checks._check_pins`、`drawing_arch_pin._stale_applies`、`arch_evidence.check_prd_pin`（已注册 ARCH 切片等价报 `W_ARCH_PRD_BEHIND_CLEAN`，不等价报 `E_ARCH_PRD_NOT_LATEST`；未注册候选仍走 `arch_schema.check_prd`）；
- 对真实历史 `PRD-0001.rev1..34` 与 `ARCH-0001.rev3..25` 全部相邻对脚本实算回填 `tests/fixtures/slice-digest/history-golden.json`，并对现存 `reviews/*.review.json` 只读回归。

## 2. 交付文件

- 新增：`src/codist/slice_digest.py`（350 行）、`tests/test_slice_digest.py`（1,442 行）、`tests/test_slice_digest_backfill.py`（258 行）、`tests/fixtures/slice-digest/history-golden.json`（1,328 行）；
- 修改：`src/codist/prd_revision.py`（净增 ≤ 0）、`src/codist/review_checks.py`（1,831 → 1,825，净增 -6）、`src/codist/arch_evidence.py`、`src/codist/drawing_arch_pin.py`（715 → 713，净增 -2）；
- 回归同步（GREEN1）：`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_skill_tutorial_matches_tool.py`、`tests/test_m6_review.py`、`tests/test_prd_revision_impact.py` 等夹具与事实同步（见 `dispatch/M7B/GREEN1/report.md`）；
- 证据目录：`dispatch/M7B/T2/`、`dispatch/M7B/T2-FIX*`、`dispatch/M7B/T2FIX6-T3FIX4/`、`dispatch/M7B/GREEN1/`。

## 3. 验收命令与退出码

| 命令 | 退出码 | 结果与证据 |
|---|---:|---|
| `{python} -m unittest tests.test_slice_digest tests.test_slice_digest_backfill tests.test_impact_cone -v` | 0 | 24/24 OK（`dispatch/M7B/GREEN1/t2-t3.out`） |
| `{python} -m codist.arch check arch/ARCH-0001.md` | 0 | 通过，零 `E_ARCH_RATCHET_GROWTH`（`dispatch/M7B/GREEN1/arch.out`） |
| `{python} -m unittest tests.test_code_capability_trace` | 0 | 18/18 OK（`dispatch/M7B/T2FIX6-T3FIX4/report.md`） |
| `{python} -m unittest discover -s tests -t .`（GREEN1 + 督导收口提交 `2f0fba7`） | 0 | 3,423 tests OK，3 skipped（`dispatch/M7B/GREEN1/full-suite-green.out`） |

## 4. 评审轮次与结论

| 轮次 | 模型 | 结论 | 证据路径 |
|---|---|---|---|
| r1–r5 | `gpt-6.2-astra` | 迭代修复跨图多跳、入口结构验行、未知 schema、投影 `json_hash` 绑定等 P1/P2 | `dispatch/M7B/T2/review/codex-r1.md`、`dispatch/M7B/T2-FIX3/review/codex-r2.md`、`dispatch/M7B/T2-FIX4/review/codex-r3..r4.md`、`dispatch/M7B/T2-FIX5/review/codex-r5.md` |
| 终轮（T2FIX6-T3FIX4 r1） | `gpt-6.2-astra` | **pass（P0=0 / P1=0 / P2=0 / P3=0）** | `dispatch/M7B/T2FIX6-T3FIX4/review/codex-r1.md` |

## 5. 提交哈希

- 主提交：`2f0fba7`（`M7B T2+T3：切片摘要与影响锥 + 全量回归收口（astra P0/P1/P2=0；3423 tests OK）`）
- 补全提交：`e672b80`（`M7B T2+T3 补：遗漏的测试/设计稿/图纸快照与施工记录`）

## 6. 已知限制

- `layers` 依赖图作为全仓方向契约按整体纳入 ARCH 切片（按组件可达层切片顺延 M8，见设计 §5）；
- 里程碑 pin 受限于账本只存 `plan_digest` 且 `milestones.py` 零余量，采用 `(revision, plan_digest)` 严格相等，计划切片顺延 M8；
- `slice_digest.py` 仍标 `planned`，待督导在 T6 转正 ARCH rev28。
