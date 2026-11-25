STATUS: blocked

# M9-T05-RATCHETS 阻塞回执：派工写权范围与能力棘轮/白名单真实断言冲突

## 结论（卡点定位）

- **卡在哪个对象的哪条规则**：
  - `dispatch/M9/RATCHET-T05/prompt.md` 的 preflight `write=` 白名单（仅含 `docs/capability-baseline.json`、`tests/test_capability_claim_binding.py`、`tests/test_plan_segments.py`）、§1（"别改 `frozen_at`/`ratchet`"）、§2（"只许改这个数字"）与验收判据 1（"除这三处外零改动"），和验收判据 2（`tests.test_capability_claim_binding`、`tests.test_code_capability_trace`、`tests.test_plan_segments` 全绿）**互斥**，在不越权的前提下无法同时满足。
  - 按 `AGENTS.md` 硬规矩 2（"worker 只申请，不自裁"）与「越权动作一律拒绝并留痕」、`docs/DISPATCH-TEMPLATE.md` 硬规矩 1/3/5，本轮**未修改任何仓库文件、未创建 `report.md`、未写 Git**，发起 `propose(repair)` 请督导修订派工合同范围后再执行。

## 一、`src/codist/worker.py` 只读核实结论（通过，无写账本）

已逐行核实 `src/codist/worker.py:125-148` 及其调用链 `src/codist/worker_receipt.py:73-97`、`src/codist/ledger_store.py:73-209`：

1. `src/codist/worker.py:131`：`ledger_append_files = {"ledger/current.jsonl", "ledger/HEAD.json"}`（纯路径字面量集合）。
2. `src/codist/worker.py:134`：调用 `worker_receipt.verify_ledger_append(Ledger(root), events, target, before.get("ledger/current.jsonl"))`。
3. `src/codist/worker.py:137`：`errors.append({"path": "ledger/current.jsonl", "detail": str(exc)})`（仅写审计错误列表，不触碰账本文件）。
4. `src/codist/worker_receipt.py:73-97`（`verify_ledger_append`）：
   - 仅调用 `store.verified_events()`（只读扫描与哈希链校验，见 `src/codist/ledger_store.py:167-171`）、`store._read_head()`（`head_path.read_text`，见 `src/codist/ledger_store.py:194-209`）、`store.verify()`（只读校验，见 `src/codist/ledger_store.py:173-183`）；
   - 以 `store.path.open("rb")` 只读比对前缀 SHA-256 与追加后缀字节；
   - **全程无任何写入、append、rename 或 `.lock` 创建**，不违反单一权威。
5. **注释准确性备注**：`src/codist/worker_receipt.py:78-84` 实际核验的是 worker 运行期间合法追加的 `note.recorded` 与 `proposal.raised` 事件（并非 `dispatch.ended`），建议更新派工 §3 注释文案以与实现事实一致。

## 二、四处合同缺口（逐条引 `file:line`）

运行 `py -X utf8 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace tests.test_plan_segments`（离线复现 33 用例、7 失败）并核对源码后，发现以下 4 处缺口：

| # | 对象与位置 | 现行派工限制 | 真实代码断言 / 实测事实 |
|---|---|---|---|
| 1 | `tests/test_code_capability_trace.py:49,91-96` | **不在 preflight `write=` 白名单内**；验收 1 规定"除这三处外零改动" | `test_baseline_is_frozen_snapshot` 强制断言 `content_hash(data["items"]) == FROZEN_BASELINE_DIGEST`（当前 `b7976d05...`）。基线新增 2 条后必须在双锁测试中同步更新该常量（同 `dispatch/M9/T04-RATCHETS/prompt.md:1` 做法），否则本用例必红。 |
| 2 | `docs/capability-baseline.json:3309-3311` | §1 明确禁止："别改 `frozen_at`/`ratchet`" | `tests/test_code_capability_trace.py:84` 断言 `data["ratchet"]["total"] == len(data["items"])`。当前 `"total": 472`，新增 2 条后必须改为 `474`，否则 `test_every_baseline_item_has_owner_due_and_claimed_by` 必红。 |
| 3 | `tests/test_capability_claim_binding.py:61-62` | §2 仅列出第 61 行 `len(inventory)`，并写"**只许改这个数字**" | 第 62 行紧随 `self.assertEqual(len(baseline), 472)`（原失败回溯在 61 行提前中止未触达 62 行）。基线增至 474 条后，61、62 两行均需改为 `474`。 |
| 4 | `tests/test_plan_segments.py:25-75` 与 `tests/test_supervisor_wake.py:301` | §3 称"4 条全在 `src/codist/worker.py`"，仅要求将 `src/codist/worker.py` 加入 `DIRECT_ACCESS_ALLOWLIST` | 实测 4 条未登记引用中，仅 3 条在 `src/codist/worker.py:131,134,137`；第 4 条在 `tests/test_supervisor_wake.py:301`：`self.assertIn("ledger/current.jsonl", json.loads((run_dir / "denylist-before.json").read_bytes()))`。该行仅断言 `denylist-before.json` 的键名，不读写账本段，需按同文件 `tests/test_review_lenses.py:72-74` 惯例登记进 `DISPLAY_REFERENCES`，否则 `test_current_segment_references_have_explicit_repository_allowlist` 仍红。 |

