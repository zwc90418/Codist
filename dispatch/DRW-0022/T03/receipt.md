# DRW-0022/T03 任务收据：钉死输入的契约冲击锥与 `impact@2`（REQ-153，AC-179）

**结论**：已完成并提交（`2f0fba7` + `e672b80`）；`gpt-6.2-astra` 终轮复审 `P0=0 P1=0 P2=0 P3=0`（pass）；`impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` 退出 0。

## 1. 任务目标

- 迁出 `arch_impact.py` 的四点位纯判定至 `src/codist/impact_points.py`（domain），确保零余量的 `arch_impact.py` 净增 ≤ 0；
- 新建 `src/codist/impact_cone_inputs.py`（io，≤ 200 行）与 `src/codist/impact_cone.py`（service + CLI `{python} -m codist.impact_cone`，≤ 350 行）；
- 落地 `codist/impact@2` 唯一强门：记录 `cone.inputs[]` 按 `(kind, id, rev, hash)` 字典序钉死上下对及记录时刻已注册图纸、`cone.ledger_seq` 单调绑定账本头、`cone.sha256` 仅按钉死清单重算（改源码、注册无关图不改哈希）；新增 REQ/AC 不进锥，修改/删除取旧 ∪ 新认领并求反向闭包；`three_defenses.contract_break` 必覆 `second_order` 且证据存在；`codist/impact@1` 仅只读兼容、禁止新建；
- 将 T0 影响面记录升级为 `codist/impact@2`（`PRD-0001.rev36__ARCH-0001.rev27.r2.json` 对应当前对，`revision=2 / ledger_seq=306`）。

## 2. 交付文件

- 新增：`src/codist/impact_points.py`（345 行，T4 扩至 400）、`src/codist/impact_cone_inputs.py`（198 行）、`src/codist/impact_cone.py`（292 行）、`tests/test_impact_cone.py`（1,349 行）；
- 修改：`src/codist/arch_impact.py`（1,768 → 1,567，净增 -201）、`arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json`（替代旧 `.json`，`@2` 升级）、`docs/DRAWING-CODES.md`（补 4 个新码行）、`docs/capability-baseline.json`（428 项）、`tests/test_code_capability_trace.py`；
- 证据目录：`dispatch/M7B/T3/`、`dispatch/M7B/T3-P0/`、`dispatch/M7B/T3-FIX*`、`dispatch/M7B/T2FIX6-T3FIX4/`、`dispatch/M7B/GREEN1/`。

## 3. 验收命令与退出码

| 命令 | 退出码 | 结果与证据 |
|---|---:|---|
| `{python} -m unittest tests.test_impact_cone -v` | 0 | 13 tests OK（`dispatch/M7B/T3-FIX3/report.md`）；合并定向 24/24 OK（`dispatch/M7B/GREEN1/t2-t3.out`） |
| `{python} -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` | 0 | `impact@2 校验通过（PRD-0001.rev36__ARCH-0001.rev27）`（`dispatch/M7B/GREEN1/impact_cone.out`） |
| `{python} -m codist.arch check arch/ARCH-0001.md` | 0 | 通过（`dispatch/M7B/GREEN1/arch.out`） |
| `{python} -m unittest discover -s tests -t .`（`2f0fba7` 收口） | 0 | 3,423 tests OK，3 skipped（`dispatch/M7B/GREEN1/full-suite-green.out`） |

## 4. 评审轮次与结论

| 轮次 | 模型 | 结论 | 证据路径 |
|---|---|---|---|
| r1–r7 | `gpt-6.2-astra` | 逐轮收敛清单完整性、旧图 scope 认领、二阶闭包、四点位钉死索引、`ledger_seq` 单调性与 `write_record` 门禁 | `dispatch/M7B/T3/review/codex-r1.md`、`dispatch/M7B/T3-P0/review/codex-r2..r3.md`、`dispatch/M7B/T3-FIX2/review/codex-r2.md`、`dispatch/M7B/T3-FIX3/review/codex-r3..r7.md` |
| 终轮（T2FIX6-T3FIX4 r1） | `gpt-6.2-astra` | **pass（P0=0 / P1=0 / P2=0 / P3=0）** | `dispatch/M7B/T2FIX6-T3FIX4/review/codex-r1.md` |

## 5. 提交哈希

- 主提交：`2f0fba7`（`M7B T2+T3：切片摘要与影响锥 + 全量回归收口（astra P0/P1/P2=0；3423 tests OK）`）
- 补全提交：`e672b80`（`M7B T2+T3 补：遗漏的测试/设计稿/图纸快照与施工记录`）

## 6. 已知限制

- 历史对 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 的 `cone.sha256` 与现值不符，导致不带 `--pair` 的全局 `codist.impact_cone check` 退 2（见 `dispatch/M7B/OPS-LOG.md` L33；`T4-FIX2/v-cone-at-e672b80.out` 已复现，非 T4 引入），待督导在 T6 更新影响面记录时一并收口；
- `impact_points.py` / `impact_cone_inputs.py` / `impact_cone.py` 仍标 `planned`，待督导在 T6 转正 ARCH rev28。
