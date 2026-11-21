# RUN10-FIX r2 收据

`py --version` 退出 1（无已注册解释器）。下表用现有 Python 3.12.9（`$python`）执行同样的模块命令；`PYTHONPATH=src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`。证据文件为标准错误与标准输出的 UTF-8 捕获。

| 命令 | 退出码 | 输出（相对此目录） | 文件字节 SHA-256 |
| --- | --- | --- | --- |
| `& $python -m unittest tests.test_worker_contract.Teaching -v` | 0 | `run/05-teaching-r2.out`（8 项） | `7d85f0b3fef82bce19eb2313604e8bb9f147ec314f8a5007438a6d6f7519f4ea` |
| `& $python -m unittest tests.test_worker_contract -v` | 0 | `run/06-worker-contract-r2.out`（178 项） | `5351d6ffd90f726611685a9397394465dd944c54f6a43452e2163ff5e3e4a5ea` |

两次均为 `OK (skipped=1)`；仅跳过同一个根外符号链接子用例（`symlink unavailable`）。

用 `Get-FileHash -Algorithm SHA256 -LiteralPath` 和 Python `hashlib.sha256` 分别复算证据与夹具文件字节，结果一致；夹具声明的三个哈希均匹配。另用 PowerShell 过滤与 Python 分列核对日志，均为 10 次调用、3 次非零。

| 路径（相对 `tests/fixtures/worker/teaching/`） | 文件字节 SHA-256 |
| --- | --- |
| `dispatch/RUN10/run.json` | `44988ec1d1610fc0c54a6291d6a706a6b98834efcdd4071ce260f6734a985e07` |
| `dispatch/RUN10/run/gates.log` | `b1bb1441774c941b19ee6a13f5a1fa95bda013c6d9fa6bb6eb76ff62c669eff4` |
| `dispatch/RUN10/worker-report.md` | `3c9ad58142c852f32c655dadd6632001bb687d8c5482780ea457883a88a7271d` |
