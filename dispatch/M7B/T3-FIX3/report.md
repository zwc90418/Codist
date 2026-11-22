# M7B T3-FIX3 回执：关闭 T3-FIX2 r2 的 1 P1 / 1 P2

STATUS: fixed

## 改动摘要

| 评审项 | 根因 | 修复 | 涉及文件 |
| --- | --- | --- | --- |
| P1（新修订可回退 `ledger_seq`） | `expected_inputs_at` 仅检 `[pair_seq, max_seq]`；`verify_record` / `check_repo` 验收新修订时不与同 pair 前一 `@2` 的 `ledger_seq` 比较，写前校验未强制绑定本次读取的账本头 | 1. `impact_cone_inputs.expected_inputs_at` 增加 `min_ledger_seq` 与 `require_head` 参数：新写校验（`require_head=True`）强制 `cone.ledger_seq == max_seq`；验收回放强制 `cone.ledger_seq >= max(pair_seq, min_ledger_seq)` 且 `<= max_seq`。<br>2. `impact_cone._prior_v2_min_seq` + `verify_record` 在 `revision > 1` 时扫描同 pair 更低修订的 `codist/impact@2`（缺合法 `ledger_seq` 或存在坏文件一律 fail-closed），取其最大 `ledger_seq` 作为下界；`check_repo --pair` 同时拦截同 pair 重复/非法 `revision`（`E_IMPACT_DUP_REVISION`）并将已扫描 `records` 透传给 `verify_record`；`record` CLI 写前自检传 `require_head=True`。<br>3. 历史记录仍按自身 `ledger_seq` 回放（`require_head=False`），新注册图纸推进账本后旧记录不失效。<br>4. 新增回归用例 `ImpactCone.test_p1_revision_ledger_seq_monotonic_and_head_pin`，覆盖真实仓 `PRD-0001.rev36__ARCH-0001.rev27` `r2@306 → r3@304`（25→24 项漏 `DRW-0022.rev1`、补齐二阶答复）写前与直接校验拒绝，以及隔离根端到端 `r1@seq1 → r2@seq2 → r3@seq1` 在 `check --pair` / 全仓 `check` / 四点位 `arch_impact.check_hold` 全部拒绝、`r3@seq2` 与历史 `r1`/`r2` 回放通过。 | `src/codist/impact_cone_inputs.py`<br>`src/codist/impact_cone.py`<br>`tests/test_impact_cone.py` |
| P2（`impact_cone.py` 382 行超硬上限 300） | 纯领域辅助（`pair_blocks` / `mod_refs` / `drawings_modules_index` / `verify_contract_break`）与文件扫描 I/O（`scan_impacts` / `previous_arch_rev`）滞留在 `impact_cone.py`，且 `compute` 重复收尾逻辑 | 按架构分层重分配：`domain` 纯函数迁入 `impact_points.py`（零 I/O、零时钟），`io` 文件扫描迁入 `impact_cone_inputs.py`，`impact_cone.py` 合并 `_finish_cone` 并精简冗余；保持 22 项 `impact_cone` CLI 能力枚举不变且 `arch_layers.check_imports` 零违规。 | `src/codist/impact_cone.py`<br>`src/codist/impact_cone_inputs.py`<br>`src/codist/impact_points.py` |

## 行数与写集核对

| 文件 | 变更后行数 | 派工阈值 | 结果 |
| --- | ---: | ---: | --- |
| `src/codist/impact_cone.py` | 285 | ≤ 300 | PASS |
| `src/codist/impact_cone_inputs.py` | 198 | ≤ 200 | PASS |
| `src/codist/impact_points.py` | 345 | ≤ 350 | PASS |
| `src/codist/arch_impact.py` | 1565 | 净增 ≤ 0（相对 HEAD 1768 为 -203） | PASS（本轮未改） |

- 实际写集：`src/codist/impact_cone.py`、`src/codist/impact_cone_inputs.py`、`src/codist/impact_points.py`、`tests/test_impact_cone.py`、`dispatch/M7B/T3-FIX3/report.md`。
- 禁区核对：未修改 T0/T2 源码、`arch/**`、`drawings/**`、`prd/**`、`ledger/**`、`reviews/**`，未执行任何 Git 操作，未跑全量测试套件。

## 验收收据

1. 单元测试（`PYTHONPATH=src py -m unittest tests.test_impact_cone`）：
   - 退出码：`0`
   - 输出：`Ran 13 tests in 3.875s` / `OK`（含新增 `test_p1_revision_ledger_seq_monotonic_and_head_pin`）
2. 真实对校验（`PYTHONPATH=src py -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27`，对应当前落盘记录 `PRD-0001.rev36__ARCH-0001.rev27.r2.json` / `revision=2` / `ledger_seq=306`）：
   - 退出码：`0`
   - 输出：`impact@2 校验通过（PRD-0001.rev36__ARCH-0001.rev27）`
3. 附加静态/消费端核验：
   - `arch_impact.verify_content('.', r2_record, events)` → `[]`
   - `arch_layers.check_imports(arch_blk, Path('.'))` → `[]`
   - `checklist.enumerate_inventory('.')` 中 `impact_cone` 能力数：`22`（无丢失）
