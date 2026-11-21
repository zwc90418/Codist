# RUN10-FIX r3 收据

`py --version` 退出 1（无已注册解释器），改用现有 Python 3.12.9（`$python`）执行相同模块命令。环境：`PYTHONPATH=src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`。

| 命令 | 退出码 | 输出（相对此目录） | 文件字节 SHA-256 |
| --- | --- | --- | --- |
| `& $python -m unittest tests.test_worker_contract.Teaching -v` | 0 | `run/07-teaching-r3.out`（8 项） | `c139a0457b05c42b5dc45c7140c17156b42422018306779a792713cec4f2fde7` |
| `& $python -m unittest tests.test_worker_contract -v` | 0 | `run/08-worker-contract-r3.out`（178 项） | `9310a46aaaf1aabc0c2133161276ad2eeae2d8e46dc89695714951e04a94842b` |

`tests.test_worker_contract.Teaching.test_c5` 的 `counts zero and nonzero calls with codes` 子用例确认：带 `codes` 的两行均计入，且只有一行计作非零；保留无 `exit=` 的拒绝断言，并覆盖空命令及非法退出码后缀。两组均为 `OK (skipped=1)`，仅跳过同一个根外符号链接子用例（当前环境不支持）。

用 PowerShell 分列与 Python 分列分别复算：RUN10 夹具为 10 次调用、3 次非零；零与非零行各有 `codes` 示例。下表为 r3 夹具的实际字节 SHA-256（替代前两版收据中的历史值）；`Get-FileHash` 与 `hashlib.sha256` 复算一致，均匹配绑定值。

| 路径（相对 `tests/fixtures/worker/teaching/`） | 文件字节 SHA-256 |
| --- | --- |
| `dispatch/RUN10/run/gates.log` | `abfffceee9e08c3c96ec9a7c16776165b3ce08e5d156a61e7b6f7a80f08768d8` |
| `dispatch/RUN10/run.json` | `d8a6f2b6cd742325b6d7a4b6794ee25c530550d529832cb4c16ba683022763d3` |
| `dispatch/RUN10/worker-report.md` | `3c9ad58142c852f32c655dadd6632001bb687d8c5482780ea457883a88a7271d` |
