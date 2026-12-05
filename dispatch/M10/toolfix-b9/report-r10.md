# b9-r10 · 恢复 `check_file` 日期一致性校验

- `check_file` 在读文件和进入事务前，调用 `verdict_day(now, today)` 校验同时传入的两个值。冲突时抛出 `ValueError("today 与 now 的本地日历日不一致")`。只读路径继续使用传入的 `today` 判 RUN-DEBT，注册路径继续使用 `tx.moment.date()`。[输入校验](../../../src/codist/drawing.py#L325) · [注册判定日](../../../src/codist/drawing.py#L406)
- 恢复 `test_machine_checks_reconcile_now_and_today` 中 `check_file` 的 `absent.md` / `stage="list"` 子用例，匹配日期时用现有图纸验证 advisory。[冲突与匹配断言](../../../tests/test_run_debt.py#L284)
- 两处只读测试改为单独注入 `today`，继续验证指定日期。注册日期用例的名称包含 `dates`，使指定过滤命令能选中它。CLI 回归给 `--now` 和 `today` 同一个本地日，保留次日的锁内时点以及注册拒绝后账本和制品的字节比对。[只读 advisory](../../../tests/test_run_debt.py#L276) · [注册与只读日期](../../../tests/test_registration_transaction.py#L124) · [CLI 回归](../../../tests/test_drawing_contract.py#L419)

## 指定判据

按下列顺序对应结果表。

```powershell
python -X utf8 -m unittest tests.test_run_debt tests.test_drawing_contract tests.test_check_registry tests.test_change_dependency_e2e tests.test_baseline_gate
python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_milestones_confirm tests.test_milestones
python -X utf8 -m unittest tests.test_registration_transaction -k dates
python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .
git diff --check
```

| 序号 | 结果 | 退出码 | 输出 |
|---|---|---:|---|
| 1 | 82 例通过 | 0 | [01](run/b9-r10-01-unit-drawing-final.out) |
| 2 | 75 例通过 | 0 | [02](run/b9-r10-02-unit-registration-final.out) |
| 3 | 1 例通过 | 0 | [03](run/b9-r10-03-registration-dates-final.out) |
| 4 | `pass` | 0 | [04](run/b9-r10-04-drawing-check.out) |
| 5 | 无空白错误，有工作区既有 CRLF 转换提示 | 0 | [05](run/b9-r10-05-diff-check.out) |

## 变异证据

- 修复前和在独立 Python 进程中仅移除新增校验后，`python -X utf8 -m unittest tests.test_run_debt -k test_machine_checks_reconcile_now_and_today` 对应的同一子用例均退出 1。执行走到 `absent.md` 的读取并抛出 `FileNotFoundError`。保留变异并给同一路径提供可读图纸时，断言直接报 `ValueError not raised`，退出 1。正常源码复跑退出 0。[修复前](run/b9-r10-red.out) · [移除校验](run/b9-r10-06-mutation.out) · [可读图纸对照](run/b9-r10-08-mutation-readable-source.out) · [复跑](run/b9-r10-07-restored-subtest.out)
- 在独立进程中将注册的 RUN-DEBT 判定日替换为调用方 `today` 后，`python -X utf8 -m unittest tests.test_drawing_contract -k locked_day` 对应的回归报 `0 != 2`，退出 1。正常源码复跑退出 0。[锁内日变异](run/b9-r10-10-mutation-locked-day.out) · [正常复跑](run/b9-r10-09-locked-day-cli.out)

证据文件的 SHA-256 如下，文件位于本报告同级的 `run/`。

```text
6f4c4f661f2ac9ded19edba48cf873ac75ba36e381584a614d78f0f67f540d01  b9-r10-01-unit-drawing-final.out
10ab8f17f4c89f81b025889bd3c15f9dc9f4ef8f0b5ff3751c890397e967a75c  b9-r10-02-unit-registration-final.out
6a5a7e2dc3e21716b6b4ae726a52072edd61509771a2534541fb24f77c0d31ed  b9-r10-03-registration-dates-final.out
e0ba8b72f361b6f4f71dc78a0b7a570475bdd44e176caad604ba134208475403  b9-r10-04-drawing-check.out
1fee806d5a84c101b7ef92038ad89070aaae3b3f33603b6be21c6f23779504fa  b9-r10-05-diff-check.out
17a5adae022272c9a6913410022429dbd3420517e147723d793a4f83d3e9e3b0  b9-r10-06-mutation.out
0defc31e45e067ba9edfecca5bf687f7cd9dd6ab7e1181845759c1509ef5cee0  b9-r10-07-restored-subtest.out
d89a412a94d79da7e53610d0c500be1ef8e0d7c751bc158e9697b2e3b089aa96  b9-r10-08-mutation-readable-source.out
b09737ced1bc9311845c9af107aba337e33a0af48013bdb9918a1162645701d0  b9-r10-09-locked-day-cli.out
bd8a451e2c4e02b4ee1dee7e176f6c521539b04fe66f9df6b8fd48275095e363  b9-r10-10-mutation-locked-day.out
9c958f4371c6aa99e6b4f42e134bfe1f180107849d8594d92925becf62ce397e  b9-r10-red.out
```

`docs/DRAWING-CODES.md`、`tests/test_registration_r4.py`、两份 `tests/test_audit_impact_*.py` 和 `tests/test_arch_v4_gates.py` 的前后 SHA-256 一致。Git 操作均为只读。

STATUS: done
