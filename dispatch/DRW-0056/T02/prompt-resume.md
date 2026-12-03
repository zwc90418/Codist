# DRW-0056/T02 续跑说明（当前树含未受理 WIP）

先完整读 `dispatch/DRW-0056/T02/prompt-repair.md` 与 `dispatch/M10/investigation-doc-delta.md`；合同不变。

## 现场

- `HEAD` 已含 `93d35d70` 的 0056/T02 未受理 WIP（`doc_review.py`、`review_checks.py`、`review_model.py` 等）以及已受理的 DRW-0058/T04 收口改动。当前树不是干净起点；先 `git show --stat 93d35d70`、`git status`，复述 0056 WIP 现状，再决定复用/重写。
- 0058/T04 的 `closure*`、`gate_pairing*`、`ledger_store.py`、`evidence_waiver.py`、`tests/test_m10_*` 不在你的写集，不要改；`arch check` 的 `review_checks.py 1817→1893` 红是你的 WIP，必须按合同压回 `≤1817`（或停手报数）。
- `tests/test_m10_waiver.py`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**` 只读。

## 执行

1. 按 `prompt-repair.md` 的 7 条做；八个原方法名保留，补 7 条调查点名测试。
2. 先跑 `tests.test_doc_review_run` 与相关回归，记录接手红/绿；不要删除既有 AC-234 业务断言。
3. 自证：`tests.test_doc_review_run` 全绿；`review_checks`/`doc_review`/`review_model`/`milestones` 行数在合同内；`drawing check`/`arch check` 只允许既知项；`git diff --check`。
4. 自评审：按合同从 `astra-r6` 起（`scripts/review.py --prompt-file dispatch/DRW-0056/T02/review-task-r6.md ...`；若不存在，按 `review-task-r5.md` 结构补一份 R6 提示，只读、只评写集）。
5. `pass` 前只写 `blocked.md`；`pass` 后写 `report.md`（`STATUS: done`），逐条列 7 条、8 个方法、行数、剩余风险。
6. 不 commit、不改图纸/账本/PRD/ARCH/reviews；改动留工作树。
