# C10-M7 · DRW-0020/T05：worker 权限边界与自评审（REQ-149 / REQ-151）

## 定位

只做 `DRW-0020` T05：四类 worker 可发事件集合、`require_role`、`self_review_scope`；越权拒绝写 `capability.denied`；worker 不自裁/不改报告/不选组/不发 `review.waived`。

读 `drawings/DRW-0020.md` §3 T05、§4、§5.2；PRD REQ-149 / REQ-151、AC-174 / AC-176；T04 的收据/报告绑定。

## 允许改

- `src/codist/worker_runtime.py`（追加 `worker_events` / `require_role` / `self_review_scope`；保留 T02/T03 函数）
- `tests/test_worker_contract.py`（只追加 `Authority` / `SelfReview`；不改已有类）
- `tests/worker_runtime/require_role/probe.py`
- `tests/fixtures/worker/authority/`
- `dispatch/C10-M7/T05/`

禁止：改 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`docs/`；写 Git；注册；全量；`arch check`。

## 顺序

1. C-01 红探针 `tests.worker_runtime.require_role.probe` → 1。
2. 实现能力表/角色判定/自评审边界。
3. `python -m unittest tests.test_worker_contract.Authority` → 0。
4. `python -m unittest tests.test_worker_contract.SelfReview` → 0。
5. AC-174/c1..c5、AC-176/c1..c4 逐条 → 0。
6. 回归 Types/PromptDocs/Stage/Events/Budget/Receipt/dispatch_events/skills/m6_review → 0。
7. 不跑全量/`arch check`。

## 口径

- 四类 worker 事件表唯一：需求/架构/工程管理/代码各自可发集合；未登记类型默认拒。
- `require_role(worker_type, event, ...)`：允许返回，拒绝返回 `capability.denied` 所需字段（actor/事件/原因），调用方落账；不按角色一刀切。
- `worker_events` 与 doctor 的能力/技能描述比对无遗漏（复用 `skills` 检查面）。
- 越权：`prd.registered` / `drawing.amended` / `review.waived` 等拒并留痕；非 current 任务拒；改评审报告字节拒（按内容哈希，不按 mtime/长度）；工程管理 worker 草稿写权允许、已注册图纸写权拒。
- `self_review_scope`：worker 只触发评审，不选组/不改报告/不 waive；`review.waived` worker 拒、督导可发。
- worker 写 coverage 最终判定拒、写锚点候选判定允许。

## 收据

`dispatch/C10-M7/T05/receipt.md`：命令/退出码；四类可发事件表全文；`capability.denied` 样例；报告字节哈希前后；`worker_runtime.py` 改前/改后 sha256；未证明项。

不写 Git/注册/碰图纸账本；blocked 写清。末尾 `STATUS: done|blocked`。
