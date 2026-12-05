**结论：STATUS: blocked** — 本单存在派工判据与既有锁定测试/允许写集之间的硬冲突，遵守「worker 只申请，不自裁」，未修改任何 `src/`、`tests/`、`ledger/` 或 `run/` 文件。详细报告与只读复现证据已落盘：[report.md](file:///F:/codist/dispatch/M9/QUEUE-PROJECTION/report.md)、[00-block-proof.txt](file:///F:/codist/dispatch/M9/QUEUE-PROJECTION/run/00-block-proof.txt)。

### 阻塞原因（卡在哪个对象的哪条规则）

| 冲突 | 卡在对象与规则 | 精确矛盾 |
|---|---|---|
| **冲突 #1（硬阻塞）** | [next_model.py](file:///F:/codist/src/codist/next_model.py#L102-L118)（不在允许写集）+ [test_ledger_query.py](file:///F:/codist/tests/test_ledger_query.py#L1026-L1031)、[L1529-L1545](file:///F:/codist/tests/test_ledger_query.py#L1529-L1545)、[L1728-L1735](file:///F:/codist/tests/test_ledger_query.py#L1728-L1735)（禁止改断言） | `_make_close_workspace(close_stage=True)` 仅有一张图 `DRW-0001`（`validated → activated → 任务终态 → closed`）。若严格遵守**判据 2**（闭图不得选成 `facts["drawing"]`），`facts["drawing"]` 必为 `None`，`select_stage` 在第 110 行直接返回 `"drawing"`（早于 `milestone_closed -> "done"` 与 `return "close"`），导致 3 条既有断言必红（期望 `"close"` / `"done"`，实得 `"drawing"`），C-05 无法全绿。 |
| **冲突 #2（语义冲突）** | [test_worker_entry.py](file:///F:/codist/tests/test_worker_entry.py#L469-L478)（禁止改断言） | 序列 `validated(DRW-0001) → activated(DRW-0001) → validated(DRW-0002)`（均未闭图），第 477 行显式断言 `facts["drawing"]["id"] == "DRW-0002"`。与**步骤 2**「无条件优先取未闭激活图」直接互斥；若改按 `seq` 仅当 `activated.seq > latest_unclosed_validated.seq` 时取激活图，则该测试通过，但在激活期新注册未激活图纸时会与 [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L146-L147) 产生 `WAKE_INVALID` 漂移。 |
| **补充事实（非阻塞）** | [next.py](file:///F:/codist/src/codist/next.py#L1-L641) / [ratchet.json](file:///F:/codist/arch/ratchet.json#L98-L101) | `src/codist/next.py` 当前已是 **641 行**（棘轮上限 641，0 行余量，非 635 行）；且 `collect_facts` 返回字典目前不含 `"active_drawing"` 键，需新增。 |

### 可执行的下一步（请督导二选一授权）

1. **`propose(repair)`（推荐，治本，严格满足判据 1–4）**：
   - 放开写集加入 [next_model.py](file:///F:/codist/src/codist/next_model.py)（保持 ≤409 行）：在 `select_stage` 中让 `milestone_closed -> "done"` 先于 `drawing is None` 判定，并在 `drawing is None` 且当前里程碑存在已闭图（由 `next.collect_facts` 投影）且无激活图时返回 `"close"`，使 `test_ledger_query.py` 3 条断言原样通过。
   - 同时确认 [test_worker_entry.py](file:///F:/codist/tests/test_worker_entry.py#L477) 取舍：**A1** 授权同步改为断言 `"DRW-0001"`（与 `supervisor_wake.py:146` 一致），或 **A2** 按 seq 比较保留该断言不动。
2. **`propose(fix-only)`（最小范围，不改 `next_model.py` 与既有测试，立即解 M9b 阻断）**：
   - 授权收窄判据 2：`facts["active_drawing"]` 严格排除已闭图；`facts["drawing"]` 优先选更晚的未闭激活图，仅在存在其他未闭图时排除已闭图，若当前里程碑全部图纸均已闭且无激活图则保留最后一张已闭图供 `select_stage` 派生 `"close"`/`"done"`。仅改 [next.py](file:///F:/codist/src/codist/next.py)（压缩注释 ≤641 行）与 [test_next_stage.py](file:///F:/codist/tests/test_next_stage.py)。
