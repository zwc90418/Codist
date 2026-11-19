# C9-A 第 2 轮只读复审

请复审 `tests/test_audit_fixes.py` 的 `UpstreamPin.test_c3_historical_drawing_pin`。第 1 轮指出 `DRW-0015` 整体回退到已注册 rev2 时，旧断言会接受其 PRD rev22。此次按 P1 处理。请只读核对源码、注册事件和已有证据，避免运行测试套件。

- 核对当前块的 `revision` 和完整 `prd`（id、rev、hash）是否等于账本事件序最后一条匹配 `DRW-0015` 的 `drawing.validated`。账本当前记录为图纸 rev3、PRD rev33。
- 核对 rev2 历史样本是否仍独立取自账本，且保留 `pinned_rev < latest`、账本与注册 JSON 的哈希比对、`prd_hash(machine)` 重算和 CLI 退出码 0 的断言。
- 前后各 6 项测试通过，见 `run/14-c3-r2-before.out` 与 `run/14-c3-r2-after.out`。在同一进程内用 rev2 注册产物替换图纸读取结果，旧断言通过，新断言因 `2 != 3` 失败。见 `run/14-c3-r2-rollback-before.out` 与 `run/14-c3-r2-rollback-after.out`。

请标明 P0/P1/P2、文件行和依据，无问题请给出 `pass`。第 1 轮其余三项的结论见 `codex-r1.md`。
