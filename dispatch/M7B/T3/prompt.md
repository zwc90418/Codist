# M7B T3：钉死输入的冲击锥与 impact@2（代码施工）

你是 T3 worker。只做设计 §3 T3 写集；不碰 PRD/ARCH/图纸/账本/评审/REGISTRY/Git。不调用 codex，不写 `report.md`（评审前只写 `draft-report.md`）。

## 必读

- 设计 §2.3、§3 T3、§4
- `drawings/DRW-0022.md` T03
- 当前 T0 影响面记录：`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`（`@1`，T0 草稿；T3 第 1 步升 `@2`）
- 当前源码：`arch_impact.py`、`impact.py`、`impact_prd.py`、`drawing_arch_pin.py`、`review_checks.py`（只读，若要 import 记录）
- 现有测试：`tests/test_arch_impact_diff.py`、`test_impact_prd_readonly.py`、`test_impact_matrix.py`、`test_layers.py`

## 允许写

- `src/codist/impact_points.py`（新建，domain，≤300 行）
- `src/codist/impact_cone_inputs.py`（新建，io，≤200 行）
- `src/codist/impact_cone.py`（新建，service，≤350 行，自带 CLI `python -m codist.impact_cone`）
- `src/codist/arch_impact.py`（净增 ≤0；先抽取纯判定）
- `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`（`@1→@2`，唯一 `arch/**` 写例外）
- `docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`
- `tests/test_impact_cone.py`（新建）
- `dispatch/M7B/T3/**`

**禁区**：`prd/**`、`arch/**`（除上述 impact 文件）、`drawings/**`、`ledger/**`、`reviews/**`、`OWNERS.json`、`arch/ratchet*`、`src/codist/impact.py`（零余量；`cone` 子命令由新模块提供）、T1/T2 正在改的文件（`slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py` 若已被 T2 改动，先读再用，不覆盖）、Git。

## 实施要点

1. **腾余量**：把 `arch_impact.py` 的 `_channel_available` / `_point_hold` / `_gate_of`（约 L1335–L1454）整块迁入 `impact_points.py`，`arch_impact` 改为调用；既有四点位测试一字不改。`arch_impact.py` 净增 ≤0。
2. **先补 T0 @1→@2**：读 T0 的 `@1`，按 `(prd34,arch25)→(prd35,arch26)` 重算 `cone`，写同一路径 `@2`；`cone.inputs[]` 覆盖 rev34→35 的 `REQ-66/126/129`；`three_defenses.contract_break` 逐项覆盖 `second_order`。`python -m codist.impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26` 0（可用临时根/夹具；T0 未注册时不要伪造账本）。
3. **记录时钉死输入**：`impact_cone.compute(inputs)` 只接受显式清单：上一对/当前对 PRD、ARCH、记录时刻全部已注册图纸最新版，每项 `(kind,id,rev,hash)`；`sha256` 覆盖排序后的 `inputs[]` 与结果；不读工作区源码、不读之后注册图纸。
4. **校验只按清单**：`impact_cone check` 与四个点位只按 `cone.inputs[]` 重算；逐项核账本注册事件；之后注册图纸/改源码不改哈希。
5. **一阶/二阶**：新增 REQ/AC 不进锥；修改/删除取旧∪新认领；两侧都空才 `degraded_unknown`；二阶沿 `wiring`、`produces→consumes`、跨图 `ref`/`depends_on`、同组件模块/ADR；AST 只作 `source_callers_hint[]`。
6. **唯一强门**：新对存在修改/删除 REQ/AC 必须落 `arch/impacts/<pair>.json` `@2`；`arch_impact.load_records` 同时接受 `@1`（只读）与 `@2`（可写），新 `@1` 拒；缺记录/`sha256` 不符/二阶未答 → 精确码、退 2。
7. **测试**：
   - T0 rev35/26 `@1→@2` 后 `check --pair` 0；`@1` 仍可读、新 `@1` 拒；
   - 乱序 `inputs[]` 重排同哈希；
   - 记录后改源码/加导入仍 0；
   - **记录后注册无关新图仍 0**；
   - 删除被旧图认领的 REQ → 旧快照定位认领方，不 `degraded_unknown`；
   - 修改新旧均无人认领 → `degraded_unknown`；
   - 篡改 sha/漏答二阶/证据路径不存在 → 精确码、退 2。
8. `arch_impact.py` 余量：行数不增；`impact_points` ≤300，`impact_cone_inputs` ≤200，`impact_cone` ≤350。

## 证据与验收

```text
py -3.12 -m unittest tests.test_impact_cone -v
py -3.12 -m unittest tests.test_arch_impact_diff tests.test_impact_prd_readonly tests.test_impact_matrix tests.test_layers -v
py -3.12 -m unittest discover -s tests -t .
py -3.12 -m codist.arch check arch/ARCH-0001.md
```

全量失败按 T0/T1/T2/T3 归因；T0 未注册前置不算 T3 代码失败，但 T3 不得用未注册账本伪造 `@2` 通过。
不改 Git；完成写 `dispatch/M7B/T3/draft-report.md`，列改前/后行数、测试真实结果、未决项；回复 `T3_DONE` 或 `BLOCKED`。
