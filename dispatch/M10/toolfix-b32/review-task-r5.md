# B32 F-06 全矩阵修复独立终审（r5）

你是只读 reviewer。只审当前工作树中相对 astra r4 的两行对称守卫与回归测试，不改文件、不跑测试套件、不写 Git。

## 必读

- `AGENTS.md`、`docs/roles/REVIEWER.md`
- `dispatch/M10/toolfix-b32/design.md` §9
- `dispatch/M10/investigation-b32-f06-matrix.md`
- `dispatch/M10/toolfix-b32/implementation-r4.md`
- `dispatch/M10/toolfix-b32/astra-r4.md`
- `src/codist/supervisor_bundle.py`（`BundleProducer._snapshot`）
- `src/codist/supervisor_bundle_state.py`（`load_persisted_baseline`，只读）
- `tests/test_supervisor_bundle.py`（`_assert_b32_pre_scan_rejection`、persisted/缺授权/普通派工回归）

## 必须逐项裁决

1. **缺授权平面**：`ca-*` 缺失时，内存标记非空或 persisted baseline 含 `cumulative_bundle_sha256` 键（含 `null`）是否在扫描前拒绝；`doc is None` 的普通未注册路径是否仍放行。
2. **有授权平面**：root、round、identity 判序是否保持；内存与 persisted 标记是否必须同时等于授权摘要；persisted 无标记、异值、缺失、异身份是否全部拒绝。
3. **27 格闭合**：对照调查真值表，确认仅普通派工 `(P无,M无,A无)` 与合法累计派工 `(P=D,M=D,A合法)` 可继续；是否仍有第三格可放行或出现误伤。
4. **错误与副作用**：拒绝是否在 `_scan_worktree`、快照、门禁、admission、发布、round claim、评审之前；错误码/路径是否与既有契约一致；原累计 bundle/diff 是否不变。
5. **普通派工**：无授权零改动仍报 `/changed`，真实 delta 仍能发布并评审 1 次；无 persisted baseline 的普通测试路径是否保持。
6. **既有安全面**：签发入口、正式 `cs-* → wrap_execute → ca`、F-04/F-05、风险 6.1/6.2/6.3、Windows 锁、冷重放 1 次、请求首绑、未知结果、快照门禁是否削弱。
7. **测试诚实性**：7 个红例是否精确覆盖两类反例；断言是否证明扫描 0 次、零 admission/claim、评审 0 次与原字节不变；是否仍有组合缺口。
8. **写集与行数**：本轮生产改动是否只有 `:259/:263` 两行；`supervisor_bundle.py` 是否 ≤400 行；state 两文件、T02 五文件、累计 bundle/diff 是否未变；是否新增模块或改 schema/图纸/账本。

## 输出

写 `dispatch/M10/toolfix-b32/astra-r5.md`。首行 `PASS` 或 `FAIL`，列 P0/P1/P2/P3 findings；每条给 file:line、可复现路径、影响与最小修法。PASS 时逐项说明上述 8 项，并明确 F-06 与 F-04/F-05、风险 6.1/6.2/6.3 是否全部关闭。不要仅凭 worker 自述。若出现新 P0/P1 必须 FAIL。
