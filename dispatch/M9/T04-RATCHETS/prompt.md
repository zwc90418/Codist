<!-- preflight: task=M9-T04-RATCHETS drawing=- stage=build write=docs/capability-baseline.json,tests/test_code_capability_trace.py,tests/test_capability_claim_binding.py,tests/test_plan_segments.py -->

# T04 连带：能力基线 + current.jsonl 白名单（T04 新增了 CLI 能力与账本直读）

T04 给 `codist.supervisor` 加了 `queue add|drop|list` 与 `--repair` 等参数，于是**能力冻结基线**按设计转红；
另外 `tests/test_supervisor_queue.py:122` 直读了 `ledger/current.jsonl`。六条能力测试 + 一条白名单测试共 7 红。

## 1. `docs/capability-baseline.json`

按 `src/codist/checklist.py` 的 AST 枚举口径，把**本轮真实新增**的能力条目补齐：

- 子命令：`cli:codist.supervisor#queue`（若还有 `queue add|drop|list` 的子级条目，按枚举器实际产出的键照抄，别自己造键名）；
- 参数：`cli:codist.supervisor#opt:--repair` 以及 `queue` 相关的新增 `--xxx`（以枚举器输出为准）；
- **`claimed_by` 一律 `REQ-173`**（队列调度那条需求）。

**做法**：先跑一遍枚举器把当前真实清单打出来（测试里的 `current` 集合就是它），
再把**差集**逐条补进基线；**不许**删既有条目、不许改别人条目的 `claimed_by`、不许把断言改成子集。

## 2. `tests/test_code_capability_trace.py` 与 `tests/test_capability_claim_binding.py`

六条失败里，有的断言「基线必须与当前枚举逐条相等」（补完基线自然绿），有的断言**冻结计数**
（例如「393 条」「463 条」之类）——把那些**常量**更新为实测新值，注释写明「T04 新增 N 条（REQ-173）」。
仍然：不许放宽为 `>=`/子集，不许跳过任何条目。

## 3. `tests/test_plan_segments.py`

在 `DIRECT_ACCESS_ALLOWLIST` 里加 `"tests/test_supervisor_queue.py"`，理由一行：
「T04 队列用例在临时根里直读 `ledger/current.jsonl` 造在途/已终态事实，不触碰仓库账本」。

## 验收（落盘 `dispatch/M9/T04-RATCHETS/run/`）

```
py -X utf8 -m unittest tests.test_capability_claim_binding tests.test_code_capability_trace tests.test_capability_table
py -X utf8 -m unittest tests.test_plan_segments tests.test_supervisor_queue
```

两条 `exit=0`。不碰 `src/**`（除非能力枚举器把 `supervisor.py` 里某条参数的写法判为不合规——那要先写 `blocked.md`）、
不跑全量套件、不写 Git/账本。落 `report.md`（`STATUS: done`）：补了哪些条目、更新了哪些冻结数字、为什么不是放宽。
