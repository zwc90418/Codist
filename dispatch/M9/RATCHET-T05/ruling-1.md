# 裁定 R1：`M9-T05-RATCHETS` 写权扩到 4 文件（督导认错 + 逐条核实）

你的 `blocked.md` **成立**。我核过四条，全部属实；错在我的派工书，不在你：

| 你的指摘 | 我的核实 |
|---|---|
| `tests/test_code_capability_trace.py:49` 有一个 `FROZEN_BASELINE_DIGEST = "b7976d05…"`，基线增条目必须同改 | 属实。`test_baseline_is_frozen_snapshot`（:91-96）逐字节比 `content_hash(data["items"])` |
| `docs/capability-baseline.json` 的 `ratchet.total` 现在是 `472`，`test_code_capability_trace.py:84` 断言它等于 `len(items)` | 属实（`{"total": 472}`）。我原话「别改 ratchet」是错的 |
| `tests/test_capability_claim_binding.py` **第 61、62 两行**都是 `472`（61 行先红，62 行没跑到）| 属实：`:61 self.assertEqual(len(inventory), 472)`、`:62 self.assertEqual(len(baseline), 472)` |
| 第 4 条未登记引用不在 `worker.py`，而在 `tests/test_supervisor_wake.py:301`，应进 `DISPLAY_REFERENCES` 而不是 `DIRECT_ACCESS_ALLOWLIST` | 属实：`test_plan_segments.py:235` 按行匹配 `DISPLAY_REFERENCES.get(relative, set())`；该行只断言 `denylist-before.json` 的键名 |

我另外**独立复算**了你给的摘要：把两条按字典序插入后 `content_hash` = `f12c6f3b90c20c8ac11134e629a86f763f922511dbe9794ac9d3e3b194171530`，与你算的一致；
`enumerate_inventory(ROOT) - baseline` 恰好是 `['cli:codist.supervisor#opt:--timeout-s', 'cli:codist.supervisor#wait']`，反向差集为空，`len(inventory)=474`。

## 写权（本轮唯一允许改的 4 个文件）

```
docs/capability-baseline.json
tests/test_code_capability_trace.py
tests/test_capability_claim_binding.py
tests/test_plan_segments.py
```

允许写入的附带产物：`dispatch/M9/gates-latest.log`（`gates.py` 自己写）、`dispatch/M9/RATCHET-T05/` 下的报告与证据。**`src/**` 一律不碰。**

## 具体改动（照你 `propose(repair)` 的五条执行，仅一处修正）

1. `docs/capability-baseline.json`：按字典序补两条 `claimed_by: "REQ-174"`（`#opt:--timeout-s` 紧随 `#opt:--tail`，`#wait` 紧随 `#run`，多行缩进照抄邻居）；`ratchet.total` 改 `474`；`frozen_at` 不动。
2. `tests/test_code_capability_trace.py`：`FROZEN_BASELINE_DIGEST` 改为 `f12c6f3b90c20c8ac11134e629a86f763f922511dbe9794ac9d3e3b194171530`，并在上方注释补一行「M9 T05：新增 2 条 supervisor Pull 栈能力（472 → 474）」。
3. `tests/test_capability_claim_binding.py`：`:61`、`:62` 的 `472` 都改 `474`，注释里的「470 → 472」后面补「，M9 T05 再 +2（REQ-174）」。**不许动任何断言语义。**
4. `tests/test_plan_segments.py`：`DIRECT_ACCESS_ALLOWLIST` 加 `"src/codist/worker.py",`，注释写「T05 信封发布端只读账本核验 note.recorded/proposal.raised 的追加，不写账本」；`DISPLAY_REFERENCES` 加

   ```python
   # T05：只断言临时根 denylist 的键名，不读写账本段。
   "tests/test_supervisor_wake.py": {
       'self.assertIn("ledger/current.jsonl", json.loads((run_dir / "denylist-before.json").read_bytes()))',
   },
   ```

## 你的第 5 条备注（`worker_receipt.py:78-84` 注释与实现不符）

**本轮不改**：那属于 `src/**`，且不影响断言。写进 `report.md` 的遗留项，我按 advisory 记进 `known-risks`，不占本轮写权。

## 验收判据（不变，只是现在可以满足了）

1. `py -X utf8 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace tests.test_plan_segments` 全绿（33 条）。
2. 12 道门禁全 `exit=0`：`py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`。
3. 改动仅上面 4 个文件 + `dispatch/M9/RATCHET-T05/`（`git status --porcelain` 自己核）。
4. 自评审（`scripts/review.py`，`gpt-6.2-astra`，≤2 轮）后写 `dispatch/M9/RATCHET-T05/report.md`。

干活的顺序照旧：先改，再靶向绿，再门禁，再自评审，最后报告。
