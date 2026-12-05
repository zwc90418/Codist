**STATUS: blocked** — 已写入 `dispatch/DRW-0048/repair-blocked.md:1`。PRD rev50、ARCH rev51、plan rev34 均已核对，三项检查退出 `0`。

- `ledger_shapes.py` 需要 T01/T02/T03 修改，`worker.py` 需要 T03/T04 修改。内存复现均触发 `E_OWNER_DUPLICATE`；`depends_on` 不会转移模块写权。
- T03 所需的 `supervisor_judge.py` 仍命中图纸禁写规则。
- rev1 的 `drawing check --stage list` 退出 `2`，仅报 `E_DECISION_MISSING /prd`。本轮仅新增阻塞报告，未改图纸、干跑或占位，未注册或执行 Git 写操作。

**下一步**：请督导为两个共享文件各指定一个写入任务，并明确 `supervisor_judge.py` 的禁写例外，再继续 rev2。