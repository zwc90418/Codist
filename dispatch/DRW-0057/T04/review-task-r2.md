# DRW-0057 / T04 独立只读复审任务（r2）

你是只读代码评审者（`gpt-6.2-astra` / high）。**只读检查，不得修改任何文件，不得运行测试套件**。本轮为 r1（`dispatch/DRW-0057/T04/astra-r1.md`，`P0=0 / P1=2 / P2=2 / P3=0`）后的逐条修复与合同边界复审。

## 1. 对 r1 四条 findings 的逐条处置

### P1-1（`src/codist/ledger_core.py:427` 写侧错误码 vs W-04 归属）
- **合同与写集核对**：`drawings/DRW-0057.rev11.json` 中 `T04.declarations.writes` 仅含 `plan_model.py` 与 `plan_render.py` 两个源码文件，**不含 `src/codist/ledger_core.py`**；且 `W-04` 的目标符号明确为 **`plan_render#render_closed_milestone`**（PROGRESS 生成器/生产者），`ledger_core.py:427` 另被 `tests/test_event_payload_shapes.py` 等既有测试锁定。按合同 `must_not` 不得越出逐文件写集修改 `ledger_core.py`。
- **已修**：`tests/test_m10_hygiene.py:428-448` 已明确区分两层断言：
  1. 账本写入侧 `Ledger.append("milestone.closed", ...)` 如实断言现有契约：`CapabilityError(code="E_CAPABILITY")` 与 `PayloadSchemaError(error_class="payload_schema", code="E_SEGMENT_TAMPERED")`；
  2. W-04 的 PROGRESS 生成器（`plan_render#render_closed_milestone` 与 `codist.plan` CLI）对所有非法/伪造 `milestone.closed`（非 validator 角色、坏 payload、坏 object、篡改 hash、破损前序哈希链、伪造编辑态 `status="已收口"`）一律以 **`E_FIELD_OUT_OF_RANGE`**（CLI 退出 2）拒绝。

### P1-2（`src/codist/plan_model.py` 前序事件链未验证）—— **已彻底修复**
- `src/codist/plan_model.py::closed_milestones`（`:463-494`，文件总行数保持精确 **547 行**，净增 0）：
  - 当事件流包含任意 `milestone.closed` 时，从 `events[0]`（`seq=1`、`prev_hash="0"*64`）连续校验完整哈希链至最后一条 `milestone.closed`（每步均验 `seq == idx + 1`、`prev_hash == exp_prev`、64 位 hex `hash` 且 `content_hash(...) == ev_hash`）；
  - 任一前序事件缺 `hash`、哈希被篡改或 `prev_hash`/序号断裂，即令 `chain_ok=False`，并将该 `milestone.closed` 记入 `invalid`；
  - 无 `milestone.closed` 时保持零链校验开销，不破坏 `tests/test_plan_segments.py::test_event_reading_does_not_validate_hash_chain`。
- `src/codist/plan_render.py::render_closed_milestone`（`:19-68`，总行数 **356 行** ≤ 400）新增 `chain_valid: bool = True` 参数：当 `chain_valid=False` 时一律抛 `LedgerError(..., code="E_FIELD_OUT_OF_RANGE")`。
- `tests/test_m10_hygiene.py` 新增两条隔离 CLI 反例（`6c`）：① `seq=1` 前序事件缺失 `hash`；② `seq=1` 篡改 `hash` 后同步重算后续 `prev_hash`/`hash` 使 `milestone.closed` 自身自洽——两者运行 `plan --stdout` 均退出 2 且 stderr 首行为 `E_FIELD_OUT_OF_RANGE:`。

### P2-1（Q6 序号精确锁定 1297 / 1308）—— **已修复**
- `tests/test_m10_hygiene.py` 新增常量 `EXPECTED_Q6_LEDGER_MAX_SEQ = 1297`、`EXPECTED_FIRST_REG_SEQ = 1308`；
- 在 `_verify_q6` 与 `test_q6_four_commits_precede_first_drawing_registration` 中同时断言 `q6_max_seq == 1297`、`first_reg_event["seq"] == 1308` 与 `q6_max_seq < first_reg_event["seq"]`；
- 新增反例 0：合成序号 `q6_max_seq=1296, reg_seq=1307`（虽满足严格小于，但偏离真实序号）必须被拒。

### P2-2（`docs/TODO.md` 时区与日期一致性）—— **已修复**
- 原因说明：本机时区为 UTC-5（`2026-12-01T18:15-05:00`），对应 UTC+8 为 `2026-12-02T07:15+08:00`；`arch/ARCH-0001.rev66.md` 已于 `2026-12-01T21:12:22.300Z`（账本 seq 1589）落盘，`run/m11/close-check-m10a-1.log` 已于 `2026-12-01T17:40-05:00`（即 `2026-12-02T06:40+08:00`）落盘，均为已发生事实而非未来日期。
- `docs/TODO.md:1130-1148` 已为标题与表内所有时间补齐显式时区偏移（`2026-12-01T18:15-05:00 / 2026-12-02T07:15+08:00`、`2026-12-01T17:40-05:00 / 2026-12-02T06:40+08:00`、`2026-12-01T21:12:22Z`）并直接引用磁盘实证文件（`run/m11/close-check-m10a-1.log`、`arch/ARCH-0001.rev66.md`、账本 seq 1589）；`docs/teaching/M10A.json` 的 `docs/TODO.md` 行范围（`1130-1148`）依然精确一致。

### 同步项说明
- 期间并行任务 T18 注册了 `DRW-0057 rev11` 并新增 `tests/test_closure_evidence_boundary.py`（`:172` 含一处用于验证隔离门拒绝读正本账本的路径字符串引用）。
- 本轮已重跑 `codist.plan --write` 同步 `docs/PROGRESS.md` 至 `DRW-0057 rev11`，并在 `tests/test_plan_segments.py::DISPLAY_REFERENCES` 按完整单行登记 `tests/test_closure_evidence_boundary.py:172`（仍不放通配、不改该测试文件）。

## 2. 本轮实测结果（已执行，勿重跑套件）

- `codist.plan --check`：exit 0
- `codist.arch headroom`：`src/codist/plan_model.py: 547 (remaining: 0)`、`src/codist/plan_render.py: 356`
- `codist.arch check arch/ARCH-0001.md`：exit 0
- `codist.drawing check drawings/DRW-0057.md --root . --stage list`：`pass`，exit 0
- `unittest`（`test_m10_hygiene` + `test_review_debt` + `test_plan_segments` + `test_plan` + `test_plan_report` + `test_m5_progress`）：**70/70 OK**，exit 0

## 3. 请核查并输出结论

请只读复核 r1 四条 findings 的修复与边界说明是否成立、有无新引入问题；给出明确 `verdict: pass` 或 `verdict: fail` 与 `P0/P1/P2/P3` 计数及 findings。
