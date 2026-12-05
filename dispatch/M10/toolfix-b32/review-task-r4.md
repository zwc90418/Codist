# B32 F-06 最小修复独立终审（r4）

你是只读 reviewer。只审当前工作树中相对 astra r3 的 F-06 最小修复，不改文件、不跑测试套件、不写 Git。

## 必读

- `AGENTS.md`、`docs/roles/REVIEWER.md`
- `dispatch/M10/toolfix-b32/design.md` §8
- `dispatch/M10/investigation-b32-f06.md`
- `dispatch/M10/toolfix-b32/implementation-r3.md`
- `dispatch/M10/toolfix-b32/astra-r3.md`
- `src/codist/supervisor_bundle.py`（重点 `authorize_cumulative_bundle`、`BundleProducer._snapshot`）
- `tests/test_supervisor_bundle.py`（重点 F-06 红→绿、普通派工、未标记内存实例、删除授权热/冷回归）
- `src/codist/supervisor_bundle_state.py`、`src/codist/supervisor_wake.py`（只读核对，禁止修改）

## 必须逐项裁决

1. **F-06 签发入口**：`bundle_sha256` 是否在恢复 baseline 前按 64-hex 校验；未标记或异值 persisted baseline 是否在扫描工作树和创建 `ca-*` 前以 `E_REVIEW_RECORD_STALE /host-state` 拒绝；`None`/`"invalid"` 是否按 `E_FIELD_OUT_OF_RANGE /bundle_sha256` 拒绝。
2. **F-06 采纳侧**：存在合法 `ca-*` 时，未标记或异值内存 producer 是否拒绝；跨身份复制 `ca-*` 是否仍先报身份不符。
3. **双向不变量**：成功签发是否必然要求签名 baseline 同值标记；可采纳实例是否必然带同值标记；`ca-*` 丢失后真实 delta 在热/recover producer 是否均 fail-closed，原 bundle/diff 是否不变。
4. **不误伤**：普通无授权零改动仍报原 `/changed`，真实 delta 仍可发布；正式 `cs-* → wrap_execute → _wrapped → ca` 时序是否不回归。
5. **既有安全面**：round 2/3、Windows 锁与独立进程、`pub-*` 钉锁、冷重放评审累计 1 次、请求首绑、未知结果禁重跑、真实桥回据/worker receipt、只读快照门禁与漂移拒绝是否削弱。
6. **测试诚实性**：修复前 4 个失败是否精确覆盖 F-06；修复后断言是否真正证明“无 `ca-*`、无 admission/round claim、评审 0 次、原字节不变”；测试辅助拆分是否未掩盖普通派工。
7. **写集与行数**：本轮生产改动是否只有 `supervisor_bundle.py` 三行；该文件是否 ≤400 行；state 两文件与 T02 五文件、累计 bundle/diff 是否未变；是否新增模块、改 schema、图纸、账本或评审报告。

## 输出

写 `dispatch/M10/toolfix-b32/astra-r4.md`。首行 `PASS` 或 `FAIL`，列 P0/P1/P2/P3 findings；每条给 file:line、可复现路径、影响与最小修法。PASS 时逐项说明上述 7 项，并明确 F-06 与既有 F-04/F-05、风险 6.1/6.2/6.3 是否全部关闭。不要仅凭 worker 自述。若出现新 P0/P1 必须 FAIL。
