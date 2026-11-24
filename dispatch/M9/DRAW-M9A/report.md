STATUS: done

# M9A-DRAW 施工报告：`drawings/DRW-0025.md`（M9a 图纸草稿，未注册）

## 1. 结论摘要

已完成 M9a 运行时地基图纸草稿 `drawings/DRW-0025.md`（`codist/drawing@7`、`DRW-0025` rev1、未注册、无 `confirmation`），`drawing_hash = 25956827e21c98a181439002964e879ad30750c90ffa28306bf8abf8b272c4d0`。

- **任务总数**：`6` 个（`T01`–`T06`），覆盖 ARCH rev33 的 7 个 M9a `planned` 模块（`supervisor`、`supervisor_config`、`supervisor_loop`、`supervisor_reconcile`、`supervisor_queue`、`supervisor_wake`、`supervisor_budget`）；余下 6 条 M9b 能力（简报、preview、代决权/四禁区、阶梯熔断、租约交接、临时任务）严格未写进本图。
- **图纸本体自检结果**：`codist.drawing check --stage list` 中 **0 个图纸本体 block 级 finding**（schema/键名/PRD 与 ARCH pin/层依赖方向/入口与接线可达/红绿步与机器断言/REQ 与 AC 全部 12 个 case 覆盖/禁写集/任务 DAG 全部通过）。

## 2. 任务与 REQ / AC 绑定表（6 任务）

| 任务 | 依赖 | 主要落地模块（`src/codist/`） | 承接 REQ | 承接 AC | 入口与接线 |
|---|---|---|---|---|---|
| `T01` | — | `supervisor.py`（cli）、`supervisor_config.py`（domain）；薄改 `agents_config.py`（≤400 行等量替换）、`config.py`、`codes.py`、`docs/DRAWING-CODES.md` | `REQ-176`（配置面）、`REQ-172`（CLI 面） | `AC-202`（本任务证 `c1`，`c2`/`c3` 下游 T06 收口） | `EP-01`/`W-01`、`EP-02`/`W-02` |
| `T02` | `T01` | `supervisor_loop.py`（service）；接入 `supervisor.py`（`run`/`logs`） | `REQ-172` | `AC-198`（本任务证 `c1` 与空转/心跳/日志轮转，`c2`/`c3` 下游 T03 收口） | `EP-03`/`W-03` |
| `T03` | `T02` | `supervisor_reconcile.py`（domain）；接入 `supervisor_loop.py` 冷启动首轮 | `REQ-172` | `AC-198`（全量收口 `c1`/`c2`/`c3`） | `EP-04`/`W-04` |
| `T04` | `T01` | `supervisor_queue.py`（domain）；接入 `supervisor.py`（`queue add\|drop\|list`） | `REQ-173` | `AC-199`（`c1`/`c2`/`c3`） | `EP-05`/`W-05` |
| `T05` | `T01`, `T02` | `supervisor_wake.py`（service）；接入 `supervisor.py`（`wait`）与 `supervisor_loop.py` tick | `REQ-174` | `AC-200`（`c1`/`c2`/`c3`） | `EP-06`/`W-06` |
| `T06` | `T01` | `supervisor_budget.py`（domain）；接入 `supervisor.py`（`intervene`） | `REQ-176` | `AC-202`（全量收口 `c1`/`c2`/`c3`） | `EP-07`/`W-07` |

## 3. 验收门禁结果（`--stage list`）

- 命令：`py -X utf8 -m codist.drawing check --stage list drawings/DRW-0025.md --json`
- **Exit code**：`2`
- 原始输出文件：`dispatch/M9/DRAW-M9A/run/01-drawing-check-list.out`（`sha256=a0a3111e1dc2d994a47d3b4f669dfe4edddbcbcff8c27ae6d1c9758736baad93`，已由工具写入 `dispatch/M9/DRAW-M9A/gates.log`）

### Finding 代码清单（共 7 条：3 block 均为外部前置产物、0 图纸本体 block、4 warn）

