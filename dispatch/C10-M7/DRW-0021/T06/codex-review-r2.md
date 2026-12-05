首轮 3 条 P1 和 1 条 P2 均已修复。本轮复现了 1 条仍会让 doctor 误报绿的 P1。

**P1　`doctor --skills --root` 会把另一棵源码树的模块算进目标根。** `find_spec()` 检查的是当前解释器可见的 `codist`。只读模拟中，目标根保留完整 ARCH，`src/codist/` 存在但缺 `submit.py`，doctor 仍列出 `submit` 并退出 0。应在目标根含 `src/codist/` 时核对该树的模块，并用此例断言 `E_DOCTOR_MISSING`、退出 2。[doctor.py:744](F:/codist/src/codist/doctor.py:744)

- **W-10 / C-10**　`Regression.test_c1` 确实从临时 ARCH 移除 `submit`，并断言错误码、路径和退出码。r2 日志记录按名执行 1/1、整类 8/8 通过。[测试](F:/codist/tests/test_worker_contract.py:3875) · [按名日志](F:/codist/dispatch/DRW-0021/T06/run/r2-W-10.out:1) · [整类日志](F:/codist/dispatch/DRW-0021/T06/run/r2-C-10.out:1)
- **W-11**　实跑确认夹具的单事件封套通过校验，`payload.drawing` 只缺 `rev`。`ledger verify --schema` 报 `E_LEDGER_SCHEMA`，退出 2。[夹具](F:/codist/tests/fixtures/m7/events-bad/ledger/current.jsonl:1)
- **缺 ARCH / 干跑**　含 `src/codist/` 的根缺 ARCH 会报 `E_DOCTOR_MISSING`，无 `src/` 的轻量夹具获豁免。模板明确干跑只由督导或工具写 `dry-run.md`，记 `review=not_applicable`，评审和回执仅限施工轮。[doctor 分支](F:/codist/src/codist/doctor.py:735) · [派工模板](F:/codist/docs/DISPATCH-TEMPLATE.md:63)
- **C-01…C-09**　r2 日志记录 C-01…C-06 共 88 项通过、C-08 退出 0。C-09 本次实跑退出 0。C-07 原日志为零缺口、退出 0，本次因只读环境无法创建临时文件，未能独立确认。[r2 收据](F:/codist/dispatch/DRW-0021/T06/receipt.md:68) · [C-07 原日志](F:/codist/dispatch/DRW-0021/T06/run/C-07.out:3)

REVIEW: block