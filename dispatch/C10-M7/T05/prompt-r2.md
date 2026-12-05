# C10-M7 · DRW-0020/T05 r2：生产请求边界 + doctor 权限表

## P1：拒绝要在生产边界留痕

- 保留 `require_role` 纯判定；新增 `worker_runtime.append_worker_event(ledger, worker_type, event_type, actor, obj, payload, ...)` 作为 worker 的**实际请求边界**：先 `require_role`，允许则 `Ledger.append`，拒绝则追加 `capability.denied`（actor/事件/原因）后再抛拒绝。
- `Authority` 的越权用例改为只调这个边界，然后只回读账本；不允许测试代码自己拼 `capability.denied`。
- 非 current 写入、改报告等本地拒绝，也走同一 `append_worker_event`/记录拒绝的路径（至少一种真实拒绝要从账本回读）。
- 不要求改 `ledger_store.append` 的 actor.role 总检查；这个边界是 worker 事件的生产入口。

## P2：doctor 比对真实权限表

- `worker_config.skill_drift` 增加权限表比对：实际 `worker_runtime.worker_events`（四类 → 可发事件集合）与 `_TYPE_MAP` 类型集合必须一致；缺一类 → `E_DOCTOR_MISSING`。
- `Authority.test_c4` 改为通过 `doctor.check_skills` / `--skills` 验证，不再自己比对；加缺一类的负例。
- 避免循环 import：`worker_config.skill_drift` 内延迟导入 `worker_runtime`，或由 `doctor` 传入权限表；不要顶层互相 import。

## 验证

- `Authority` / `SelfReview` → 0
- AC-174/c1..c5、AC-176/c1..c4 → 0
- 回归 `Types/PromptDocs/Stage/Events/Budget/Receipt/dispatch_events/skills/m6_review` → 0
- 不跑全量/`arch check`

只改 `worker_runtime.py`、`worker_config.py`、`doctor.py`、`tests/test_worker_contract.py`、`tests/fixtures/worker/authority/`、T05 receipt；不写 Git/注册。证据 `run/` 下新建。末尾 `STATUS: done|blocked`。
