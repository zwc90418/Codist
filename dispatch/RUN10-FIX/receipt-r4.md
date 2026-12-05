# RUN10-FIX r4 收据

当前环境的 `py --version` 退出 112（无已注册解释器）；下表用现有 Python 3.12.9（`$python`）执行相同模块命令。环境：`PYTHONPATH=src`、`PYTHONUTF8=1`、`PYTHONDONTWRITEBYTECODE=1`。

| 命令 | 退出码 | 证据（相对此目录） | 证据字节 SHA-256 |
| --- | --- | --- | --- |
| `& $python -m codist.arch check arch/ARCH-0001.md` | 0 | `run/09-arch-r4.out` | `97d855ad7ae8ddbff4d1f88b5688dae0b3390c154815a571a496fa84330e92db` |
| `& $python -m codist.portability check --all` | 0 | `run/10-portability-r4.out` | `73e1c351e5c79bfce9beb4c82d81c96053fb542d481fffcb4603da888bf9fa34` |
| `& $python -m unittest tests.test_worker_contract.Teaching -v` | 0 | `run/11-teaching-r4.out` | `2da2a8fb7aa4610ab2b7f434ef4e5295f51b57e560083bcde60dcc02e65b5060` |
| `& $python -m unittest tests.test_worker_contract -v` | 0 | `run/11-worker-contract-r4.out` | `c9d56b4f365f717cc255ba027404a8cd828c8cec653f224e6171cde3161bc0a3` |
| `& $python -c ...`（完整命令见证据首行） | 0 | `run/11-teaching-lines-r4.out` | `985a42258c2575af4ae60a5e881952d138bf0669077007d03eebeb9e93d0399a` |

- 架构只报 `W_ARCH_RATCHET_APPROVED`（2 条）和 `W_ARCH_BUDGET_UNCALIBRATED`（1 条）。可移植性门禁无新增问题。
- `len(open("src/codist/teaching.py", encoding="utf-8").read().splitlines())` 从 432 降到 398；逐行迭代复算也是 398。忽略位置属性的 AST 指纹一致，Windows 路径值独立复核不变。
- 两组测试分别运行 8 项和 178 项，均为 `OK (skipped=1)`，现有拒绝断言未改。

下表与证据哈希均由 `Get-FileHash` 与 Python `hashlib.sha256` 交叉复算；三份 RUN10 绑定文件与 r3 的字节哈希一致。

| 文件（相对仓库根） | 文件字节 SHA-256 |
| --- | --- |
| `src/codist/teaching.py` | `ce98dd19b200ebf9987727f15022dc75ec55c0b1c4cd48fef9807ecfe461cece` |
| `tests/test_worker_contract.py` | `99ca7ed78ab06a0d2504b5debcdf8e45696d9049cb1326beb64462a4363d0c78` |
| `tests/fixtures/worker/teaching/dispatch/RUN10/run/gates.log` | `abfffceee9e08c3c96ec9a7c16776165b3ce08e5d156a61e7b6f7a80f08768d8` |
| `tests/fixtures/worker/teaching/dispatch/RUN10/run.json` | `d8a6f2b6cd742325b6d7a4b6794ee25c530550d529832cb4c16ba683022763d3` |
| `tests/fixtures/worker/teaching/dispatch/RUN10/worker-report.md` | `3c9ad58142c852f32c655dadd6632001bb687d8c5482780ea457883a88a7271d` |
