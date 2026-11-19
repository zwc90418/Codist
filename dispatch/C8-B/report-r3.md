STATUS: done

七个既有入口在本轮新增了必填关键字 `known_codes`。对照 `HEAD` 扫描生产签名，再在 `tests/` 的 287 个 Python 文件中检查导入别名、模块限定名和函数引用。57 处直接调用均已传入。唯一漏传点是 `tests/test_run_debt.py:290` 的参数化间接调用，现显式传入相邻图纸测试使用的 `KNOWN_REJECT_CODES`。本轮代码改动仅涉及该测试文件。

## 复跑

Python 3.12.9，仓库根目录，`PYTHONPATH=.;src`。

```powershell
& $py -B -m unittest tests.test_run_debt tests.test_drawing_checks tests.test_drawing_audit tests.test_plan_report tests.test_m2_closure tests.test_artifact_closure tests.test_deliverable_trace tests.test_m5b_checks tests.test_drawing_selfproof tests.test_drawing_contract tests.test_multi_drawing tests.test_task_freeze tests.test_review_channel tests.test_code_registry -q
```

```text
----------------------------------------------------------------------
Ran 372 tests in 17.699s

OK
unittest exit=0
```

## ARCH 检查

`& $py -B -m codist.arch check arch/ARCH-0001.md` 修改前后均退出 2，28 条 finding 全文逐项一致，新增 0 条。实测基线是 3 条 `E_ARCH_MODULE_UNMAPPED`、18 条 `E_ARCH_LAYER_IMPORT_INPUT`、1 条 `E_ARCH_PRD_NOT_LATEST` 和 6 条 warning。未归层项由督导在 rev21 处理。

## Git Diff Stat

`git diff --stat -- tests/test_run_debt.py` 输出如下。

```text
 tests/test_run_debt.py | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)
```

全工作区 `git diff --stat` 含既有改动，共 42 个已跟踪文件、514 行新增、840 行删除。`git diff --check -- tests/test_run_debt.py` 通过。

只读评审进程两次在初始化时报 Windows `Access denied`（OS error 5，退出 1），无独立评审结果。
