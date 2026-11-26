你是只读独立代码评审者。禁止修改任何文件，禁止跑测试套件（会挂死），只做静态代码阅读与终轮复审。

请复审 `DRW-0028/T01`（`REQ-175` / `AC-201` c1 & c2，W-01 & W-02；c3/c4/c5 归下游 `DRW-0028/T02`；F10 归督导验收后同步）对二轮 `dispatch/DRW-0028/T01/codex-r2.md`（R2-01–R2-08）的全部修复，以及最新快照：
- `src/codist/supervisor_preview.py`（391/400 行，service 层）
- `src/codist/supervisor.py`（398/400 行，cli 层）
- `docs/capability-baseline.json`（488 项，REQ-175 / M9）
- `tests/test_supervisor_preview.py`（654 行）
- `dispatch/DRW-0028/T01/task.diff` 与 `dispatch/DRW-0028/T01/code-bundle.json`

逐项核查 R2-01–R2-08 是否全部闭环、是否引入新缺陷：
1. R2-01：`_READ_PREP` 移除 `in`/`under`/`of`，拒绝 `"Update files in drawings/."` / `"Update files under ledger/."`，放行 `"Update tests using fixtures from drawings/."`。
2. R2-02：`validate_task_guidance` 同时校验原始字节与最终字节 ≤16 KiB；`validated_prepare` 调用 `validate_active_guidance`，通过 `_safe_read_guidance` 经固定单链接句柄重读盘上文件并比对传入快照一致后再交给 `worker.prepare`；补齐零历史派发的真实 `wake.tick` 夹具覆盖 tampered / hardlink / oversized_padded 三类拒派且 `started_calls == []`、`dispatch.requested == []`。
3. R2-03：`write_task_guidance` 先经 `_pin_dir(self.root, ("ledger",), create=False)` + `_check_single_file_pinned(..., ".lock")` 验明非链接单链接后才进入 `Ledger.locked()`，补齐 `ledger/` 为外部目录 junction 时外部零写入回归断言。
4. R2-04：`validate_active_guidance` 把同一快照 `(verified, events)` 与活动 `expected_pin` 传入 `_load_registered_drawing`，锁定活动 `rev1`（含 `src/rev1_only.py`）与更高已注册 `rev2`（不含 `src/rev1_only.py`）的负例测试。
5. R2-05：POSIX `_read_pinned` 带 `O_NONBLOCK` 避免 FIFO 阻塞；补充 Windows 固定目录禁重命名测试与 POSIX FIFO 拒收测试。
6. R2-06：`preview_drawing` 复用 `ledger_view._dispatches` / `_review_history` / `deferred_resume.ambiguous_lifecycle` 输出 `ambiguous_history` 与 `self_review.ambiguous`，并在含非空 L2 歧义历史的夹具上逐段比对 `Route:/L1:/L2:/Authority:` 与真实首派一致。
7. R2-07：`_load_registered_drawing` 单次读取工作副本 `raw_bytes` 同时产出契约校验与 `before_md_sha`，`pre_commit` 复核工作副本字节与注册哈希，补齐含有效归档的真实工作副本竞争篡改用例并验证旧引导字节不变。
8. R2-08：`_load_events` 识别 `LedgerError.__cause__` 的非 `FileNotFoundError` `OSError` 并映射 `E_INTERNAL`（退出 3），在真实段 `Path.open` 注入 `PermissionError` 验证 CLI 退出 3。

按以下格式输出：
- Summary & Verdict（`pass` / `pass-with-notes` / `fail`）
- Counts：`P0: X | P1: Y | P2: Z | P3: W`
- 逐条 Findings（若有）；若 P0/P1/P2 均清零请明确说明放行。
