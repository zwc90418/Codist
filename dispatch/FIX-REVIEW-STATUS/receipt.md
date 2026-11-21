# FIX-REVIEW-STATUS 验证收据

`py -0p` 未发现解释器，改用已安装的 Python 3.12.9。`$python` 由 `Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'` 解析；从仓库根运行，设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`、`PYTHONIOENCODING=utf-8`，原样合并 stdout 和 stderr。

- `& $python -m unittest tests.test_worker_contract.Teaching -v` → `exit=0`；`dispatch/FIX-REVIEW-STATUS/run/01-teaching.out:12` 运行 8 项，`:14` 为 `OK`，`:7` 记符号链接子用例跳过。
- `& $python -m unittest tests.test_worker_contract -v` → `exit=0`；`dispatch/FIX-REVIEW-STATUS/run/02-worker-contract.out:261` 运行 178 项，`:263` 为 `OK`，`:174` 记同一符号链接子用例跳过。
- `& $python -m codist.closure check --milestone M7` → `exit=0`；`dispatch/FIX-REVIEW-STATUS/run/03-closure-m7.out:2` 缺口 0，`:10` 已收口，`:12` 提示历史摘要差异。未运行 `confirm`。
- 补充复核：`& $python -m codist.closure check --milestone M7 --json` → `exit=0`；`dispatch/FIX-REVIEW-STATUS/run/04-closure-m7-json.out:1796` 为 `ok:true`，`:1793` 的 `gaps` 为空（复算长度 0），`:24` 为 `event_digest_matches:false`。

变更定位：`src/codist/teaching.py:273`（评审状态和轮数），`tests/test_worker_contract.py:3831`（旧形状及新状态断言，先于符号链接用例执行），`docs/WORKER.md:140` 与 `docs/DISPATCH-TEMPLATE.md:29`（状态语义）。未改图纸、RUN10B 或 Git，未运行实验，未发起评审。
