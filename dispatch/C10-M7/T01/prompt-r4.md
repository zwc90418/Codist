# C10-M7 · DRW-0020/T01 r4：关闭 r3 的 P1-2

astra r3 只剩一条：`dispatch.request(..., fields=...)` 允许 `fields` 覆盖 `dispatch_id`/`kind` 等 spec 字段，造成事件 `object.id` 与 payload 的 `dispatch_id` 不一致。

## 必改

1. `src/codist/dispatch.py`：
   - 定义允许的五个可选键常量：`worker_type` / `artifact_kind` / `stage` / `worker_md` / `config_digest`。
   - `requested_payload(spec, *, fields=None)`：`fields` 只允许这五个键；任何其他键（尤其 `dispatch_id` / `kind` / `target` / `prompt`）抛 `DispatchError("invalid_input", ...)`，不合并、不写事件。
   - `request(..., fields=None)` 走同一校验；校验发生在 `ledger.append` 之前。
   - 省略 `fields` 时旧 payload 字节/键序/指纹输入保持不变。
2. `tests/test_worker_contract.py`：
   - 增加经生产 `dispatch.request` 的覆盖拒绝用例：`fields={"dispatch_id": "other"}`（或 `kind`）→ 抛 `DispatchError`，账本无新增事件；
   - 保留现有 `fields` 正例与 `fields=None` 旧形状用例。
3. 更新 `dispatch/C10-M7/T01/receipt.md` r4 段（命令、退出码、账本未追加证据）。

## 验证

- `python -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs` → 0
- `python -m unittest tests.test_skills_inventory tests.test_m6_review` → 0
- 不跑全量；不跑 `arch check`（rev24 由督导处理）。

只改 `dispatch.py`、`tests/test_worker_contract.py`、T01 receipt；不写 Git/注册/碰图纸账本。末尾 `STATUS: done|blocked`。
