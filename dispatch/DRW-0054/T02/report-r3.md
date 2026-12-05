# DRW-0054 / T02 / revision 1 · r3 施工回执

**结论：P1、P2 和 C-06 图纸测试名不匹配已修复。** C-01..C-08 与指定四个套件通过；原 `drawing check` 输出 `pass`，退出 0。三处修复均有实跑反证，全部文件在预算内。待督导发起独立评审。

## 修复、断言与反证

1. **P1｜仓外 spool 前缀。** `src/codist/channel_adapter.py:28` 定义两个固定前缀；`:56` 和 `:291` 在目录创建前把输入解析成常量成员，创建只用已解析的固定值。保留轮次环境的调用接缝及原目录层级；预检套件继续断言正常 probe/dispatch 前缀与仓外父目录。`tests/test_channel_adapter.py:155` 从真实 `round_temp_env` 得到两种轮次对象，分别在执行前把前缀改成指向隔离项目内的绝对路径。断言 `E_FIELD_OUT_OF_RANGE`、`mkdtemp` 和 runner 均零调用。**反证：**将 `:291` 的固定值查找换回直接读取 `scope.prefix`，两个子例各变红，实际均为 `succeeded`、创建 1 次、runner 1 次。
2. **P2｜候选限界。** `src/codist/channel_adapter.py:384` 在打开文件前拒绝负限，`:414` 在候选读取前拒绝负限；`:417`、`:464` 在空白判定前识别超限，不因哨兵范围全空白就回退 stdout。内存与文件统一最多交付 `max_bytes + 1` 字节，保留 `output_file` 来源；未超限的空白输出仍可回退。`tests/test_channel_adapter.py:184` 用同一矩阵断言两种来源形态，覆盖 0、32、恰好上限、`-1`、`-2`、空白哨兵前缀后有正文及正常回退；`:207` 单独断言负限不开文件。**反证：**删 `:414` 的负限守卫，4 个子例失败，其中 `-2` 内存错误交付 `b'xy'`、文件路径调用限读 2 次；删 `:384` 守卫，`-2` 实际打开 1 次并交付整份 `b'xyz'`；取消 `:417`、`:464` 的超限优先，零上限和空白前缀在两种形态均错选 `('stdout', b'Y')`，共 4 个子例失败。以上变异均无测试错误。
3. **C-06｜图纸目标必须是实际定义。** `tests/test_m10_dispatch_wiring.py:1191` 将实际 `def` 改为 `test_dispatch_scan_denies_unreadable_non_runtime`，删除同名赋值别名，保留全部拒绝与对照断言。**反证：**只让图纸校验器读到旧 `def` 加别名，`drawing check` 退出 2，报告 `E_CREATED_COVERAGE /tasks/1/steps/5/run/cmd`，明确指出 AST 缺少该方法；恢复真实定义后退出 0。

反证在独立 Python 进程中替换函数或只替换指定文件的读取结果，不编辑工作树。反证前后源码及受保护文件 SHA-256 一致。

## 行数

| 文件 | r3 开工 | r3 交付 | 上限 |
|---|---:|---:|---:|
| `src/codist/channel_adapter.py` | 475 | **474（减 1）** | 475 |
| `src/codist/worker.py` | 464 | 464 | 489 |
| `tests/test_m10_dispatch_wiring.py` | 1261 | 1259 | 1264 |
| `tests/test_channel_adapter.py` | 757 | 800 | 无新上限 |

PowerShell `ReadAllLines` 与 Python 字节 `splitlines()` 独立复算一致。

## 套件与图纸输出

通过图纸 `{python}` 的原 `-m unittest` 目标逐条执行。系统 `py` 无注册解释器，本验证进程临时将 `py` 绑定到 Python 3.12.9，以 `-X utf8` 运行，设置 `PYTHONPATH=src` 及本机 IANA 时区库。

| 验收命令 | 输出 | 退出 |
|---|---|---:|
| C-01 仓外 spool / 实时日志 / 1 MiB | `Ran 1 test` · `OK` | 0 |
| C-02 逐项预检诊断 | `Ran 1 test` · `OK` | 0 |
| C-03 预检早停 | `Ran 1 test` · `OK` | 0 |
| C-04 仓外 TEMP / 生效棘轮 | `Ran 1 test` · `OK` | 0 |
| C-05 非法环境早拒 | `Ran 1 test` · `OK` | 0 |
| C-06 `test_dispatch_scan_denies_unreadable_non_runtime` | `Ran 1 test` · `OK` | 0 |
| C-07 仓内父目录零创建 | `Ran 1 test` · `OK` | 0 |
| C-08 `tests.test_channel_adapter` | `Ran 16 tests` · `OK` | 0 |

- `tests.test_m10_dispatch_wiring`：`Ran 39 tests` · `OK` · exit 0。较 r2 少 1 次执行仅因删除了被 discovery 重复执行的别名。
- `tests.test_m10_preflight`：`Ran 28 tests` · `OK` · exit 0。
- `tests.test_channel_adapter`：`Ran 16 tests` · `OK` · exit 0，最终复跑同结果。
- `tests.test_worker_contract`：`Ran 182 tests` · `OK (skipped=1)` · exit 0。
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .`：`pass` · exit 0；复跑前后图纸、注册表、当前账本及预检测试 SHA-256 不变。

## 未动项

仅改适配器、两份测试和本回执。未改 `worker.py`、`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`process_tree.py`、`tests/test_m10_preflight.py`、ARCH、图纸、账本或其他 `dispatch/` 文件；保留 r2 已通过的启动早败和反证独立性改动。未暂存或提交，未启动督导、宿主 Goal 或独立评审。
