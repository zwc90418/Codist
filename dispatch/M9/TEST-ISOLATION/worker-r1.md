root agent idle; waiting up to 1h0m0s for 1 background task(s)
I have implemented the DSH environment scrubbing across the 4 test files (`tests/__init__.py`, `tests/support.py`, `tests/test_supervisor_loop.py`, and `tests/test_supervisor_wake.py`). The targeted unit tests and 13 M8 gates are now running; I will proceed to self-review once they finish.
Verification gates passed (38/38 unit tests OK, `run/supervisor` does not exist, all 13 M8 gates green). I have written [review-task.md](file:///F:/codist/dispatch/M9/TEST-ISOLATION/review-task.md) and launched independent self-review round 1 via `scripts/review.py`. Waiting for the review to complete before writing the final report.
**结论：已完成（`STATUS: done`）**，所有 5 条验收判据通过，独立自评审 r1 **PASS**（`P0: 0, P1: 0, P2: 0, P3: 1`），报告已落盘至 [report.md](file:///F:/codist/dispatch/M9/TEST-ISOLATION/report.md)。

### 改动清单（仅白名单 4 个测试文件，未碰 `src/**`、未写 Git）
- [tests/__init__.py](file:///F:/codist/tests/__init__.py#L15-L21)：包导入期清空 `DSH_WEB_URL` / `DSH_HOME` / `DSH_SESSION_ID`，并注释注明测试隔离口径。
- [tests/support.py](file:///F:/codist/tests/support.py#L20-L50)：导出 `DSH_ENV_KEYS`、`scrub_dsh_env(env)` 与 `assert_no_live_dsh(env=None)`（兼容 Windows 大小写键）。
- [tests/test_supervisor_loop.py](file:///F:/codist/tests/test_supervisor_loop.py#L20-L26)：`_subprocess_env()` 改为 `scrub_dsh_env(os.environ.copy())`，并补充 `test_subprocess_env_scrubs_dsh_vars`（[L232-L242](file:///F:/codist/tests/test_supervisor_loop.py#L232-L242)）。
- [tests/test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L567-L607)：新增独立于 `Fixture` 的 `DshIsolation`，覆盖净化后进程内 `dsh_transport() is None` + 三键为空、新子进程注入三键后 `import tests` 自动清空以及辅助函数边界；既有 `PushDelivery` 语义不变。

### 验收与自评审摘要
- **判据 1**：`tests.test_supervisor_loop` + `tests.test_supervisor_wake` 38 tests 全绿（`exit=0`），见 [gates.log](file:///F:/codist/dispatch/M9/TEST-ISOLATION/run/gates.log#L9-L12)。
- **判据 2**：`DSH_` 在 `tests/__init__.py` 与 `tests/support.py` 均有命中。
- **判据 3**：真仓根目录 `Test-Path run\supervisor` 为 **`False`**（[gates.log](file:///F:/codist/dispatch/M9/TEST-ISOLATION/run/gates.log#L13)）。
- **判据 4**：`dispatch/M9/gates.py --milestone M8 --no-suite` 13 条全 `exit=0`（`ALL GREEN`，[gates.log](file:///F:/codist/dispatch/M9/TEST-ISOLATION/run/gates.log#L14-L29)）。
- **判据 5**：本单修改的已跟踪文件仅上述 4 个 `tests/` 文件（未动派工前工作树已有的 2 处 `dispatch/M9/` 督导文件）。
- **自评审**：[review-r1.md](file:///F:/codist/dispatch/M9/TEST-ISOLATION/review-r1.md)（`gpt-6.2-astra`）结论 **PASS**，`P0: 0, P1: 0, P2: 0, P3: 1`（1 条非阻断 P3：`test_supervisor_loop.py:801` 的 `git_env` 卫生建议，已记入报告遗留项）。
