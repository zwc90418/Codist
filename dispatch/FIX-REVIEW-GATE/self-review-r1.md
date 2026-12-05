结论：发现 **1 个 P2**，建议修复后验收。仅做静态只读核对，未修改文件、未运行测试。

- **P2 — [src/codist/prd.py:470](/F:/codist/src/codist/prd.py:470)：评审字节与实际注册对象可能来自两次不同的读取。**

  `register_file` 在第 540 行读取 A，随后 `_verdict(source=...)` 校验 A，最终第 594 行也提交 A；但 `_review_artifact` 重新读取路径取得 B，并用 B 的字节生成哈希。

  **具体触发：**首次读取后，文件被替换为同 ID、rev、REQ/AC 编号但需求内容不同的 B，报告绑定 B。此时 `gates` 复核的文件、哈希、长度及覆盖范围都能通过，最终却注册未经该报告评审的 A。账本写锁没有锁住 PRD 文件。这是新增门禁与既有快照复用逻辑的交互缺陷。

  **具体修法：**把首次读取的 `text.encode("utf-8")` 作为注册快照，经可选参数传给 artifact 构造函数，用该快照计算 `sha256/bytes_len`；继续由 `gates` 核对报告和当前文件，不增加另一套 stale 判据。保留三参调用兼容。补充确定性测试：首次读取 A 后替换为 B，提供 B 的报告，断言拒绝且没有注册事件。

其余核对结果：

- 合法 @2 优先于 placeholder；其 fail/stale 不会被占位绕过。非 @2 保留原 `require_record` 路径。
- artifact 字段来自调用对象和文件，不取报告自证；读失败拒绝。根外路径回退文件名后，`gates` 仍要求根内对应文件与两边哈希一致，但这不是严格的根外路径拒绝。
- `now=confirmation.at` 只传入共享判据，没有复制时点或 stale 规则。
- 当前 `gates` 所有 registration fail 分支都有非空、block findings，原样返回不会误放行。
- t1–t5 对各自场景有实质断言；t3 确实命中字节哈希 stale；t4/t5 的 mock 不会替代 legacy 校验。但它们未覆盖上述两次读取问题。
- `ReviewGateWiringTest` 的无 @2 场景仍调用 `require_record`，三参调用兼容。
- 工作区还有用户已说明的其它改动，不能据此归为本任务越界。`dispatch/FIX-REVIEW-GATE/report.md` 当时尚不存在，未能核对其全量失败归因。

P0=0 P1=0 P2=1 P3=0