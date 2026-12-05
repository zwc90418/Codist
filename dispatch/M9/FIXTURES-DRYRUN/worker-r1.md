**结论：`STATUS: blocked`** — 实测 10 条预存红中，有 **1 条落在写集与允许修法之外**，遵守「越界即停手 propose」与「worker 只申请，不自裁」，未修改任何 `tests/**`、`src/**` 或其它受保护文件。报告与只读复现收据已落盘：[report.md](file:///F:/codist/dispatch/M9/FIXTURES-DRYRUN/report.md)、[00-block-proof.txt](file:///F:/codist/dispatch/M9/FIXTURES-DRYRUN/run/00-block-proof.txt)。

### 卡在哪个对象的哪条规则

| 项 | 卡在对象与规则 | 精确矛盾 |
|---|---|---|
| **硬阻塞（第 9 条红）** | [test_ledger_query.py](file:///F:/codist/tests/test_ledger_query.py#L20)（不在写集）+ [test_layers.py](file:///F:/codist/tests/test_layers.py#L32-L36)（门禁权威，不得放宽） | 4 模块实测 `Ran 65 tests / FAILED (failures=8, errors=2)`（共 10 条），其中 `test_layers` + `test_plan_segments` 实际是 **2 error + 2 fail**（而非派工书 C-02 所写 `2 error + 1 fail`）：多出的 1 条 fail 为 `test_no_module_imports_ledger_cli (path=tests/test_ledger_query.py)` → `AssertionError: {'codist.ledger'} is not false`，原因是第 20 行静态导入 `from codist import ledger as ledger_cli`（仅在第 [253](file:///F:/codist/tests/test_ledger_query.py#L253)、[622](file:///F:/codist/tests/test_ledger_query.py#L622) 行调用 `ledger_cli.main(argv)`）。派工书把 2 个 BOM 错占了 `#7-8` 与 `#9`，漏列了这一条，因此 `tests/test_ledger_query.py` 未进写集、也无对应允许修法；不改它则 **C-02 必退 1**、**C-05 无法清零这 10 条红**。 |
| **其余 9 条（写集内就绪）** | [test_artifact_closure.py](file:///F:/codist/tests/test_artifact_closure.py#L501-L516)、[amend-cycle dry-run.md](file:///F:/codist/tests/fixtures/amend-cycle/dispatch/DRW-9002/dry-run.md#L4)、[scope-change dry-run.md](file:///F:/codist/tests/fixtures/scope-change/dispatch/DRW-9004/dry-run.md#L4)、两份 BOM 测试文件、[test_plan_segments.py](file:///F:/codist/tests/test_plan_segments.py#L57-L81) | 全部已核实定位：6 条 `E_DRY_RUN_OPEN`、2 条 UTF-8 BOM（全仓仅此 2 份且去 BOM 后无 `codist.ledger` 导入）、1 条 `current.jsonl` 注释引用（5 行，可精确登记进 `DISPLAY_REFERENCES`）。 |
| **补充事实（非阻塞）** | [support.py](file:///F:/codist/tests/support.py#L64) | `test_review_debt` + `test_review_debt_retro` 实测 `Ran 52 tests / OK`（`EXPECTED_DEBT_TOTAL = 52` 已对齐，0 失败）；全仓 10 条预存红清零后，C-05 预计直接全绿（`OK (skipped=3)`）而非剩 2 条。C-04 当前已 `ALL GREEN`。 |

### 可执行的下一步（请督导二选一裁定）

1. **`propose(repair)`（推荐，一次清零全部 10 条红）**：
   - 将 [test_ledger_query.py](file:///F:/codist/tests/test_ledger_query.py) 加入本单写集，并授权第 4 条修法：参照本仓既有先例 [test_ledger_busy.py](file:///F:/codist/tests/test_ledger_busy.py#L68)，把第 20 行 `from codist import ledger as ledger_cli` 改为进程内通过 `importlib.import_module("codist.ledger")` 获取模块（不改断言、不动 [test_layers.py](file:///F:/codist/tests/test_layers.py) 门禁）。
   - 同时确认 C-05 期望口径为全绿（0 失败）。
2. **`propose(fix-only)`（不扩写集）**：
   - 授权本单只修写集内 9 条红（#1–#8 与 #10），将 C-02/C-05 口径放宽为允许残留 `test_layers` 对 `tests/test_ledger_query.py` 的 1 条 fail，留待另单处理。
