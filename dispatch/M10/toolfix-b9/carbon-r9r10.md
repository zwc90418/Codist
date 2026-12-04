**r9–r10 增量复审通过。** R1–R4 均满足，未发现 P0/P1。运行验证使用内存文件系统和进程内互斥锁，未改工作区、Git 或项目账本。

1. **R1 通过。** 独立调用 `check_file`，设 `today=2026-12-30`、债务到期日为 `2026-12-31`、锁内日为 `2027-01-03`。只读检查返回 `[]`，注册返回 `E_RUN_DEBT_EXPIRED/block`。拒绝前后均为 **2 条事件**，账本字节及 `drawings/*.json` 的文件名、字节全部相同，含 `DRW-0042.json`、`RUN-DEBT.json` 和 `REGISTRY.json`。反向对照也通过：锁内日取到期前、`today` 取到期后，同一候选成功注册，事件数从 2 增至 3。[drawing.py:406](F:/codist/src/codist/drawing.py:406) · [drawing.py:422](F:/codist/src/codist/drawing.py:422) · [registration_transaction.py:213](F:/codist/src/codist/registration_transaction.py:213)

2. **R2 通过。** 逐条对照 `git show HEAD:tests/test_run_debt.py`，两个单例均通过。一致性校验元组保留了 `drawing.check_file`、`drawing.validate_machine`、`run_checks` 三项。日期冲突时，`check_file` 仍传入 `absent.md`，断言仍为 `assertRaisesRegex(ValueError, "today 与 now 的本地日历日不一致")`；日期匹配时仍读取有效图纸，并要求恰好一条 advisory。改名后的只读用例也保留了 advisory 数量和排除 `E_MACHINE_RUN_NOT_ASSERTING` 的断言，并新增排除 `E_RUN_DEBT_EXPIRED` 的断言。[test_run_debt.py:276](F:/codist/tests/test_run_debt.py:276) · [test_run_debt.py:289](F:/codist/tests/test_run_debt.py:289) · [test_run_debt.py:294](F:/codist/tests/test_run_debt.py:294)

3. **R3 通过。** 缺少 `current.jsonl` 时，分别构造 `.lock/residue`、残留 `HEAD.json`、残留空 `archive/`，三次调用 `verified_events()` 均得到 `E_SEGMENT_TAMPERED`。仅有普通 `.lock` 文件时返回 `[]`；模拟 `.lock` 为指向普通文件的符号链接时同样拒绝。[ratchet_inputs.py:54](F:/codist/src/codist/ratchet_inputs.py:54) · [test_ledger.py:36](F:/codist/tests/test_ledger.py:36)

4. **R4 通过。** 在需要判定授权有效期的 `confirm` 路径，缺 `--now` 返回 **2**，诊断含「未注入时钟」；显式 `--now ""` 也返回 **2**，诊断含「注入时钟 `''` 不可判定」。合法值按 `max(claimed, tx.moment)` 判定：回拨无法挽回已过期授权，前推越过到期点会拒绝。成功对照中，锁内为 `00:00Z`、声明为同日 `23:00Z`，`milestones.confirmed.at` 记录为锁内的 `00:00Z`。[milestones.py:805](F:/codist/src/codist/milestones.py:805) · [arch_impact.py:1025](F:/codist/src/codist/arch_impact.py:1025) · [registration_transaction.py:187](F:/codist/src/codist/registration_transaction.py:187) · [registration_transaction.py:201](F:/codist/src/codist/registration_transaction.py:201)

VERDICT: pass