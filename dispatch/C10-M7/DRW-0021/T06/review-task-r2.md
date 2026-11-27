# 独立复审：DRW-0021/T06 r2

只读复审。先读 `codex-review.md`，核对 3 条 P1 与 1 条 P2 是否修复。**只报**会让 W-10/W-11/C-10 失败或 doctor 误报绿的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/doctor.py`
- `tests/test_worker_contract.py` 的 `Regression`
- `tests/fixtures/m7/events-bad/`
- `docs/DISPATCH-TEMPLATE.md`
- `dispatch/DRW-0021/T06/receipt.md` r2 节、`run/r2-*`

## 核对

1. `Regression.test_c1` 是否真实存在并按名执行；移除临时 ARCH 中 `submit` 后是否 `E_DOCTOR_MISSING`。
2. `tests/fixtures/m7/events-bad/` 是否存在；`ledger verify --schema` 是否退出 2 且报 `E_LEDGER_SCHEMA`；封套是否合法。
3. doctor 在含 `src/codist` 的根缺 ARCH 时是否 `E_DOCTOR_MISSING`；无 `src/` 的夹具是否不报。
4. 模板干跑段是否只写 `dry-run.md`、`review=not_applicable`，评审/回执步骤是否明确仅施工轮。
5. C-10 整类 8 项是否仍绿；C-01…C-09 是否未退化。
