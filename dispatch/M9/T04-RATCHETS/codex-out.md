`STATUS: done`。两组指定测试分别通过 28 项和 23 项，均为 `exit=0`。

- AST 差集只有 `cli:codist.supervisor#queue` 和 `cli:codist.supervisor#opt:--repair`，均认领到 `REQ-173`。冻结计数从 470 更新到 472，并重算摘要；原有条目、认领和严格断言均未改动。
- `current.jsonl` 白名单仅新增 `tests/test_supervisor_queue.py`，该用例只读取临时根中的账本。

验收见 `dispatch/M9/T04-RATCHETS/report.md:1`，日志已落盘至 `dispatch/M9/T04-RATCHETS/run/`。因 `py` 启动器未找到解释器，两组测试以相同参数直接调用 Python 3.12.9。未跑全量套件，未改 `src/**`，未写 Git 或仓库账本。