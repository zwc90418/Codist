# DRW-0022/T05 任务收据：全码 AST 扫描、三分类与跃迁证明及六处 AC 收紧实证（REQ-155，AC-181）

**结论**：已完成并提交（`1aaad43` + `23b9ea3` 评审入口固定化 + `065da6a` 督导全量验收）；`gpt-6.2-astra` r3 `P0=0 P1=0 P2=0 P3=0`（pass）；定向 26/26 全绿，全量 3,454 tests 仅剩允许的 M6 已知红。

## 1. 任务目标

- 实现测试侧 AST 全码扫描（`tests/gate_remedies.py:scan_emitted_codes`，覆盖独立码字面量与非文档串/f-string 首段 `CODE:` 前缀）及三分类冻结（`STATE_GATES`、`CORRUPT_ENV`、`tests/fixtures/emitted-codes.json` 的 `EDIT_CANDIDATE`），断言扫描全集等于三类并集且两两不相交；
- 构建九个场景族（F1–F9）在隔离根中真实触发并经真实 CLI 序列解除全部 22 条可执行 `STATE_GATES`（及 8 条 `BLOCK_*` 人工裁决可执行命令、4 条 `CORRUPT_ENV`），全程账本 `operator.override` 计数为 0；
- 在隔离根中实证 `docs/TODO.md` 六处 AC 收紧（AC-08 / AC-48 / AC-69 / AC-70 / AC-81 / AC-111）：升版收紧 → 已收口老图不追溯豁免 → `align` 落实现 → 收口全绿（含 `closure.py` 统计 `counts.command_substitutions`）。

## 2. 交付文件

- 新增：`tests/gate_remedies.py`（700 行）、`tests/fixtures/emitted-codes.json`（369 行，363 码）、`tests/test_gate_liveness.py`（2,295 行）、`tests/test_six_ac_tightening_e2e.py`（933 行）；
- 最小生产改动：`src/codist/closure.py`（1,439 → 1,436，净增 -3，新增 `counts.command_substitutions`）；
- 证据产物：`dispatch/M7B/T5/liveness-summary.json`（419 = 30 + 26 + 363）、`dispatch/M7B/T5/liveness-report.json`、`dispatch/M7B/T5/full-suite.out`、`dispatch/M7B/T5-FIX1/report.md`、`dispatch/M7B/T5-FIX1/verify-full-suite.out`；
- 评审工具固定化（`23b9ea3`）：`scripts/review.py`、`dispatch/M7B/T5-PROBE/`。

## 3. 验收命令与退出码

| 命令 | 退出码 | 结果与证据 |
|---|---:|---|
| `{python} -m unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace -v` | 0 | 26 tests OK，68.7s（`dispatch/M7B/T5-FIX1/v-targeted.out`） |
| `{python} -m codist.arch check arch/ARCH-0001.md` | 0 | 通过，`closure.py` 1,436/1,440（`dispatch/M7B/T5-FIX1/v-arch.out`） |
| `{python} -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` | 0 | 通过（`dispatch/M7B/T5-FIX1/v-cone.out`） |
| `{python} -m codist.portability check --all` | 0 | 清理 0 处，冻结 74 处（`dispatch/M7B/T5-FIX1/v-port.out`） |
| `{python} -m unittest discover -s tests -t .`（督导独立全量复跑） | 1（允许） | 3,454 tests（3,450 OK + 3 skipped + 1 允许的 M6 已知红 `E_ARCH_MODULE_UNMAPPED: src/codist/alignment.py`；`dispatch/M7B/T5-FIX1/verify-full-suite.out`） |

## 4. 评审轮次与结论

| 轮次 | 模型 | 结论 | 证据路径 |
|---|---|---|---|
| r1 | `gpt-6.2-astra` | fail（P0=0 / P1=9 / P2=1 / P3=0） | `dispatch/M7B/T5/review/codex-r1.md` |
| r2 | `gpt-6.2-astra` | fail（P0=0 / P1=3 / P2=1 / P3=0） | `dispatch/M7B/T5/review/codex-r2.md` |
| r3 | `gpt-6.2-astra` | **pass（P0=0 / P1=0 / P2=0 / P3=0）** | `dispatch/M7B/T5/review/codex-r3.md` |

## 5. 提交哈希

- 本任务主体：`1aaad43`（`M7B T5：全码 AST 扫描、三分类与九族跃迁证明（astra r3 P0=0 P1=0）`）
- 评审入口与记录：`23b9ea3`（`评审入口固定化：scripts/review.py + 假死诊断留证；T5 派工/回执与验收证据`）
- 督导全量验收：`065da6a`（`M7B T5 验收：督导全量复跑 3454 tests（唯一失败为允许的 M6 已知红）`）

## 6. 已知限制

- `src/codist/drawing_checks.py:1948` 的 `REOPEN_TASK_KINDS = frozenset({"repair", "fix-only"})` 当前不允许已 `drawing.closed` 的老图重开后原地加 `kind: "align"` 任务（留 M8 统筹 `drawing_checks`/`ownership`/`alignment`）；
- 全量套件唯一剩余失败（`alignment.py` 仍 `planned`）与不带 `--pair` 的 `impact_cone check` 退 2（历史 `rev35__rev26` 记录）均归 T6 督导侧处理。
