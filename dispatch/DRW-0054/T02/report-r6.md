# DRW-0054 / T02 / revision 1 — r6 施工回执

**结论：r5 剩余 1 条 P2 已修，待独立复评。** 三条新用例均在创建 spool 前拒绝；仅移除类型检查后三条均变红。适配器仍为 475 行，合同要求的八条原命令、三个回归套件及图纸检查均退出 0。

## 改动

- `src/codist/channel_adapter.py:267` 只改一行：保留活动轮次查表和对象身份判断，先以 `type(...) is str` 的确切类型要求校验 `env.kind`、`env.prefix`，再比较快照；不改变原拒绝码。`src/codist/channel_adapter.py:289` 仍从快照取创建前缀。

## 三例与反证

三个用例分别在真实、仍活动的 probe 上只替换一个字段。元组为 `(ok, terminal, error, mkdtemp 次数, runner 次数)`；`mkdtemp` 计数只覆盖 `execute`。用例同时检查轮内仅有原轮次目录，退出后外部父目录为空。

| 用例 | 修复后实跑 | 仅删类型检查后实跑 |
|---|---|---|
| `tests/test_channel_adapter.py:180`：`prefix = ANY` | `(False, 'rejected', 'E_FIELD_OUT_OF_RANGE', 0, 0)` | `(True, 'succeeded', '', 1, 1)` |
| `tests/test_channel_adapter.py:183`：`kind = ANY` | `(False, 'rejected', 'E_FIELD_OUT_OF_RANGE', 0, 0)` | `(True, 'succeeded', '', 1, 1)` |
| `tests/test_channel_adapter.py:186`：`prefix = Prefix('codist-probe-')`，`Prefix` 继承 `str` | `(False, 'rejected', 'E_FIELD_OUT_OF_RANGE', 0, 0)` | `(True, 'succeeded', '', 1, 1)` |

正常版 3 例通过（exit 0）；反证版 3 例均为断言失败、零运行错误（exit 1）。反证在独立 Python 进程中按磁盘源码编译，只从 `execute` 去掉两个类型检查，不改用例或磁盘文件；两次运行的适配器 SHA-256 均为 `b55b17b68dbda8ac7a620adf4367c0aeede2f1bb662bc506b8ce22c973352941`。移除新增条件后的源码 SHA-256 与 r5 基线一致。

## 行数

- `src/codist/channel_adapter.py:1`：475 → **475 / 475**。
- `tests/test_channel_adapter.py:1`：829 → **841**，无新上限。
- Python `bytes.splitlines()`、`rg -c '^'` 与 PowerShell `ReadAllLines()` 复算一致；两处代码文件 `git diff --check` 退出 0。

## 套件与图纸

以下选择器各自以 `py -X utf8 -m unittest` 执行。由于启动器未注册解释器，本次仅在验证进程将 `py` 指向本机 Python 3.12.9，并设置 `PYTHONPATH=src`；未更改系统配置。

| 门禁 | 原测试选择器 | 实跑 |
|---|---|---|
| C-01 | `tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_spool_is_external_and_logs_remain_readable` | 1 例通过，exit 0 |
| C-02 | `tests.test_m10_preflight.Preflight.test_preflight_reports_each_item` | 1 例通过，exit 0 |
| C-03 | `tests.test_m10_preflight.Preflight.test_preflight_blocks_channel` | 1 例通过，exit 0 |
| C-04 | `tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit` | 1 例通过，exit 0 |
| C-05 | `tests.test_m10_preflight.Preflight.test_invalid_env_rejected_before_fake_or_io` | 1 例通过，exit 0 |
| C-06 | `tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_scan_denies_unreadable_non_runtime` | 1 例通过，exit 0 |
| C-07 | `tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_rejects_unsafe_spool_parent` | 1 例通过，exit 0 |
| C-08 | `tests.test_channel_adapter` | 23 例通过，exit 0 |

- 完整套件另行实跑：`tests.test_m10_dispatch_wiring` 39 例、`tests.test_m10_preflight` 28 例、`tests.test_channel_adapter` 23 例，全部通过，均 exit 0。
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .`：输出 `pass`，exit 0。

## 未动项

本轮只改适配器、适配器测试并新增本回执。未改督导、计划、账本、提交、预检、评审、进程树模块，两份接缝测试、ARCH、图纸、账本及其余派工文件；未暂存或提交。
