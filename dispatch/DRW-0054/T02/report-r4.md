# DRW-0054 / T02 / revision 1 — r4 施工回执

**结论：r3 剩余 P2 已修。** 两个前缀互换和未知轮次身份都在创建 spool、调用 runner 前返回 `E_FIELD_OUT_OF_RANGE`。两个互换用例分别证明等值守卫不可删。C-01 至 C-08、四个回归套件及图纸检查均有退出 0 的实跑；C-08/适配器套件首轮的 Windows 偶发失败见下。待督导独立评审。

## 改动与反证

- `src/codist/channel_adapter.py:49`：轮次创建时从固定前缀表反查内部 `kind`，通过只读属性暴露；正常 probe、dispatch 的命名和父层级不变。`:288` 从 `kind` 取固定前缀，`:289` 要求对象当前 `prefix` 等于本轮原值，`:294` 将无效 `kind` 的查表异常归为原拒绝码。
- `tests/test_channel_adapter.py:168`（probe→dispatch）和 `tests/test_channel_adapter.py:171`（dispatch→probe）是两个独立用例。每例使用真实轮次对象和隔离的仓外父目录，断言拒绝码、`mkdtemp` 零调用、runner 零调用，轮内只剩预先存在的轮次目录、轮后父目录为空。`tests/test_channel_adapter.py:174` 同样断言未知 `kind` 的结果和零副作用。

`unittest -v` 实跑（`status` 元组依次为 `ok, terminal, error, mkdtemp 次数, runner 次数`）：

| 用例 | 正常实现 | 仅移除等值守卫 |
|---|---|---|
| `test_execute_rejects_probe_prefix_swapped_to_dispatch` | `ok` | `FAIL`，实际 `(True, 'succeeded', '', 1, 1)` |
| `test_execute_rejects_dispatch_prefix_swapped_to_probe` | `ok` | `FAIL`，实际 `(True, 'succeeded', '', 1, 1)` |
| `test_execute_rejects_unknown_round_kind` | `ok` | 未列入本次反证 |

正常实现：`Ran 3 tests in 0.018s`、`OK`、exit 0。预期拒绝元组为 `(False, 'rejected', 'E_FIELD_OUT_OF_RANGE', 0, 0)`。反证只在独立 Python 进程中移除 `:289` 的等值守卫并替换 `execute`，保留身份查表；`Ran 2 tests in 0.016s`、`FAILED (failures=2)`、exit 1，无测试错误，源文件 SHA-256 不变。r3 原实现下两个互换也各实测出同一成功元组。

## 行数

| 文件 | 开工 | 交付 | 上限 |
|---|---:|---:|---:|
| `src/codist/channel_adapter.py` | 474 | **475（+1）** | 475 |
| `tests/test_channel_adapter.py` | 800 | 826 | 无新上限 |
| `tests/test_m10_dispatch_wiring.py` | 1259 | 1259 | 1264 |

PowerShell `ReadAllLines()` 与 Python `bytes.splitlines()` 独立复算一致；`git diff --check` 通过。

## 套件与图纸输出

逐条读取 `drawings/DRW-0054.md:499` 起 T02 的原 `run.cmd`，用 Python 3.12.9 代入 `{python}` 并加 `-X utf8`。系统 `py` 无注册解释器，本验证进程临时绑定到现有 Python，并设置 `PYTHONPATH=src` 与本机 IANA 时区库。

| 原命令 | 输出 | 退出 |
|---|---|---:|
| C-01 仓外 spool / 实时日志 / 1 MiB | `Ran 1 test` · `OK` | 0 |
| C-02 逐项诊断 | `Ran 1 test` · `OK` | 0 |
| C-03 预检早停 | `Ran 1 test` · `OK` | 0 |
| C-04 仓外 TEMP / 生效棘轮 | `Ran 1 test` · `OK` | 0 |
| C-05 非法环境早拒 | `Ran 1 test` · `OK` | 0 |
| C-06 非运行时目录不可读 | `Ran 1 test` · `OK` | 0 |
| C-07 仓内父路径零创建 | `Ran 1 test` · `OK` | 0 |
| C-08 `tests.test_channel_adapter` | 隔离复跑：`Ran 19 tests in 3.884s` · `OK` | 0 |

- `tests.test_m10_dispatch_wiring`：`Ran 39 tests in 74.313s` · `OK` · exit 0。
- `tests.test_m10_preflight`：`Ran 28 tests in 4.597s` · `OK` · exit 0；原 probe/dispatch 命名与父层级断言通过。
- `tests.test_channel_adapter`：单独复跑 `Ran 19 tests in 3.436s` · `OK` · exit 0。
- `tests.test_worker_contract`：`Ran 182 tests in 32.665s` · `OK (skipped=1)` · exit 0。
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .`：`pass` · exit 0；复跑同结果。

C-08 与适配器套件的首轮均 exit 1：既有 `test_offline_adapter_contract_custom_cli_and_process_tree` 超时用例预期 `process_timeout`，实际 `process_launch_failed`，与此前回执记录相同。后续分别隔离复跑原命令均通过；未修改该断言或进程树逻辑。

## 未动项

只改适配器、它的单元测试和本回执。未改 `worker.py`、`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`process_tree.py`、预检/派工接缝测试、ARCH、图纸、账本或其他 `dispatch/` 文件。隔离复验前后对 34 个受保护路径复核 SHA-256，一致。未暂存、提交或发起评审。
