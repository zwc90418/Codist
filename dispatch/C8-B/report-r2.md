STATUS: done

# C8-B r2 回执

#6、#7 已迁移。两条旧边均从 AST 扫描结果消失，允许清单相对本轮起点仅删对应两行。ARCH 正文 diff 为零。

## 依赖与行数

| `git grep -n` | 迁移前 | 迁移后 |
|---|---|---|
| `'from \.drawing import' -- src/codist` | `src/codist/drawing_audit.py:28` | 无匹配，exit 1 |
| `'ledger_store' -- src/codist/plan_model.py` | 第 12 行导入、第 47 行调用 | 无匹配，exit 1 |

- `drawing_inputs.py`（390 行）导出 `load_checker`、`load_milestone_ranks`、`load_referenced_drawings`、`load_registered_entrypoints`、`HISTORICAL_DRAWINGS` 和 `MAX_REFERENCED_VIEWS`。四个装载器的函数体 AST 逐项一致。CLI 和体检的导入对象通过 `is` 校验。`load_checker` 用结构化类型描述 `module` 和 `attr`，使 IO 不依赖 service 的 `CheckModule`。
- `CheckModule`、`read_document` 和目标解析器在 `drawing_audit.py`（252 → 386 行）。`_unreachable_ac_findings` 与声明路径提取在现有 service `drawing_prd.py`（203 → 267 行）。引用视图共用原有 `drawing_schema.items` 并合并重复投影，继续按账本核验产物和正文。
- `plan_inputs.py`（56 行）提供 `load_prd`、`load_drawings`、`load_events`、`load_editorial`、`derive`，内含私有 `_machine_block`。五个读取函数等价迁移，`derive` 按 PRD → 图纸 → 事件 → 编辑判断的顺序取值，再调用原 `plan_model.fold` 对象。`plan_model` 的纯函数原地保留。`drawing_graph` 和 `plan_render` 继续使用原有纯函数。
- 棘轮行数（迁移前 → 后）为 `drawing.py` 2054 → 1468，`plan_model.py` 581 → 531，`drawing_checks.py` 2362 → 2362，`closure.py` 1206 → 1206，`checklist.py` 1244 → 1244。

## ARCH 核对

`& $py -m codist.arch check arch/ARCH-0001.md` 前后均为 exit 2。忽略源码行号后按 finding 全文比较，原 9 条 error 与原 6 条 warning 逐项匹配。`W_ARCH_LAYER_IMPORT_STALE` 前后均为 0。

| Finding | 前 → 后 | 对照 |
|---|---:|---|
| `E_ARCH_PRD_NOT_LATEST` | 1 → 1 | PRD rev34，ARCH pin rev33 |
| `E_ARCH_MODULE_UNMAPPED` | 1 → 3 | 原 `clock.py`。新增 `drawing_inputs.py`、`plan_inputs.py` |
| `E_ARCH_LAYER_IMPORT_INPUT` | 7 → 18 | 原 `closure`、`drawing`、`dsh_bridge`、`impact`、`ledger_store`、`portability`、`prd` → `clock` 均保留。新增 11 条未归层输入见下 |
| `W_ARCH_RATCHET_APPROVED` | 5 → 5 | `arch_register`、`arch_schema`、`drawing_arch_pin`、`drawing_codes`、`milestones` |
| `W_ARCH_BUDGET_UNCALIBRATED` | 1 → 1 | `/drivers/7/calibrated` |

- `drawing_inputs` 的 6 条输入 finding 为 `drawing`、`drawing_audit` → `drawing_inputs`，以及 `drawing_inputs` → `canonical`、`drawing_parse`、`drawing_registry`、`drawing_schema`。
- `plan_inputs` 的 5 条输入 finding 为 `checklist`、`closure`、`plan` → `plan_inputs`，以及 `plan_inputs` → `ledger_store`、`plan_model`。
- **Propose `repair`（rev21）**。督导注册两个 `io / existing` 模块时一并裁定三条边。用 rev20 规则在内存补入这两项归层后，`drawing_audit → drawing_inputs`、`closure → plan_inputs` 和 `checklist → plan_inputs` 会从未归层 finding 变为越层 finding。前两条是 `service → io`，后一条是现有 `checklist.manual_ac_ids` 的 PRD 读取改接 `plan_inputs` 后的 `domain → io`。

## 定向测试

Python 3.12.9，仓库根目录，`PYTHONPATH=.;src`。仓库没有匹配 `tests/test_closure_gate*.py` 的文件。实际收口门回归位于 `tests.test_review_closure`，历史红探针位于 `tests.review_debt.closure_gate`，两者均已运行。

```powershell
& $py -m unittest tests.test_plan_report tests.test_m2_closure tests.test_review_closure tests.test_drawing_audit tests.test_drawing_checks tests.test_artifact_closure tests.test_deliverable_trace tests.test_run_debt tests.test_m5b_checks
& $py -m unittest tests.test_plan tests.test_plan_segments tests.plan_model.load_events.probe tests.test_entrypoint_reference tests.test_entry_relabel tests.test_drawing_selfproof tests.test_contract_checklist tests.test_manual_milestone tests.test_closure_isolation tests.test_closure_idempotent
& $py -m unittest tests.review_debt.closure_gate tests.plan.check
```

- 主套件 239 项，238 通过，1 error。`tests/test_run_debt.py:294` 直接调用 `run_checks` 时漏传 #3 已要求的 `known_codes`。本轮前后调用点和 `run_checks` 签名相同。Propose `repair` 给该测试补入既有拒绝码集合。
- 补充套件 274 项全绿，含引用链、既有入口、清单读取和纯 fold 接缝。
- 两个历史红探针均走到故意的 `self.fail`，符合图纸固定的 `expect_exit=1`。其前置真实调用和断言通过。

## Git Diff Stat

`git diff --stat` 全工作区为 41 个已跟踪文件，512 行新增、839 行删除，含 #1–#5 的存量。`git diff --check` 通过。以下是本轮涉及路径的 `git diff --stat -- <paths>`，基准为 HEAD，统计含同文件的既有改动。

```text
 arch/layers-allowlist.json            |   7 -
 src/codist/checklist.py               |   2 +-
 src/codist/closure.py                 |   7 +-
 src/codist/drawing.py                 | 646 ++--------------------------------
 src/codist/drawing_audit.py           | 168 ++++++++-
 src/codist/drawing_prd.py             |  68 +++-
 src/codist/plan.py                    |   2 +-
 src/codist/plan_model.py              |  72 +---
 tests/plan/check.py                   |   2 +-
 tests/plan_model/load_events/probe.py |   4 +-
 tests/test_drawing_audit.py           |  51 ++-
 tests/test_plan.py                    |  13 +-
 tests/test_plan_report.py             |  22 +-
 tests/test_plan_segments.py           |   2 +-
 14 files changed, 331 insertions(+), 735 deletions(-)
```

新文件当前未跟踪，另计 `drawing_inputs.py` 390 行、`plan_inputs.py` 56 行及本回执。
