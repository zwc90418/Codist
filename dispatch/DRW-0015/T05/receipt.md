# DRW-0015 T05 收据 — prd confirm 摘要重算与拒收

- 图纸：`DRW-0015` rev2（seq188）；任务 T05（build），AC-129 / REQ-105。
- 执行时间：2026-11-07；`py -3`；`$env:PYTHONPATH=F:\codist\src`。

## 1 逐条运行

| step | 命令 | 实际退出码 | 关键 stdout/stderr |
|---|---|---|---|
| C-01 | `py -3 -m codist prd confirm prd/PRD-0001.md` | **0** | `PRD-0001 rev22 已确认（未改动）：digest=1fd5189e… prd_hash=82003cb6…` |
| C-02 | `py -3 -m unittest tests.test_prd_confirm` | **0** | `Ran 5 tests … OK` |
| C-03 | `py -3 -m unittest tests.test_prd_confirm_mismatch` | **0** | `Ran 3 tests … OK` |
| C-04 | `py -3 -m unittest tests.test_prd_confirm_idempotent` | **0** | `Ran 2 tests … OK` |

## 2 摘要与不变量

- `prd_schema.confirmation_hash(block)` 重算 `prd_digest(requirements, acceptance)`；
  真实 rev22 重算值为 `1fd5189e1f133ed4d28775bf921b7a51b4d7f43452c446be0efa243281cf9d74`，
  与 `confirmation.digest` 一致；`prd_hash` 仍为 `82003cb6…`。
- 已有摘要与重算值不符时抛 `ConfirmationMismatch`；CLI 打印
  `E_CONFIRMATION_MISMATCH` 到 stderr 并退 2，原文件字节不变。
- 重复确认返回 `already=True`、不写盘；`tests/test_prd_confirm_idempotent.py`
  断言第二次运行前后字节完全一致，`confirmation` 只有一份。
- 写盘只替换 `codist-prd` 围栏内的 JSON，围栏外正文逐字保留；临时文件 + `os.replace`。

## 3 改动文件

- 修改 `src/codist/prd.py`（`confirm` 子命令 / `prd#confirm` 符号）、
  `src/codist/prd_registration.py`（`write_confirmation`）、
  `src/codist/prd_schema.py`（`confirmation_hash`）。
- 新增 `tests/test_prd_confirm.py`、`tests/test_prd_confirm_mismatch.py`、
  `tests/test_prd_confirm_idempotent.py`。
- 未改真实 `prd/PRD-0001.md`（确认前 sha256 `ac4182c9…`，确认后相同）。
