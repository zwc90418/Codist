<!-- preflight: task=M9-T05-RATCHETS drawing=- stage=build write=docs/capability-baseline.json,tests/test_capability_claim_binding.py,tests/test_plan_segments.py -->

# T05 连带：能力基线与账本直读白名单（T05 新增了 `supervisor wait` 与 worker 侧账本校验）

T05 落了 `src/codist/supervisor_wake.py` 后，全量套件（3717 条，1547s）**红了 7 条**，全部是「新能力/新直读未登记」这一类，**不是实现错**：

```
FAIL tests.test_capability_claim_binding.MigratedBaselineRatchetTest.test_real_inventory_has_no_unclaimed_capability
     AssertionError: 474 != 472
FAIL tests.test_capability_claim_binding.MigratedBaselineRatchetTest.test_injected_capabilities_each_report_no_req
     AssertionError: 5 != 3
FAIL tests.test_code_capability_trace.BaselineMatchesEnumerationTest.test_baseline_is_exactly_the_current_inventory
     Items in the second set but not the first: 'cli:codist.supervisor#wait' 'cli:codist.supervisor#opt:--timeout-s'
FAIL tests.test_code_capability_trace.RepoLevelRatchetTest.test_new_code_without_a_real_claim_is_rejected   3 != 1
FAIL tests.test_code_capability_trace.RepoLevelRatchetTest.test_real_claims_leave_the_frozen_baseline_green  多 2 条
FAIL tests.test_code_capability_trace.RepoLevelRatchetTest.test_real_req_claim_makes_a_removed_baseline_item_pass  多 2 条
FAIL tests.test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist
     未登记的 current.jsonl 代码引用 4 条，全在 src/codist/worker.py
```

本单只做**登记**，三处，别的一律不碰。

## 1. `docs/capability-baseline.json`

按既有条目的形状（`capability` / `claimed_by` / `due` / `kind` / `owner`）补两条，放在该文件既有的排序位上（`#opt:--tail` 之后是 `#opt:--timeout-s`，`#run` 之后是 `#wait`）：

```json
{"capability": "cli:codist.supervisor#opt:--timeout-s", "claimed_by": "REQ-174", "due": "2026-12-31", "kind": "cli", "owner": "supervisor"}
{"capability": "cli:codist.supervisor#wait", "claimed_by": "REQ-174", "due": "2026-12-31", "kind": "cli", "owner": "supervisor"}
```

**格式**：上面是内容示意；文件实物是**多行展开、2 空格缩进**的对象（第 3000 行附近 `cli:codist.supervisor#run` 可以照抄），别插成一行、别重排既有条目、别改 `frozen_at`/`ratchet`。

依据：`prd/PRD-0001.md:2150` 的 REQ-174 原文写着「双栈唤醒（Pull wait 零 Token，Push 仅 DSH 失败退 Pull 记 ops.jsonl）」——`wait` 与 `--timeout-s` 就是这条需求的 Pull 栈，不能挂 REQ-172（那是 lock/tick/心跳）。

## 2. `tests/test_capability_claim_binding.py`

第 61 行 `self.assertEqual(len(inventory), 472)` 改成 `474`，并在同一行上方补一句注释：
`# M9-T05：新增 cli:codist.supervisor#wait 与 #opt:--timeout-s（REQ-174 的 Pull 栈）` 。

**只许改这个数字**，别动同文件任何断言逻辑。

## 3. `tests/test_plan_segments.py`

`DIRECT_ACCESS_ALLOWLIST`（第 25 行起）加一条 `"src/codist/worker.py",`，紧跟注释说明理由：

```python
    # T05 的信封发布端只读账本用于校验 dispatch.ended 确实追加成功；不写账本、不绕过 ledger_store。
    "src/codist/worker.py",
```

### 这一步必须先核实，别直接加白名单

打开 `src/codist/worker.py` 第 120–150 行附近，确认那 4 条引用（`ledger/current.jsonl`、`ledger/HEAD.json`、`worker_receipt.verify_ledger_append(...)`）是**只读校验**：

- 若确实只读（打开文件比对字节、或调 `worker_receipt` 的校验函数）→ 加白名单，理由照上一段。
- 若有任何**写入**（append/写文件/rename）→ **停手**，写 `dispatch/M9/RATCHET-T05/blocked.md` 说明「worker 侧在写账本，违反单一权威」，不要用白名单洗掉它。

## 验收判据

1. 上面 7 条用例全绿，且**除这三处外零改动**（`git status --porcelain` 自己核）。
2. `py -X utf8 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace tests.test_plan_segments` 全绿。
3. 12 道门禁全 `exit=0`：`py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`。
4. 不许改 `src/**`（除非是上一节说的「发现真写账本」→ 那走 blocked，不改）。

## 证据与自评审

```powershell
$env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace tests.test_plan_segments 2>&1 | Tee-Object -Append dispatch/M9/RATCHET-T05/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/M9/RATCHET-T05/run/gates.log
```

自评审：你自己写 `dispatch/M9/RATCHET-T05/review-task.md`，然后
`py -X utf8 scripts/review.py --prompt-file dispatch/M9/RATCHET-T05/review-task.md --out dispatch/M9/RATCHET-T05/review-r1.md --model gpt-6.2-astra --timeout 1200`
（不写裸 `codex`；评审者只读，不跑套件。P0/P1 修完再复审，最多 2 轮。）

## 交付

`dispatch/M9/RATCHET-T05/report.md`：三处改动的 diff 摘要、7 条用例的绿证据、门禁结果、`worker.py` 只读核实结论（引行号）、自评审结论。**报告只能在评审落盘后写。**
