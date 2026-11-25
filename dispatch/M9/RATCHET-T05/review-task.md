# 自评审任务 R1：M9-T05-RATCHETS（按裁定 R1 执行）

你是独立只读评审者。**严禁修改任何文件，严禁运行任何测试套件或门禁脚本**（仅允许只读查看文件、`git diff`、`git status` 或极简 Python 哈希校验）。

## 评审背景与合同依据

- 原始派工：`dispatch/M9/RATCHET-T05/prompt.md`
- 阻塞回报：`dispatch/M9/RATCHET-T05/blocked.md`
- 督导裁定（权威执行口径）：`dispatch/M9/RATCHET-T05/ruling-1.md`

### 本轮唯一授权改动（4 文件）
1. `docs/capability-baseline.json`
2. `tests/test_code_capability_trace.py`
3. `tests/test_capability_claim_binding.py`
4. `tests/test_plan_segments.py`

附带产物允许范围：`dispatch/M9/gates-latest.log` 与 `dispatch/M9/RATCHET-T05/**`。`src/**` 严禁本轮触碰（工作区原有未提交 T05 改动属前置状态，请用 `git diff` 核验本轮 4 个授权文件）。

## 逐项审查清单

1. **能力基线（`docs/capability-baseline.json`）**
   - 是否按严格字典序插入 `cli:codist.supervisor#opt:--timeout-s`（紧随 `#opt:--tail`）与 `cli:codist.supervisor#wait`（紧随 `#run`）？
   - 缩进与键顺序是否与邻近条目一致（多行展开、2 空格缩进、`claimed_by: "REQ-174"`、`due: "2026-12-31"`、`kind: "cli"`、`owner: "supervisor"`）？
   - `REQ-174` 是否真实对应 `prd/PRD-0001.md` 中的 supervisor Pull 栈唤醒需求？
   - `ratchet.total` 是否从 `472` 改为 `474`？`frozen_at` 是否未被改动？
2. **双锁冻结摘要（`tests/test_code_capability_trace.py`）**
   - `FROZEN_BASELINE_DIGEST` 是否更新为 `f12c6f3b90c20c8ac11134e629a86f763f922511dbe9794ac9d3e3b194171530`，且与 `content_hash(data["items"])` 一致？
   - 上方注释是否按裁定 R1 补充了 M9 T05 说明？
3. **认领绑定与数量断言（`tests/test_capability_claim_binding.py`）**
   - 第 61、62 行是否都将 `472` 改为 `474`，且未修改任何断言语义？
   - 第 60 行注释是否按裁定 R1 在「470 → 472」后补充「，M9 T05 再 +2（REQ-174）」？
4. **账本直读白名单与展示引用（`tests/test_plan_segments.py`）**
   - `DIRECT_ACCESS_ALLOWLIST` 是否加入 `"src/codist/worker.py"` 并注明核验 `note.recorded`/`proposal.raised` 的只读理由？
   - 请直接核查 `src/codist/worker.py:125-148` 与 `src/codist/worker_receipt.py:73-97`：确认其对账本段仅只读校验，无写入/append/rename/锁创建。
   - `DISPLAY_REFERENCES` 是否加入 `"tests/test_supervisor_wake.py"` 第 301 行（`self.assertIn("ledger/current.jsonl", json.loads((run_dir / "denylist-before.json").read_bytes()))`），且与实际 `tests/test_supervisor_wake.py:301` 逐字符匹配？
5. **证据完整性**
   - 检查 `dispatch/M9/RATCHET-T05/run/01-targeted-unittest.out`（33 tests OK）、`dispatch/M9/RATCHET-T05/run/02-gates.out`、`dispatch/M9/RATCHET-T05/run/gates.log` 与 `dispatch/M9/gates-latest.log`（12 道门禁全部 `exit=0`、`ALL GREEN`）。
   - 核查是否未提前创建 `dispatch/M9/RATCHET-T05/report.md`。

## 输出格式要求

请严格给出：
1. **汇总结论**：`VERDICT: PASS` 或 `VERDICT: FAIL`
2. **显式计数行**：`P0: <n> | P1: <n> | P2: <n> | P3: <n>`
3. **逐项核查结果**（引用真实 `file:line`）
4. **Findings 明细**（按 P0/P1/P2/P3 分级；无则写「无」）
