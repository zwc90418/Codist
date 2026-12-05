# DRW-0057 / T01 返工回执（r4，2026-12-01）

**结论：只新增一条反例，未改生产实现。** `test_startup_reconcile_does_not_retry_non_contention_lock_error`（`tests/test_m10_rituals.py:294`）复用原争锁用例的孤儿派工夹具，通过同一个 `SupervisorLoop.run()` 入口，在恢复阶段对系统取锁注入 `OSError(errno.EIO, ...)`。既有用例的断言不变。

## 四项断言

- 取锁仅一次：`tests/test_m10_rituals.py:302`，`acquire.assert_called_once()`。
- 零延时、零退避：`tests/test_m10_rituals.py:303`，`sleep.assert_not_called()`。
- 原异常原样传出：`tests/test_m10_rituals.py:300` 要求 `OSError`，`tests/test_m10_rituals.py:304` 核对异常实例同一性。
- 账本文件集与字节不变：`tests/test_m10_rituals.py:299` 保存相对路径到字节的映射，`tests/test_m10_rituals.py:305` 完整比对。

## 命令与退出码

- `py -X utf8 -m unittest tests.test_m10_rituals` → exit 0（11 条全绿）。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0（`W_ARCH_BUDGET_UNCALIBRATED`）。
- 额外验证：仅在内存中将 `EIO` 加入取锁重试条件，新用例因收到 `LedgerBusy` 而失败；变异验证脚本 exit 0，生产文件未改。

## 行数

| 文件 | 前 → 后（净变化） |
| --- | ---: |
| `tests/test_m10_rituals.py`（T01 新测试模块，上限 400） | 340 → 360（+20） |
| `src/codist/supervisor_loop.py`（未改） | 400 → 400（0） |

工作区只改测试与本回执，未写 `prd/`、`arch/`、`drawings/`、`ledger/` 或 `reviews/`。