| # | Code | Severity | Path | 归属与说明 |
|---|---|---|---|---|
| 1 | `E_DRY_RUN_MISSING` | `block` | `dispatch\DRW-0025\dry-run.md` | **预期**：干跑记录由督导随后补齐并绑定 `drawing_hash` |
| 2 | `E_DECISION_MISSING` | `block` | `/prd` | **外部前置（禁写 `reviews/`）**：`PRD-0001` rev39 当前仅有 `reviews/PRD-0001.rev39.placeholder.json`，尚无独立评审报告 `reviews/PRD-0001.rev39.review.json`；需督导/评审通道补齐，本轮严禁触碰 `reviews/` |
| 3 | `E_PLACEHOLDER_MISSING` | `block` | `/` | **外部前置（禁写 `reviews/`）**：`reviews/DRW-0025.rev1.placeholder.json` 或 `reviews/DRW-0025.rev1.review.json` 尚未由督导/评审通道落盘；本轮严禁触碰 `reviews/` |
| 4 | `W_ARTIFACT_UNUSED_EXEMPT` | `warn` | `/tasks/2/deliverables/0/not_consumed` | 合法豁免：`supervisor_reconcile` 由同任务接线的 `supervisor_loop` 冷启动单向调用 |
| 5 | `W_ARTIFACT_UNUSED_EXEMPT` | `warn` | `/tasks/3/deliverables/0/not_consumed` | 合法豁免：`supervisor_queue` 由同任务接线的 `supervisor.py` 与 M9b 调度消费 |
| 6 | `W_ARTIFACT_UNUSED_EXEMPT` | `warn` | `/tasks/4/deliverables/0/not_consumed` | 合法豁免：`supervisor_wake` 由同任务接线的 `supervisor.py` 与 `supervisor_loop` tick 消费 |
| 7 | `W_ARTIFACT_UNUSED_EXEMPT` | `warn` | `/tasks/5/deliverables/0/not_consumed` | 合法豁免：`supervisor_budget` 由同任务接线的 `supervisor.py` 与 M9b 简报/循环消费 |

> 说明：本轮施工前已清除全部图纸本体 block（`title` 长度超 80、3 条测试交付物 `E_LAYER_VIOLATION` 改挂 `EP-03/05/06.consumes`、T01 `EP-01` 从 `--help` 升级为 `check-config --json` 消 `E_MACHINE_RUN_NOT_ASSERTING`）。剩余 3 条 block 全部落在督导/评审侧外部文件（`dispatch/DRW-0025/dry-run.md` 与 `reviews/**`），图纸本体无任何结构、语义、层向或覆盖阻断。

## 4. 禁区核对与 `git status --porcelain`

- 未触碰：`prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`src/`、`tests/`、`.git`、`dispatch/M9/DRAW-M9A/prompt.md`、`dispatch/DRW-0025/dry-run.md`。
- 未运行 `--stage full`、全量测试套件或 `codex exec`；未执行任何 Git 写操作。

```text
 M dispatch/M9/SUPERVISOR-STATE.md
