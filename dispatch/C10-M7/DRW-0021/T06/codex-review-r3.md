r2 的目标根 P1 已修复，未发现新的 P0/P1。

- 目标根含 `src/codist/` 时，doctor 用 `is_file()` 逐一核对五个 `.py` 文件。保留完整 ARCH、仅删除目标根的 `submit.py` 后，r3 日志记录单条 `E_DOCTOR_MISSING: src/codist/submit.py`，退出 2。无该目录的轻量夹具仍走 `find_spec()`。[实现](F:/codist/src/codist/doctor.py:745) · [缺文件日志](F:/codist/dispatch/DRW-0021/T06/run/r3-doctor-missing-submit.out:2) · [回退测试](F:/codist/tests/test_worker_contract.py:3934)
- 仓库根 `doctor --skills` 列出 `channel_probe submit activation dry_run teaching`，退出 0。C-10 的 `Regression` 9/9 通过，包含 W-10 的 ARCH 缺 `submit` 和 W-11 的激活事件缺 `rev` 两个反例。[仓库根日志](F:/codist/dispatch/DRW-0021/T06/run/r3-doctor-skills.out:11) · [C-10 日志](F:/codist/dispatch/DRW-0021/T06/run/r3-regression.out:4)
- 本次只读复审核对了代码和落盘日志。C-01…C-06 在 r2 共 88 项通过，C-07、C-09 的既有记录均退出 0，C-08 有 r3 记录。未见退化迹象。[收据](F:/codist/dispatch/DRW-0021/T06/receipt.md:68)

REVIEW: pass