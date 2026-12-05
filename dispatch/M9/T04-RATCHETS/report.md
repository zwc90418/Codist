STATUS: done

- `docs/capability-baseline.json` 仅新增 `cli:codist.supervisor#queue` 和 `cli:codist.supervisor#opt:--repair`，均认领到 `REQ-173`。原样保留 470 条旧记录；AST 枚举器不产出 `queue add|drop|list` 子级键，也未发现其他新增开关。
- T04 新增 2 条（REQ-173）：基线 `ratchet.total`、真实枚举计数断言及基线计数断言由 470 改为 472；按完整条目重算 `FROZEN_BASELINE_DIGEST` 为 `b7976d05c85fef9d83d853595d91f023fd09e9fad43d7afe9f34b465d4d611bb`。清单逐项相等、固定计数、固定摘要及认领检查均未放宽。
- `DIRECT_ACCESS_ALLOWLIST` 仅新增 `tests/test_supervisor_queue.py`：T04 队列用例在临时根里直读 `ledger/current.jsonl` 造在途/已终态事实，不触碰仓库账本。

验收收据：

- `run/inventory-before.txt`：修改前完整 AST 清单与差集，新增 2 条、移除 0 条。
- `run/capability-tests.log`：28 项，`exit=0`。
- `run/queue-tests.log`：23 项，`exit=0`。

环境的 `py` 启动器未发现已安装解释器；两组命令以同样的 `-X utf8 -m unittest` 参数直接调用 Python 3.12.9。未运行全量套件，未改 `src/**`、Git 或仓库账本。
