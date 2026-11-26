**Summary & Verdict：`fail`，不放行。** R2-02、R2-04、R2-08 的指定修复已闭环；R2-01、R2-03、R2-05、R2-06、R2-07 仍有缺口，另发现一处预览 CLI 错误分类缺陷。

**Counts：`P0: 0 | P1: 2 | P2: 4 | P3: 0`**

**Findings**
- **P1｜R2-01｜禁止句会遮住同一行的后续写指令。** 指定的两拒一放均符合预期，但 `src/codist/supervisor_preview.py:34` 不按英文句号切句，`:124` 又对以禁止语开头的整个片段执行 `continue`。一行中先写禁止句、再用独立句要求修改受保护目录，第二句就不会进入禁写检查。应将豁免限定于禁止句本身，并增加同一行两句的回归断言。
- **P1｜R2-03｜检查与加锁不是同一个文件句柄。** `src/codist/supervisor_preview.py:366` 检查 `.lock` 后，`src/codist/ledger_store.py:441` 又按路径打开或创建它，且会向空文件写入一字节。固定父目录不能固定 `.lock` 目录项。预置 junction 的零写入断言有效，但不覆盖检查后锁文件被替换的情况。应在同一已验证句柄上初始化并加锁，验收时断言外部文件字节不变。
- **P2｜R2-05｜FIFO 修复已落地，回归用例却没有时限。** POSIX 读取已使用 `O_NONBLOCK`，Windows 也有固定目录禁重命名断言。但 `tests/test_supervisor_preview.py:604` 在测试进程内直接调用预览；若非阻塞标志回退，用例会挂死而不是报错。应放进有硬超时、可回收的子进程。
- **P2｜R2-06｜歧义历史已对齐，真实 L1 仍可不同。** 非空 L2 夹具确实逐段比较了四节提示词。但 `src/codist/supervisor_preview.py:329` 把 `blocked_codes` 固定为 `[]`，正式投影 `src/codist/ledger_view.py:341` 却收集同图各任务的阻塞码。同图另一任务已有阻塞码时，即使当前任务是首派、账本未变，预览仍会漏报。应复用正式投影，并以“另一任务阻塞、当前任务首派”验证。
- **P2｜R2-07｜提交复核仍可能混用两个时刻的事实。** 初始契约和摘要已取自同一次读取；但 `src/codist/supervisor_preview.py:374` 读取最终摘要后，下一行的 `_registered_text_block` 会重读工作副本并可回退归档。两次读取之间若工作副本变化，旧摘要和有效归档仍可同时通过。`tests/test_supervisor_preview.py:569` 只在进入 `pre_commit` **之前**修改文件，覆盖不到这个窗口。应让最终摘要和契约判断绑定同一工作副本快照，并把它的版本检查与替换绑定。
- **P2｜新增｜非法 UTF-8 注册表会使 CLI 以 traceback 退出。** `src/codist/drawing_registry.py:68` 解码 `REGISTRY.json` 时可能抛出 `UnicodeDecodeError`；`src/codist/supervisor_preview.py:275` 和预览 CLI 都未接住它。应将其映射为输入错误、退出 2，保留真实 I/O 故障退出 3 的区别。

**已闭环项：** R2-02 已检查原始与最终字节上限，首派重读固定单链接文件并比对快照，三类零历史 `wake.tick` 负例均断言未启动、无 `dispatch.requested`；R2-04 已按同一事件快照和完整活动 pin 选版；R2-08 已在真实账本段的 `Path.open` 边界注入 `PermissionError`，断言 `E_INTERNAL`、退出 3。

**快照核对：** `task.diff`、四个交付文件及七份收据的 SHA-256 均与 bundle 一致；行数为 391／398／654，基线实有 488 项，两项新增能力均归 `REQ-175`／`M9`。全程只读，未运行测试套件；c3/c4/c5 与 F10 未计入本轮裁决。