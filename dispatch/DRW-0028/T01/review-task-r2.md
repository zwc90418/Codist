你是只读独立代码评审者。禁止修改任何文件，禁止跑测试套件（会挂死），只做静态代码阅读与复审。

请复审 `DRW-0028/T01`（`REQ-175` / `AC-201` c1 & c2，W-01 & W-02；c3/c4/c5 归下游 `DRW-0028/T02`）对首轮 `dispatch/DRW-0028/T01/codex-r1.md`（F01–F09）的全部修复，以及最新快照：
- `src/codist/supervisor_preview.py`（397/400 行，service 层）
- `src/codist/supervisor.py`（398/400 行，cli 层）
- `docs/capability-baseline.json`（488 项，REQ-175 / M9）
- `tests/test_supervisor_preview.py`（551 行）
- `dispatch/DRW-0028/T01/task.diff` 与 `dispatch/DRW-0028/T01/code-bundle.json`

请重点核查 F01–F09 是否均已闭环、是否引入新缺陷：
1. F01：`validate_task_guidance` 拒绝 `"The registered steps are optional."` 等弱化表达，同时放行 `"Update tests using fixtures from drawings/."` 等只读引用；两端用例已锁定。
2. F02：`supervisor.py` 通过 `supervisor_preview.validated_prepare(worker.prepare)` 接缝在首派消费同一份引导前做校验（不改 `supervisor_wake.py`，零人工等待）；补齐预览后篡改被首派拒派且零 `dispatch.requested` 用例。
3. F03：Windows 复用 `supervisor_loop._win_open_info` + `_rotate_file` 固定目录句柄（`share=0x03` 禁删/改名），POSIX 使用 `O_DIRECTORY|O_NOFOLLOW` + `dir_fd` + `os.replace(..., src_dir_fd, dst_dir_fd)`；读写双侧校验 `single_link`（拒硬链接），覆盖硬链接与 junction 用例。
4. F04：复用 `ledger_query.load_verified_events(self.root, now=at)` 按注入时钟截断账本事件，`PreviewService` 内部不再回退墙钟（由 CLI 边界注入），补齐早于注册时刻与缺时钟拒收用例。
5. F05：补齐 `deferred_resume.task_scopes` + `resume_hints` 进 L1/L2；在 `test_first_attempt_not_blocked` 中逐段比对 `Route:/L1:/L2:/Authority:` 与真实首派提示词一致。
6. F06：`write_task_guidance` 在 `ledger.locked()` 下持有锁并在 `os.replace` 前的 `pre_commit` 钩子复核图纸哈希与字节摘要，并发篡改时拒绝且保留旧引导文件不变（附竞争用例）。
7. F07：16 KiB 上限对含尾换行的最终落盘字节计限，读侧限制 `MAX_GUIDANCE_BYTES + 1` 字节，覆盖 `MAX_GUIDANCE_BYTES` 临界值往返与超 1 字节拒收。
8. F08：区分非法 UTF-8（退出 2 / `E_FIELD_OUT_OF_RANGE`）、契约拒绝（退出 2）与系统 I/O `PermissionError`（退出 3 / `E_INTERNAL`），覆盖两类用例。
9. F09：默认无 `--json` 模式通过 `render_preview_text` 按声明顺序渲染全部任务提示词并断言可通览。
10. F10：`tests/test_capability_claim_binding.py` 与 `tests/test_code_capability_trace.py` 不在 T01 声明写集内（强改会触发 `E_SCOPE_DRIFT`），将在报告中移交督导验收后同步，不作为 worker 缺陷。

按以下格式输出：
- Summary & Verdict（`pass` / `pass-with-notes` / `fail`）
- Counts：`P0: X | P1: Y | P2: Z | P3: W`
- 逐条 Findings（id、severity、lens、file:line、问题与可执行修法）；若 P0/P1/P2 均清零请明确说明。
