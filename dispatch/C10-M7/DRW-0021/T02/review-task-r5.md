# 独立复审：DRW-0021/T02 r6（收敛复审）

只读复审。不跑测试套件、不写 Git、不改文件。先读 `codex-review-r4.md`，逐条核对 3 条 P1 与 1 条 P2 是否修复。

**收敛要求**：只报会让 AC-167/AC-168 判据失败、或让 worker 越权/伪造的 **P0/P1**；纯加固建议（例如更细的防御、日志、性能）放到 P2，不要当阻塞项。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/submit.py`（691 行）
- `src/codist/ledger_shapes.py` 的 `finding.adjudicated.report_sha256`
- `tests/test_worker_contract.py` 的 `Lifecycle` / `Submit`（48 项）
- `dispatch/DRW-0021/T02/receipt.md` r6 节、`run/r6-*`

## 逐条验收

1. **裁决绑报告内容**：`report_sha256` 是否必需且与当前报告原始字节一致；同路径、同 at、只改 finding 内容并重绑收据后旧裁决是否失效；新裁决是否放行。
2. **正式 argue 争议**：`review_id` 的路径/文件名/stem 三种写法是否同 scope；P3 争议是否也阻塞；带当前 `report_sha256` 的后续裁决是否放行。
3. **4 KiB 边界**：`note.closed.payload.reason` 是否只存 `rows_sha256` + 路径；长 rows 完整事件是否 <4096；超限是否在写表/追加前拒绝。
4. **债表改值**：接收 rows A 后把表 owner/due 改成 B，直接提交是否拒；改回 A 是否通过；`accept_p2` 重试是否同判据。

## 只报这些

- AC-167/c1–c7、AC-168/c1–c11 直接失败；
- worker 能伪造/绕过（自挂 P2、冒充督导、用别人的裁决、失败派发进入 completed）；
- `note.closed`/P2-DEBT 半状态导致错误放行。

输出 P0/P1/P2 + 行号；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
