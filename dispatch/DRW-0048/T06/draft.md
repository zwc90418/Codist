STATUS: draft

## 夹具修复

`test_m9_all_16_tasks_fit_l1_and_prepare_cleanly` 在每个子例的临时工作区中，从当前任务的 `declarations.modified` 和 `declarations.created` 取路径，在 `worker.prepare()` 前创建对应的空文件。例如，`DRW-0027/T03` 补了 `src/codist/drawing_relations.py`。按声明条目计，`DRW-0027`、`DRW-0028`、`DRW-0029`、`DRW-0030` 分别补了 `modified/created` 2/1、21/4、8/6、10/5，共 41/16 条；这些路径在真仓库中均存在。

修复前，目标测试复现 12 个子例因缺失 `modified` 源文件而报错；修复后，16 个子例均通过。`write-set-margin` 仍读取真实存在的文件并测得 0 行；缺失 `modified` 源文件仍会被拒绝。未改生产代码、预检判据或测试断言，未加跳过。

## 验证

使用 Python 3.12.9，`PYTHONPATH=src`。日志在 `run/DRW-0048-T06/`。

| 命令 | 结果 | 日志 |
| --- | --- | --- |
| `<py> -X utf8 -m unittest tests.test_worker_contract -v` | 退出 0；182 例，0 error / 0 failure；1 个既有子例因环境跳过 | `test_worker_contract.log` |
| `<py> -X utf8 -m unittest tests.test_m10_preflight -v` | 退出 0；28/28 | `test_m10_preflight.log` |
| `<py> -X utf8 -m unittest tests.test_worker_entry -v` | 退出 0；27/27 | `test_worker_entry.log` |
| `<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` | 退出 0；`pass` | `drawing-check.log` |
| `git status --porcelain -- tests/test_worker_contract.py` | ` M tests/test_worker_contract.py` | `git-status.log` |

既有跳过是 `Teaching.test_c5` 的外部符号链接子例；本环境创建符号链接返回 `WinError 1314`。未写 `report.md`，未执行 Git 写操作。
