**Summary & Verdict：`fail`**。F04、F09 已闭环。F01 的两个指定样例、F02 的文本校验接缝、F05 的 `deferred` 投影，以及 F07 的保存／预览边界均已落实；但真实首派仍可能消费预览会拒绝的引导，写入侧也仍有竞态。不能按 F01–F09 全部关闭验收。

**Counts：`P0: 0 | P1: 3 | P2: 5 | P3: 0`**

**Findings**
- **R2-01 | P1 | biz | F01 | `src/codist/supervisor_preview.py:116`** — `_READ_PREP` 把 `in`、`under` 当成只读引用的充分条件。因此 `Update files in drawings/.` 与合法的 `Update tests using fixtures from drawings/.` 都会放行，前者却明确把受保护目录当作修改目标。应区分增量动作的**写入对象**和**引用来源**，对不能判定的指令拒收；保留已有正例，补上这个相邻反例。
- **R2-02 | P1 | break | F02/F03/F07 | `src/codist/supervisor_preview.py:393`** — 接缝校验的是已解码字符串，不是预览使用的单链接、16 KiB 文件快照。首派在 `src/codist/supervisor_wake.py:188` 走另一条读路径，不查硬链接，读限为 64 KiB；校验又对 `strip()` 后的文本计限，最终却把原串交给 worker。因此预览拒绝的硬链接或超限原文仍可能进入首派。应让首派消费同一份经文件身份、原始字节数和内容校验的快照。`tests/test_supervisor_preview.py:360` 在成功派发后直接调用包装器，只证明已有事件数仍为 1；应另起零派发夹具，经过真实 `wake.tick`，断言拒派、未调用启动器且 `dispatch.requested` 为 0。
- **R2-03 | P1 | break | 新增 | `src/codist/supervisor_preview.py:369`** — `write_task_guidance` 在检查 `ledger/` 是否为链接**之前**就调用 `Ledger.locked()`。`src/codist/ledger_store.py:441` 会跟随路径打开或创建 `.lock`，并向空文件写入一个字节。即使随后拒绝引导，仓库外也可能已被写入。应从已验证、固定的账本目录安全打开锁文件，拒绝链接或非单链接锁文件；回归断言应覆盖拒绝后外部目录和文件均不变。
- **R2-04 | P2 | arch | F02 | `src/codist/supervisor_preview.py:362`** — `validate_active_guidance` 已取得活动图纸的完整 pin，却只传 `drawing_id`；加载器在 `src/codist/supervisor_preview.py:275` 重新选择最高注册 revision。旧版仍活动、新版已注册时，校验使用的禁写集不一定是活动版。应从同一账本快照按活动 `(drawing_id, revision, drawing_hash)` 加载，并用两版禁写集不同的夹具锁定行为。
- **R2-05 | P2 | break | F03 | `src/codist/supervisor_preview.py:218`** — POSIX 读侧先阻塞式 `open`，再 `fstat` 判断普通文件。若目标是 FIFO 且没有写端，预览会一直等待，根本到不了拒绝分支。应以非阻塞方式打开，再对同一 fd 校验普通文件和链接数；补有时限的 FIFO 拒收用例。现有 junction 用例也只覆盖预置链接，不覆盖目录交换竞争。
- **R2-06 | P2 | arch | F05 | `src/codist/supervisor_preview.py:342`** — `deferred` 已补齐，但两端仍独立构造 L2。正式投影在 `src/codist/ledger_view.py:337` 将已有歧义事件写入 `ambiguous_history`，预览没有这一分支；即使预览到首派之间没有新增相关历史，两端也可不同。应共用正式历史投影，只替换预演必需的当前任务字段，并用含歧义历史、非空 L2 的夹具逐段比对。
- **R2-07 | P2 | break | F06 | `src/codist/supervisor_preview.py:376`** — 工作图纸的初始字节摘要是在契约校验**之后另读**的。若两次读取间工作副本改变，而归档仍匹配注册 pin，`pre_commit` 可以同时得到归档的正确契约哈希和已变工作副本的相同字节摘要，从而提交。`tests/test_supervisor_preview.py:496` 只模拟帮助函数返回 `None`，没有改变文件。应从同一次工作副本读取派生契约校验与初始摘要，提交前复核同一对象；用真实字节变化、有效归档和已有引导验证拒绝后旧引导不变。
- **R2-08 | P2 | break | F08 | `src/codist/supervisor_preview.py:269`** — 工作图纸非法 UTF-8 的分支已修，但真实账本段的 `PermissionError` 会先在 `src/codist/ledger_store.py:124` 被包装为 `LedgerError`，随后被报成契约拒绝、退出 2，而不是 `E_INTERNAL`、退出 3。现有测试在公共加载器上直接抛 `PermissionError`，绕开了该转换。应保留并映射底层 I/O 原因，在实际文件打开边界注入权限错误验证 CLI。

**快照与范围**：只读核对了 `task.diff`、四个交付文件及 bundle 所列收据的 SHA-256，均匹配；实现和测试分别为 397／398／551 行，基线实有 488 项，两项新增能力均归 `REQ-175`／`M9`。未修改文件，未运行测试套件。F10 按约定移交督导，不计入 worker 缺陷；c3/c4/c5 未纳入本轮裁决。