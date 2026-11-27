# C10-M7 · DRW-0021/T06 r2：补齐 W-10/W-11、doctor ARCH 缺失、模板干跑

只改 `src/codist/doctor.py`、`tests/test_worker_contract.py` 的 `Regression`、`tests/fixtures/m7/events-bad/`、`docs/DISPATCH-TEMPLATE.md`、T06 收据/日志；不改图纸/ARCH/根账本，不写 Git。先读 `codex-review.md`。

## P1-1 W-10：`Regression.test_c1`

- 在 `Regression` 类加 `test_c1`（或把现有 doctor 缺项方法改名为 `test_c1`），实际调用 `doctor.check_skills` 并对临时 ARCH 移除 `submit` 等一个模块，断言找到 `E_DOCTOR_MISSING`、path 指向缺失模块。
- 保留现有描述性方法作为辅助；C-10 仍整类通过。

## P1-2 W-11：`tests/fixtures/m7/events-bad/` 缺例账本

- 新建夹具根，含一份**合法封套**但 `drawing.validated` payload 缺 `drawing.rev`（或图纸要求的具体字段）的 `ledger/current.jsonl`，HEAD 可缺省。
- 测试 `py -m codist.ledger verify --schema --root tests/fixtures/m7/events-bad` 退出 2，stderr/stdout 含 `E_LEDGER_SCHEMA`；同时断言合法封套本身（prev_hash/seq/at）不被误报为 tampered。
- 若需要，补 `ledger/HEAD` 或使用空 HEAD；以 `ledger verify` 的真实输出为准。

## P1-3 doctor ARCH 缺失

- `doctor.check_skills`：若 `arch/ARCH-0001.md` 缺失，但 `(root/"src/codist").is_dir()`（真实仓库根），报 `E_DOCTOR_MISSING`，path `arch/ARCH-0001.md`，message 说明无法核对五个模块；轻量夹具根（无 `src/codist`）不报。
- 补测试：真实根复制到临时目录后删 ARCH → 有 finding；无 `src/` 的夹具 → 无 finding。

## P2 模板干跑

- `docs/DISPATCH-TEMPLATE.md` 的「自评审」「回执」段明确：干跑只写 `dispatch/<图>/dry-run.md`、`review=not_applicable`，不写评审题目/报告/施工回执；这些写入步骤仅适用于施工轮。
- 与 `docs/WORKER.md` 同一口径。

## 验证

```
py -m unittest tests.test_worker_contract.Regression
py -m codist.ledger verify --schema --root tests/fixtures/m7/events-bad
py -m codist.doctor --skills
py -m unittest tests.test_worker_contract.Channels tests.test_worker_contract.Lifecycle tests.test_worker_contract.Submit tests.test_worker_contract.Activation tests.test_worker_contract.DryRun tests.test_worker_contract.Teaching
```

不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T06/receipt.md` 追加「r2」一节；保留 r1。日志追加到 `run/`。

最后一行 `STATUS: done`。
