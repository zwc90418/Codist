# b9-r8 · 里程碑确认时钟

时钟修复已完成，指定回归共 148 例全过。第一条变异的 G7 预期与其覆盖路径冲突。移除影响面门的 `max` 后，新增的授权回拨用例变红，原 G7 仍通过。

## 实现

- `src/codist/milestones.py:805` 在持锁后解析 `--now`，复用影响面门的解析器。带时区的时点取 `max(claimed, tx.moment)`，缺失和格式错误保留原输入，由影响面门返回现有错误。`--help` 同步说明了取时规则。
- `src/codist/registration_transaction.py:49`、`:208` 移除 `moment` 参数，事务在账本锁内取时一次。收据生效点、代签授权和事件 `at` 均使用 `tx.moment`，对应 `registration_transaction.py:129`、`milestones.py:798`、`registration_transaction.py:187`。
- `tests/test_milestones_confirm.py:303` 先证授权在 `--now` 声明的时点有效，再将事务时钟推进到授权过期后，断言确认退 2、报告 `E_MS_ARCH_HOLD` 且账本与产物字节无变化。第 326 行用较晚的 `--now` 正常确认，验证事件 `at` 等于锁内时点，也不同于拒绝用例的早值。

## 回归

| 命令 | 实际结果 |
|---|---|
| `python -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_audit_impact_channel tests.test_arch_impact_channel tests.test_milestones_confirm tests.test_milestones` | 63 例，退出 0 |
| `python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_document_registration_cutover` | 53 例，退出 0 |
| `python -X utf8 -m unittest tests.test_arch_v4_gates tests.test_arch_confirmation tests.test_arch_selection` | 32 例，退出 0 |
| `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | 退出 0，报告 `W_ARCH_PLANNED_MATERIALIZED` 和 `W_ARCH_BUDGET_UNCALIBRATED` |
| `python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .` | `pass`，退出 0 |
| `git diff --check` | 退出 0，有现有工作区文件的 CRLF 转换提示 |

修复前先跑两条新测试和原 G7，三条均红。授权回拨和 G7 都因确认返回 `0` 而预期 `2` 失败，入账测试读到了调用方声明的时间。

## 变异

每项变异在独立 Python 进程内加载，真实确认入口和临时账本照常运行，仓库源码保留修复后的字节。

| 变异 | 实际结果 |
|---|---|
| 只将 `gate_now = max(claimed, tx.moment).isoformat()` 换成 `gate_now = now_arg` | `test_confirm_refuses_to_backdate_an_expired_impact_grant` 因 `0 != 2` 失败，确认误放行且写入事件。`test_g7_plan_uses_locked_clock_for_gate_and_append` 仍通过。两例合跑退出 1。 |
| 仅在 `now_arg is None` 时给影响面门传 `tx.moment.isoformat()`，锁内钟固定在授权有效期内 | `test_missing_clock_still_fails_closed_with_a_grant` 因 `0 != 2` 失败，确认误放行且写入事件。退出 1。 |
| 补证，将收据门的 `at` 换成切点前的 `BEFORE`，保留影响面门的 `max` 和事件的锁内时点 | G7 在 `tests/test_registration_r4.py:250` 因 `0 != 2` 失败，报告显示 `gate.kind=none` 且事件 `at` 仍为 `AFTER`。退出 1。 |

G7 的 `plan_fixture` 使用默认 `level="none"` 的影响面，并单独启用收据门，因此影响面放行与 `gate_now` 无关。G7 的首次拒绝来自 `tx.verify_receipt`，它按 `tx.moment` 判断收据生效。建议用新增回拨用例验证移除 `max`，用原 G7 验证收据门时钟回拨。当前按原变异判据标记阻塞。

已比对 `tests/test_registration_r4.py` 与两个 `tests/test_audit_impact_*.py` 的前后 SHA-256，三者字节一致。Git 操作均为只读。

STATUS: blocked
