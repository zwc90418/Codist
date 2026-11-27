# C10-M7 · DRW-0020/T03 r3：修直写生命周期与对象身份

## 1. P1 直写完整迁移

`Ledger.append` 在锁内、写行前，基于已验证前驱判定 `dispatch.*`：

- `dispatch.started`：必须已有同 `dispatch_id` 的 `dispatch.requested`；同 id 不得已有 `started`。
- `dispatch.ended`：必须已有同 id `started`；同 id 不得已有 `ended`。
- `dispatch.deferred`：不写 started/ended；不应在已有 started/ended 后写入。
- 新事件的 `object.kind == "dispatch"` 时，`object.id` 必须等于 `payload.dispatch_id`，否则拒（防 A started + B ended 借用）。
- 拒绝时不写行、不改 HEAD；测试同时断言段文件与 HEAD 字节不变。
- 不要 import `worker_runtime` 造成环；判定放 `ledger_core` 纯函数，`ledger_store` 只调用。

## 2. P2 缺字段码

`dispatch.ended` 缺 `outcome` 的拒绝，测试要断言图纸指定的 `E_FIELD_MISSING`。若现有 ledger 码表没有该码，不要新增 ledger code（会改闭集）；让 `PayloadSchemaError` 的诊断文本带 `E_FIELD_MISSING`（例如 `E_FIELD_MISSING: ended 缺 outcome`），测试断言该文本；在收据写明“码在诊断文本、PayloadSchemaError.error_class 仍是 payload_schema”的边界。不要把 `E_FIELD_MISSING` 冒充成新的 ledger 码。

## 3. P2 收据基线

补 `ledger_core.py` / `ledger_shapes.py` / `dispatch.py` 的 T03 开工基线（可从 T02 收据/`git show HEAD:` 只读取），与改后值成对列；不要写 Git。

## 4. 验证

- `Events` + `Budget` + AC-171/c1..c5 → 0
- 指定回归（Stage/Types/PromptDocs/dispatch_events/skills/m6_review）→ 0
- 不跑全量；不跑 `arch check`

只改 `ledger_store.py`、`ledger_core.py`、`ledger_shapes.py`、`worker_runtime.py`、`dispatch.py`、相关测试、T03 receipt；不注册/不碰图纸账本。证据 `run/07-r3-*.out`。末尾 `STATUS: done|blocked`。
