# b9-r10：把 `check_file` 的 now/today 一致性校验补回来（只此一处）

r9 为了修 P1-N5（注册用锁内日判 RUN-DEBT），把 `check_file` 里 `now` 与 `today` 的一致性校验一起拿掉了，
并删掉了 `tests/test_run_debt.py` 里原本断言「`check_file` 在 `now`/`today` 冲突时抛 `ValueError`」的那条子用例。
**那是既有契约，不许删。** 本轮把它补回去，同时保住 r9 的新语义。

## 现状（别改错方向）

- 载入 `today` 的 `verdict_day(now, today)` 现在只在不注册的路径上跑；
- 注册路径里 `now` 被 `tx.moment` 覆盖，`today` 只当 RUN-DEBT 判定日传给 `validate_machine(run_debt_day=...)`；
- P1-N5 的修法（注册按 `tx.moment.date()` 判到期）**保留不动**。

## 修法

在 `check_file` **进入事务之前**，若 `now` 与 `today` 都显式给出，做一次一致性校验、冲突就抛同一个 `ValueError`：

```python
if now is not None and today is not None:
    verdict_day(now, today)      # 只校验，不改变 today 的后续用途
```

要求：
- 这条校验**不改变** `today` 的用途（它仍是 RUN-DEBT 判定日），也不改变注册时用锁内日判到期的新行为；
- `register=False` 时行为与现在一致（本来就会校验）；
- 抛错文案保持 `today 与 now 的本地日历日不一致`。

## 恢复被删的断言

`tests/test_run_debt.py` 的 `test_machine_checks_reconcile_now_and_today` 里，把 `drawing.check_file` 这个被测入口加回元组
（沿用原来的 `(self.root / "absent.md",)` 与 `{"stage": "list"}` 形态），使「`check_file` 在冲突日期上抛 `ValueError`」重新被断言。

## 判据

```powershell
python -X utf8 -m unittest tests.test_run_debt tests.test_drawing_contract tests.test_check_registry tests.test_change_dependency_e2e tests.test_baseline_gate
python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_milestones_confirm tests.test_milestones
python -X utf8 -m unittest tests.test_registration_transaction -k dates
python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .   # pass
git diff --check   # 0
```

变异证据：把新加的一致性校验注掉 → 恢复的那条子用例必须变红（`ValueError` 不再抛）。

## 交回

报告写 `dispatch/M10/toolfix-b9/report-r10.md`。`docs/DRAWING-CODES.md`、`tests/test_registration_r4.py`、
`tests/test_audit_impact_*.py`、`tests/test_arch_v4_gates.py` 一个字都不许改。结尾 `STATUS: done | blocked`。
