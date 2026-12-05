# 独立复审：DRW-0021/T06 r3（收敛）

只读复审。核对 `codex-review-r2.md` 的 doctor 目标根 P1 是否修复，并检查是否引入新问题。

**只报**会让 doctor 误报绿或 W-10/W-11/C-10 失败的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/doctor.py`
- `tests/test_worker_contract.py` 的 `Regression`
- `dispatch/DRW-0021/T06/receipt.md` r3 节、`run/r3-*`

## 核对

- 目标根含 `src/codist/` 时，五个模块是否按 `(root/src/codist/<name>.py).is_file()` 核对；删 `submit.py` 是否 `E_DOCTOR_MISSING`、退出 2。
- 无 `src/codist/` 的轻量夹具是否仍回退 `find_spec()`。
- 仓库根 `doctor --skills` 是否仍列出五个模块并退出 0。
- `Regression` 9 项、C-10 是否仍绿；C-01…C-09 是否未退化。
