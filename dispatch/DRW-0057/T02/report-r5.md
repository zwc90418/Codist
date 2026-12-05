# DRW-0057 / T02 r5 回执

忽略子进程的隔离退出不再让外层报成功。四个指定套件共 64 项通过；按图纸声明单跑 C-07，收口执行器实际退出 **0**，`isolation_violation=False`。独立回评未跑，不登记验收。

## 三条行为

| 判据 | 实现与用例 |
|---|---|
| 子进程退出 42，未查收 → 外层失败 | `src/codist/test_isolation.py:136` 检查每个未查收子进程的实际退出码和拒绝标记。`tests/test_m10_runtime.py:126` 的 `test_scoped_child_ignored_exit` 中父 unittest 报 OK，但外层退 42；`test_child_bare_denial_ignored` 验证没有标记的普通子进程退出 42 也失败。最小复现修前为 0、修后为 42。 |
| 显式声明并核对 42 → 外层可以成功 | `src/codist/test_isolation.py:21` 的 `expect_denial(argv)` 仅查收作用域内一次精确匹配的启动，且核对子进程实际退出 42 后才清理该拒绝标记。`test_c07_runs_through_closure` 验证显式内层拒绝查收后 C-07 仍退 0；`test_child_declared_denial` 覆盖普通子进程；`test_scoped_ack_not_reused` 验证另一次相同 argv 的未查收拒绝仍失败。 |
| 子进程实际退出 0，但发生过拒绝 → 外层失败 | `tests/test_m10_runtime.py:132` 的 `test_child_false_success` 核对普通子进程吞掉拒绝后实际退出 0、父 unittest 报 OK，而外层仍因标记退 42。原 `test_child_ignored_exit` 的 OK 与隔离码断言也保留。 |

## 验证命令

以下命令从仓根运行。此环境的 `py` 启动器未发现解释器，使用已安装的 Python 3.12.9：

```powershell
$env:PYTHONPATH = 'src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$Python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'
```

| 命令 | 实测 |
|---|---:|
| `& $Python -X utf8 -m unittest tests.test_m10_runtime` | 0（7 项） |
| `& $Python -X utf8 -m unittest tests.test_supervisor_queue` | 0（12 项） |
| `& $Python -X utf8 -m unittest tests.test_supervisor_wake` | 0（30 项） |
| `& $Python -X utf8 -m unittest tests.test_next_stage` | 0（15 项） |
| `& $Python -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0（施工期警告） |

C-07 单跑命令：从正本取 T02/C-07 的 `run`，原样交给收口实际使用的 `closure._run_command`：

```powershell
@'
from pathlib import Path
from codist import closure, drawing_parse
root = Path.cwd()
drawing, issues = drawing_parse.parse_document((root / 'drawings/DRW-0057.md').read_text(encoding='utf-8'))
assert not issues, issues
task = next(task for task in drawing['tasks'] if task['task_id'] == 'T02')
run = next(step['run'] for step in task['steps'] if step.get('run', {}).get('id') == 'C-07')
receipt = closure._run_command(run, root, {})
print(f"{run['id']}: {run['cmd']}")
print(f"C-07 actual_exit={receipt['actual_exit']} isolation_violation={receipt['isolation_violation']}")
assert receipt['actual_exit'] == run['expect_exit'] == 0, receipt
assert not receipt['isolation_violation'], receipt
'@ | & $Python -X utf8 -
"C-07 verifier exit=$LASTEXITCODE"
```

实测：`C-07: {python} -m unittest tests.test_m10_runtime.RuntimeDefects.test_test_isolation_gate`；`C-07 actual_exit=0 isolation_violation=False`；`C-07 verifier exit=0`。

## 行数与写集

以 UTF-8 `ReadAllLines` 和 Python `bytes.splitlines()` 双算一致；五个未改模块的 SHA-256 与轮前一致。

| 生产文件 | 轮前 | 轮后 | 净变化 |
|---|---:|---:|---:|
| `src/codist/closure.py` | 1469 | 1469 | 0 |
| `src/codist/closure_model.py` | 899 | 899 | 0 |
| `src/codist/test_isolation.py` | 143 | 143 | 0 |
| `src/codist/doctor.py` | 1380 | 1380 | 0 |
| `src/codist/supervisor_wake.py` | 400 | 400 | 0 |
| `src/codist/supervisor_close_packet.py` | 60 | 60 | 0 |

- 本轮只写 `src/codist/test_isolation.py`、`tests/test_m10_runtime.py` 和本回执；未放宽既有断言，未加 `skip` 或 `expectedFailure`。
- **超出写集的改动：无。** 未改正本、账本或门禁日志，未写 Git；共享工作树的已有改动不计入本轮。
- 独立回评留给督导在外层发起；本回执仅记录自证，不声称评审通过。
