# DRW-0022/T04 任务收据：对齐流与可解析 `kind: align`（REQ-155 / REQ-153，AC-179 回归锚）

**结论**：已完成并提交（`9052ecb` + `d29dbcc` 施工记录）；`gpt-6.2-astra` 有界复审 r2 `P0=0 P1=0 P2=0 P3=0`（pass）；定向 8 组 134/134 全绿。

## 1. 任务目标

- 新建 `src/codist/alignment.py`（domain，≤ 340 行），派生待对齐集合 `alignment.pending(cone, events, ...)`、记录后新 `drawing_id` 与既有图新版本策略判定，以及 `declarations.retires[]` 四种谓词校验与 `ast_has_symbol`；
- 在 `impact_points.py` 与 `arch_impact.py` 接入四点位 fail-closed 局部隔离：缺失/失效/非 `complete` 时冻结常规 `build`/`fix`（`E_ALIGNMENT_REQUIRED`），`complete` 时精准隔离待对齐集合，收敛动作永久放行；
- 扩展 `drawing_schema.TASK_KINDS` 加入 `align`、`drawing.py` `amend --reason` 加入 `align`、`declarations.py` 登记 `@7` 可选键 `retires`、`drawing_prd.py` 在注册期豁免 `align` 目标 AC 可达检查、`closure.py` 收口必验 `align` 目标 AC 实跑通过且全部 `retires[]` 成立。

## 2. 交付文件

- 新增：`src/codist/alignment.py`（333 行，上限 340）、`tests/test_alignment_flow.py`（1,846 行）；
- 修改：`src/codist/impact_points.py`（400/400）、`src/codist/arch_impact.py`（1,565/1,567，较原 1,768 净减）、`src/codist/closure.py`（1,439/1,440）、`src/codist/drawing_prd.py`（364/400）、`src/codist/declarations.py`（397/400）、`src/codist/drawing_schema.py`（1,011/1,011，净增 0）、`src/codist/drawing.py`（1,473/1,473，净增 0）、`docs/DRAWING-CODES.md`、`tests/test_impact_cone.py`；
- 证据目录：`dispatch/M7B/T4/`、`dispatch/M7B/T4-FIX1/`、`dispatch/M7B/T4-FIX2/`。

## 3. 验收命令与退出码

| 命令 | 退出码 | 结果与证据 |
|---|---:|---|
| `{python} -m unittest tests.test_alignment_flow tests.test_impact_cone tests.test_arch_impact_gate tests.test_arch_unblock tests.test_milestone_hold tests.test_drawing_amend tests.test_layers tests.test_code_capability_trace` | 0 | 134/134 OK（`dispatch/M7B/T4-FIX2/v-targeted.out`） |
| `{python} -m codist.arch check arch/ARCH-0001.md` | 0 | 通过，仅预期施工期 `W_ARCH_PLANNED_MATERIALIZED` 与既有审批棘轮告警（`dispatch/M7B/T4-FIX2/v-arch.out`） |
| `{python} -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` | 0 | 通过（`dispatch/M7B/T4-FIX2/v-cone.out`） |
| `{python} -m unittest discover -s tests -t .` | 1（允许） | 3,446 tests 中 3,445 通过 + 3 skipped；唯一失败为 `test_m6_check_adds_no_prd_resigned_to_copy_ledger`（`alignment.py` 在 ARCH 仍标 `planned`，归 T6 转正；`dispatch/M7B/T4-FIX2/verify-full-suite.out`） |

## 4. 评审轮次与结论

| 轮次 | 模型 | 结论 | 证据路径 |
|---|---|---|---|
| T4 r1–r2 / T4-FIX1 r1–r4 | `gpt-6.2-astra` | 发现并分诊 10 项真缺陷（F1/F2/Q1/F3–F8/Q3）+ 1 项 `rejected-overengineering`（Q2） | `dispatch/M7B/T4/review/codex-r1..r2.md`、`dispatch/M7B/T4-FIX1/review/codex-r1..r4.md` |
| T4-FIX2 r1 | `gpt-6.2-astra` | fail（P0=0 / P1=1 / P2=0 / P3=0：仅 F6 显式非法 `hash` 如 `7` 未拒） | `dispatch/M7B/T4-FIX2/review/codex-r1.md` |
| T4-FIX2 r2 | `gpt-6.2-astra` | **pass（P0=0 / P1=0 / P2=0 / P3=0，0 advisory）** | `dispatch/M7B/T4-FIX2/review/codex-r2.md` |

## 5. 提交哈希

- 代码与测试：`9052ecb`（`M7B T4：对齐/退役/收口门禁收口（astra r2 P0=0 P1=0；定向全绿）`）
- 施工与评审记录：`d29dbcc`（`M7B T4 施工记录：T4/T4-FIX1/T4-FIX2 派工单、四轮+两轮评审原文与回执`）

## 6. 已知限制

- `codist.next` 接入对齐命令按设计 §5 顺延 M8（`next*.py` 零余量）；
- `Q2`（`arch_impact.py` 锥内历史版本重复扫描）按 `rejected-overengineering` 留待账本规模增长出现可测延迟再评估（owner=`supervisor`）；
- `drawing.py:811` 为兼容旧事件契约将 `reason="align"` 折叠记录（既有 P3 `C1`）；
- `alignment.py` 在 `arch/ARCH-0001.md` 仍标 `planned`，待督导在 T6 转正 ARCH rev28 后 `test_m6_check_adds_no_prd_resigned_to_copy_ledger` 恢复全绿。