## 三、已离线预验的精确值（纯内存推演，未写仓）

- 差集核验：`enumerate_inventory(ROOT) - baseline` 恰好 2 条：`cli:codist.supervisor#opt:--timeout-s`、`cli:codist.supervisor#wait`；`baseline - inventory` 为空。
- 排序位核验：按 `docs/capability-baseline.json:1873-1893` 实际行位（非原提示所写"第 3000 行附近"），`#opt:--timeout-s` 紧随 `cli:codist.supervisor#opt:--tail`（行 1879 后），`#wait` 紧随 `cli:codist.supervisor#run`（行 1893 后），整表保持严格字典序。
- 认领核验：两条均挂 `claimed_by: "REQ-174"`，经 `capability_claim_issues` 与 `unclaimed_capabilities` 内存校验均为 `[]`（零问题）。
- 全仓冻结值检索（`472` 与旧摘要）：全仓仅上述 3 处引用（`docs/capability-baseline.json:3310`、`tests/test_capability_claim_binding.py:61-62`、`tests/test_code_capability_trace.py:49`），无第 5 处遗漏。
- 模拟后精确 `FROZEN_BASELINE_DIGEST`（`content_hash(items)`）：
  `f12c6f3b90c20c8ac11134e629a86f763f922511dbe9794ac9d3e3b194171530`

## 四、`propose(repair)` 可执行下一步

请督导将 `M9-T05-RATCHETS` 派工合同修订为以下四文件写权范围（与 `M9-T04-RATCHETS` 保持同一口径）后重派或放行：

1. `write=` 扩展为 4 文件：`docs/capability-baseline.json,tests/test_code_capability_trace.py,tests/test_capability_claim_binding.py,tests/test_plan_segments.py`（另允许跑 `dispatch/M9/gates.py` 时更新 `dispatch/M9/gates-latest.log`）。
2. `docs/capability-baseline.json`：补 2 条 `REQ-174` 记录，并将 `ratchet.total` 从 `472` 更新为 `474`（`frozen_at` 不动）。
3. `tests/test_code_capability_trace.py`：同步更新 `FROZEN_BASELINE_DIGEST` 为 `f12c6f3b90c20c8ac11134e629a86f763f922511dbe9794ac9d3e3b194171530` 并补注释。
4. `tests/test_capability_claim_binding.py`：第 61、62 行 `472` 均更新为 `474` 并补注释。
5. `tests/test_plan_segments.py`：`DIRECT_ACCESS_ALLOWLIST` 加 `"src/codist/worker.py"`（注释写清是核验 `note.recorded`/`proposal.raised` 的只读校验）；`DISPLAY_REFERENCES` 加 `"tests/test_supervisor_wake.py"` 第 301 行（仅检查 `denylist-before.json` 键名）。

## 五、现场状态声明

- 除本文件 `dispatch/M9/RATCHET-T05/blocked.md` 外，**未修改、未新增、未删除仓库内任何文件**，未执行 `dispatch/M9/gates.py`（避免改动 `dispatch/M9/gates-latest.log`），未执行自评审，未创建 `report.md`，未触碰 Git。
