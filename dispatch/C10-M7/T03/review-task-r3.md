# C10-M7 · DRW-0020/T03 r3 复审

只复核 r2 的两条 P1 + 两条 P2：

1. `Ledger.append` 直写是否拒绝“无 requested 的 started”“重复 started/ended”“A started + B ended 借用”；拒绝时段文件与 HEAD 字节不变。
2. `dispatch.ended` 缺 `outcome` 的诊断是否带 `E_FIELD_MISSING`，且没有新增 ledger 码/改闭集。
3. T03 收据是否补了三份改前基线（`ledger_core`/`ledger_shapes`/`dispatch`），并与改后成对。
4. 旧测试迁移未削弱缺 started、同 id 冲突、三轮独立、历史只读回放。

读 `ledger_core.py`/`ledger_store.py`/`ledger_shapes.py`/`worker_runtime.py`/`dispatch.py`、`tests/test_worker_contract.py`、T03 `receipt.md`/`blocked.md`。只读、不跑套件、不改文件。结论 `dispatch/C10-M7/T03/codex-review-r3.md`，最后 `REVIEW: pass|block`。
