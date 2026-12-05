# toolfix-b9 · 增量复审（仅 r9–r10，判据 R1–R4）

只读评审。不改文件、不写 Git、不碰账本。允许 `git diff`、读文件、跑单个用例。

## 对象

`dispatch/M10/toolfix-b9/` 的 r9（`report-r9.md`）与 r10（`report-r10.md`）两轮，起因是 `carbon-r5r8.md` 的
P1（N5 注册可沿用历史 RUN-DEBT 判定日）、P2（`.lock/` 目录、`--now ""`），以及我随后发现 r9 顺手删掉了一条既有断言。

改动文件只有四处：`src/codist/drawing.py`、`src/codist/ratchet_inputs.py`、`src/codist/milestones.py`、`tests/test_run_debt.py`
（另加 `tests/test_drawing_contract.py`、`tests/test_registration_transaction.py`、`tests/test_milestones_confirm.py`、`tests/test_ledger.py` 的新增用例）。

## 判据

**R1 注册路径的 RUN-DEBT 判定日**：`check_file(register=True)` 是否**只用锁内日**判到期阻断；调用方的 `today` 是否
只能影响只读体检，不能改变「能不能注册」的结论。反例：`today` 取到期前、事务时钟推到到期后 → 必须拒（`E_RUN_DEBT_EXPIRED`）
且账本事件数、`drawings/*.json`、`REGISTRY.json` 字节前后相等。**自己独立构造一次**（不要只信报告里的用例）。

**R2 既有断言的恢复没有被换绿**：`tests/test_run_debt.py` 的 `test_machine_checks_reconcile_now_and_today` 是否
真的把 `drawing.check_file` 放回了一致性校验元组，且**断言强度与 HEAD 版本相当**（`assertRaisesRegex(ValueError, "today 与 now 的本地日历日不一致")`）；
`test_read_only_check_file_uses_injected_day_for_debt_advisory` 这条改名后的用例是否仍在断言 advisory、而非放宽成「不抛就行」。
对照 `git show HEAD:tests/test_run_debt.py` 逐条比。

**R3 空账本判定**：`ratchet_inputs` 现在是否只忽略「名为 `.lock` 的普通、非符号链接文件」；`.lock/` 目录带残留时必须
`E_SEGMENT_TAMPERED`、`HEAD.json` 存在时必须拒、`archive/` 存在时必须拒。三种都要有可复现结果（跑一次即可）。

**R4 时钟与诊断**：`milestones confirm` 缺 `--now` 与 `--now ""` 是否给出**不同诊断**且都退 2；合法 `--now` 是否仍只许
把判定窗口往后推（`max(claimed, lock)`）；事件 `at` 是否恒为锁内时点。

## 交回

逐条结论 + `文件:行` 证据；不通过给最小修法。最后一行 `VERDICT: pass | fail`（fail 列 P0/P1）。
