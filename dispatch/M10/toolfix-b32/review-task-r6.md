# B32 F-06 孤立基线修复独立终审（r6）

你是只读 reviewer。只审当前工作树中相对 astra r5 的单行孤立 `bl-*` 守卫与回归测试，不改文件、不跑测试套件、不写 Git。

## 必读

- `AGENTS.md`、`docs/roles/REVIEWER.md`
- `dispatch/M10/toolfix-b32/design.md` §10
- `dispatch/M10/investigation-b32-f06-orphan.md`
- `dispatch/M10/toolfix-b32/implementation-r5.md`
- `dispatch/M10/toolfix-b32/astra-r5.md`
- `src/codist/supervisor_bundle.py`（`BundleProducer._snapshot`）
- `src/codist/supervisor_bundle_state.py`（`load_persisted_baseline`、`_read_signed`，只读）
- `tests/test_supervisor_bundle.py`（孤立 baseline、普通派工、有授权缺 mreg 回归）

## 必须逐项裁决

1. **astra r5 P1**：`ca-*`/内存标记/`mreg-*` 缺失但同身份签名 `bl-*` 带累计标记时，是否在扫描前拒绝；`load_persisted_baseline` 返回 `None` 后是否以 `BASELINE_SCHEMA` 与 `MAX_BASELINE_BYTES` 验签孤立记录。
2. **身份与损坏**：孤立 `bl-*` 的 `(task,dispatch_id,run_id)` 是否显式核对；同仓异身份无标记顶替、损坏、缺 mac、伪 mac、异 schema、缺 host.key 是否 fail-closed。
3. **有界故障模型**：是否明确接受 `{M, ca-*, bl-*}` 至少存活其一时拒绝；三载体同时灭失且无内存标记时与普通派工不可区分，是否被诚实记录而未夸大保证。
4. **普通派工**：真正未注册、`baseline_doc=None`、已注册普通、仅丢 mreg 留无标记 bl 四类路径是否零误伤；零改动 `/changed` 与真实 delta 发布评审 1 次是否保持。
5. **有授权平面**：`:263` 与冷恢复的 mreg 提交门槛是否保持；合法 ca + 同值内存 + 孤立 bl 但缺 mreg 是否拒绝。
6. **错误与副作用**：拒绝是否在扫描、快照、门禁、admission、发布、round claim、评审之前；错误码/路径是否一致；原累计 bundle/diff 是否不变。
7. **既有安全面**：签发入口、F-04/F-05、风险 6.1/6.2/6.3、正式 cs→wrap→ca、Windows 锁、冷重放 1 次、请求首绑、未知结果、快照门禁是否削弱。
8. **测试与写集**：11 个红例是否精确覆盖新边界；断言是否证明扫描 0 次、零 admission/claim、评审 0 次与原字节不变；生产改动是否仅 `:259` 一行且 ≤400 行；state 两文件、T02 五文件、bundle/diff 是否未变；是否新增模块或改 schema/图纸/账本。

## 输出

写 `dispatch/M10/toolfix-b32/astra-r6.md`。首行 `PASS` 或 `FAIL`，列 P0/P1/P2/P3 findings；每条给 file:line、可复现路径、影响与最小修法。PASS 时逐项说明上述 8 项，并明确 F-06（含明确有界故障模型）与 F-04/F-05、风险 6.1/6.2/6.3 是否全部关闭。不要仅凭 worker 自述。若出现新 P0/P1 必须 FAIL。