?? dispatch/C10-A1/
?? dispatch/C10-ARCH22/
?? dispatch/C10-ARCH23/
?? dispatch/C10-B1/
?? dispatch/C10-D4/
?? dispatch/C10-D5/
?? dispatch/C10-DESIGN/
?? dispatch/C10-KICKOFF/
?? dispatch/C10-M7/ARCH-0001.rev24.baseline.json
?? dispatch/C10-M7/ARCH-0001.rev24.draft.md
?? dispatch/C10-M7/DRW-0021-T01/
?? dispatch/C10-M7/DRW-0021-task-specs.txt
?? dispatch/C10-M7/DRW-0021/
?? dispatch/C10-M7/T02/
?? dispatch/C10-M7/T03/
?? dispatch/C10-M7/T04/
?? dispatch/C10-M7/T05/
?? dispatch/C10-M7/T06/
?? dispatch/C10-M7/apply_rev24.py
?? dispatch/C10-M7/build_rev24.py
?? dispatch/C10-M7/codex-review-rev24.md
?? dispatch/C10-M7/codex-review-rev24b.md
?? dispatch/C10-M7/full-suite-final.out
?? dispatch/C10-M7/full-suite-final2.out
?? dispatch/C10-M7/full-suite-final3.out
?? dispatch/C10-M7/group_failures.py
?? dispatch/C10-M7/make_review_rev24.py
?? dispatch/C10-M7/rev24-meta.json
?? dispatch/C10-M7/review-task-rev24.md
?? dispatch/C10-M7/review-task-rev24b.md
?? dispatch/DRW-0019/T03/run/inspect_arch.py
?? dispatch/DRW-0019/T03/run/inspect_parsers.py
?? dispatch/DRW-0019/T03/run/list_cli.py
?? dispatch/DRW-0019/T03/run/list_codes.py
?? dispatch/DRW-0019/T03/run/make_fixtures.py
?? dispatch/DRW-0019/T03/run/new_surface_block.py.txt
?? dispatch/DRW-0019/T03/run/patch_lexer.py
?? dispatch/DRW-0019/T03/run/patch_lexer10.py
?? dispatch/DRW-0019/T03/run/patch_lexer11.py
?? dispatch/DRW-0019/T03/run/patch_lexer12.py
?? dispatch/DRW-0019/T03/run/patch_lexer2.py
?? dispatch/DRW-0019/T03/run/patch_lexer3.py
?? dispatch/DRW-0019/T03/run/patch_lexer4.py
?? dispatch/DRW-0019/T03/run/patch_lexer5.py
?? dispatch/DRW-0019/T03/run/patch_lexer6.py
?? dispatch/DRW-0019/T03/run/patch_lexer7.py
?? dispatch/DRW-0019/T03/run/patch_lexer8.py
?? dispatch/DRW-0019/T03/run/patch_lexer9.py
?? dispatch/DRW-0019/T03/run/patch_real_parser.py
?? dispatch/DRW-0019/T03/run/patch_real_parser2.py
?? dispatch/DRW-0019/T03/run/patch_surface.py
?? dispatch/DRW-0019/T03/run/patch_surface10.py
?? dispatch/DRW-0019/T03/run/patch_surface2.py
?? dispatch/DRW-0019/T03/run/patch_surface3.py
?? dispatch/DRW-0019/T03/run/patch_surface4.py
?? dispatch/DRW-0019/T03/run/patch_surface5.py
?? dispatch/DRW-0019/T03/run/patch_surface6.py
?? dispatch/DRW-0019/T03/run/patch_surface7.py
?? dispatch/DRW-0019/T03/run/patch_surface8.py
?? dispatch/DRW-0019/T03/run/patch_surface9.py
?? dispatch/DRW-0019/T03/run/patch_tests.py
?? dispatch/DRW-0019/T03/run/patch_tests2.py
?? dispatch/DRW-0019/T03/run/patch_tests3.py
?? dispatch/DRW-0019/T03/run/probe_real_parser.py
?? dispatch/DRW-0019/T03/run/probe_surface.py
?? dispatch/DRW-0019/T03/run/receipt_facts.py
?? dispatch/DRW-0019/T03/run/run_gates.py
?? dispatch/DRW-0019/T03/run/run_steps.py
?? dispatch/DRW-0023/T07/r2-red.out
?? dispatch/DRW-0023/T07/r2-targeted.out
?? dispatch/DRW-0023/T07/r2-worker-final.out
?? dispatch/DRW-0023/T07/review-task-r2.md
?? dispatch/FIX-REVIEW-ENTRY/run/08-full-suite.out
?? dispatch/FIX-REVIEW-ENTRY/run/11-full-suite-final.out
?? dispatch/FIX-SIG-MERGE/run/08-full-suite.out
?? dispatch/M8/ac-shape.txt
?? dispatch/M8/amend-rev10.out
?? dispatch/M8/close-drw0023.out
?? dispatch/M8/commit-msg.txt
?? dispatch/M8/commit-msg2.txt
?? dispatch/M8/commit-msg3.txt
?? dispatch/M8/commit-msg4.txt
?? dispatch/M8/commit-msg5.txt
?? dispatch/M8/failures.txt
?? dispatch/M8/failures2.txt
?? dispatch/M8/full-suite-1.out
?? dispatch/M8/full-suite-2.out
?? dispatch/M8/g12.out
?? dispatch/M8/g12b.out
?? dispatch/M8/head-fails.txt
?? dispatch/M8/m8b-cases.txt
?? dispatch/M8/m8b-reqs.txt
?? dispatch/M8/suite2-fails.txt
?? dispatch/M8/t-channel.out
?? dispatch/M8/t-fail-a.out
?? dispatch/M8/t-fail-b.out
?? dispatch/M8/t-head-realrepo.out
?? dispatch/M8/tests-head-taskstate.out
?? dispatch/M8/tests-m8a-2.out
?? dispatch/M8/tests-m8a.out
?? dispatch/M8/tests-plan.out
?? dispatch/M8/v-arch.out
?? dispatch/M8/v-next-preflight.json
?? dispatch/M8/v-seg.out
?? dispatch/M8/v-segref.out
?? dispatch/M8/v-t01a.out
?? dispatch/M8/v-t01b.out
?? dispatch/M8/v-t01c.out
?? dispatch/M8/v-targeted.out
?? dispatch/M8/v-worker-help.out
?? dispatch/M8/v-worker.out
?? dispatch/M9/DRAW-M9A/
?? dispatch/M9/commit-msg-d1r06.txt
?? dispatch/M9/ops-log-36.md
?? drawings/DRW-0025.md
?? prd/PRD-0001.rev39.json
```
